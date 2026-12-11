"""Plugin 0.10.3 (UNCONSERVATIVE-FIX): verdict holds in the pipe-support skill.

0.10.2 and earlier printed PASS (exit 0, result status calculated) in three situations a
release smoke test found, and the optimizer ranked such designs:

  F1  an anchor pattern that does not fit the base plate (the shipped ps-101 example itself:
      a 12 in plate with anchors at 15 in centres);
  F2  adhesive anchors in tension with no tau_uncr, where the engine's own warning says the
      single-anchor bond row may be unconservative;
  F3  a pipe-axis load that puts torsion on the column and a weak-axis moment on the
      arm-to-column weld, neither of which the cascade checks.

Each is now a hold: the stage reads "manual check required" with the engine's word kept, the
envelope cannot pass, the review raises a critical finding, the CLI exits 3 and the optimizer
does not rank the design. A hold changes no ratio; a limit with no demand on it stays a
"not checked" row and does not block. Every number here is an engine number.

Standard library only:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import copy
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "piping-toolset", "skills", "pipe-support", "scripts")
EX = os.path.join(SCRIPTS, "examples")
sys.path.insert(0, SCRIPTS)

import support_calc  # noqa: E402
from pipe_support import holds as H  # noqa: E402
from pipe_support import optimizer as OP  # noqa: E402
from pipe_support import report as R  # noqa: E402
from pipe_support.assembly import CSA_PRESETS  # noqa: E402

HELD = "manual check required"


def ps101(optimize=False, **bp):
    """The shipped factored example (18 in plate, tau_uncr entered), with baseplate keys edited;
    a value of None removes the key."""
    with open(os.path.join(EX, "ps-101-factored.json"), encoding="utf-8") as fh:
        s = json.load(fh)
    s["optimize"] = optimize
    for k, v in bp.items():
        if v is None:
            s["design"]["baseplate"].pop(k, None)
        else:
            s["design"]["baseplate"][k] = v
    return s


def as_0_10_2():
    """ps-101 as 0.10.2 shipped it: 12 in plate, 15 in anchor spacing, no tau_uncr."""
    return ps101(plateLength=12, plateWidth=12, bondStrengthUncracked=None)


def longitudinal(s, kip=0.05):
    for p in s["design"]["arms"][0]["pipes"]:
        p["longitudinal"] = kip
    return s


def run(spec):
    return support_calc.run(copy.deepcopy(spec), optimize=bool(spec.get("optimize")))


def cli(spec):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "spec.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(spec, fh)
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = support_calc.main([path, "--quiet", "--no-optimize"])
    return code, out.getvalue().strip()


def hold_ids(doc):
    return [h["id"] for h in doc["envelope"]["holds"]]


def stage(doc, prefix):
    return [s for s in doc["envelope"]["stages"] if s["stage"].startswith(prefix)][0]


def banner(doc):
    return [ln for ln in R.markdown(doc).splitlines() if ln.startswith("> ")][0]


class ShippedExample(unittest.TestCase):

    def test_ps101_as_shipped_fits_and_passes(self):
        spec = ps101()
        bp = spec["design"]["baseplate"]
        self.assertEqual((bp["plateLength"], bp["plateWidth"]), (18, 18))
        self.assertEqual(H.anchor_layout_problems(bp), [])
        doc = run(spec)
        self.assertEqual(doc["envelope"]["holds"], [])
        self.assertEqual((doc["envelope"]["status"], doc["result_status"]), ("pass", "calculated"))
        self.assertEqual(doc["criticalFindings"], 0)
        code, line = cli(spec)
        self.assertEqual(code, 0)
        self.assertTrue(line.startswith("PASS - "), line)


class AnchorLayout(unittest.TestCase):
    """F1."""

    def test_the_0_10_2_example_is_held_not_passed(self):
        doc = run(as_0_10_2())
        self.assertIn("anchor-layout", hold_ids(doc))
        env = doc["envelope"]
        self.assertEqual((env["status"], doc["result_status"]), (HELD, HELD))
        self.assertGreaterEqual(doc["criticalFindings"], 1)
        h = [x for x in env["holds"] if x["id"] == "anchor-layout"][0]
        self.assertEqual(h["stages"], ["Base plate", "Anchorage"])
        self.assertIn("anchor spacing 15 in along the plate length is not less than the plate length 12 in",
                      h["detail"])
        for name in ("Base plate", "Anchorage"):
            st = stage(doc, name)
            self.assertEqual((st["status"], st["engineStatus"]), (HELD, "pass"))
            self.assertIn("anchor-layout", st["holds"])
        code, line = cli(as_0_10_2())
        self.assertEqual(code, 3)
        self.assertTrue(line.startswith("NOT ISSUABLE - manual check required: "
                                        "Anchor layout does not fit the base plate or pier"), line)
        self.assertNotIn("PASS", line)
        self.assertNotIn("PASS", banner(doc))
        md = R.markdown(doc)
        self.assertIn("**Verdict holds.**", md)
        self.assertNotIn("### Anchorage - PASS", md)

    def test_a_hold_changes_no_ratio(self):
        held = run(ps101(plateLength=12, plateWidth=12))["envelope"]
        raw = OP.envelope.__globals__["analyze_assembly"]          # the engine, below the holds
        spec = ps101(plateLength=12, plateWidth=12)
        engine = raw(spec["design"])["output"]
        self.assertEqual([s["ratio"] for s in held["stages"]], [s["ratio"] for s in engine["stages"]])
        self.assertEqual(held["governingRatio"], engine["governingRatio"])

    def test_what_the_layout_check_reads(self):
        base = {"plateLength": 18, "plateWidth": 18, "pierLength": 24, "pierWidth": 24, "anchorDiameter": 0.75,
                "anchorSpacingLength": 15, "anchorSpacingWidth": 15, "anchorEdgeDistance": 4.5}
        fit = H.anchor_layout_problems
        self.assertEqual(fit(base), [])
        self.assertEqual(fit(None), [])
        self.assertEqual(len(fit(dict(base, plateLength=15))), 1)                 # centres on the plate edge
        self.assertIn("on or outside the plate edge", fit(dict(base, plateLength=15))[0])
        self.assertIn("hole breaks through", fit(dict(base, plateWidth=15.5))[0])  # 0.25 in to the edge
        self.assertEqual(fit(dict(base, plateWidth=16)), [])                       # 0.5 in clears a 0.75 in hole
        self.assertIn("hole breaks through", fit(dict(base, plateWidth=16, anchorHoleDiameter=1.0625))[0])
        self.assertIn("smaller than the anchor diameter", fit(dict(base, anchorHoleDiameter=0.5))[0])
        self.assertIn("below plateEdgeDistanceMin = 2 in", fit(dict(base, plateEdgeDistanceMin=2))[0])
        self.assertEqual(fit(dict(base, plateEdgeDistanceMin=1.5)), [])
        self.assertIn("larger than the pier length", " ".join(fit(dict(base, plateLength=26))))
        self.assertIn("on or outside the concrete edge", " ".join(fit(dict(base, pierWidth=15))))
        self.assertIn("more concrete than there is", fit(dict(base, anchorEdgeDistance=6))[0])

    def test_the_optional_keys_reach_the_check_through_the_spec(self):
        doc = run(ps101(plateEdgeDistanceMin=2))
        self.assertEqual(hold_ids(doc), ["anchor-layout"])
        self.assertIn("below plateEdgeDistanceMin = 2 in", doc["envelope"]["holds"][0]["detail"])
        self.assertEqual(hold_ids(run(ps101(plateEdgeDistanceMin=1.5, anchorHoleDiameter=0.8125))), [])

    def test_every_csa_preset_is_held_on_its_own_geometry(self):
        """Owner ruling 2026-12-08: the presets keep their 12 in plate and 15 in pattern and are held."""
        for name, preset in CSA_PRESETS.items():
            with self.subTest(preset=name):
                self.assertTrue(H.anchor_layout_problems(preset["baseplate"]))

    def test_a_failing_stage_still_fails_and_exits_2(self):
        with open(os.path.join(EX, "ps-201-caesar.json"), encoding="utf-8") as fh:
            spec = json.load(fh)
        spec["optimize"] = False
        doc = run(spec)
        self.assertEqual(doc["envelope"]["status"], "fail")
        st = stage(doc, "Anchorage")
        self.assertEqual((st["status"], st["ratio"]), ("fail", 3.5008))   # 1.1356 before 0.10.6
        self.assertIn("anchor-layout", st["holds"])
        code, line = cli(spec)
        self.assertEqual(code, 2)
        self.assertTrue(line.startswith("FAIL - "), line)


class GroupBond(unittest.TestCase):
    """F2."""

    def test_no_tau_uncr_with_anchor_tension_is_held(self):
        spec = ps101(bondStrengthUncracked=None)
        doc = run(spec)
        self.assertEqual(hold_ids(doc), ["group-bond"])
        h = doc["envelope"]["holds"][0]
        self.assertEqual(h["stages"], ["Anchorage"])
        self.assertIn("17.6.5.1", h["basis"])
        self.assertIn("bondStrengthUncracked", h["remedy"])
        st = stage(doc, "Anchorage")
        self.assertEqual((st["status"], st["engineStatus"], st["holds"]), (HELD, "pass", ["group-bond"]))
        self.assertEqual(stage(doc, "Base plate")["status"], "pass")
        f = [x for x in doc["findings"] if x["title"].startswith("HELD - ")]
        self.assertEqual([(x["severity"], x["title"]) for x in f],
                         [("critical", "HELD - Adhesive anchor group bond terms not applied (no tau_uncr)")])
        self.assertEqual(doc["result_status"], HELD)
        row = [c for c in doc["envelope"]["checks"] if c["name"] == "Anchorage"][0]
        self.assertEqual((row["result_status"], row["status"]), (HELD, "pass"))
        self.assertTrue(row["note"].startswith("held: Adhesive anchor group bond terms not applied"), row["note"])
        code, line = cli(spec)
        self.assertEqual(code, 3)
        self.assertNotIn("PASS", line)

    def test_tau_uncr_entered_clears_it(self):
        self.assertEqual(hold_ids(run(ps101(bondStrengthUncracked=1600))), [])

    def test_anchors_that_are_not_adhesive_are_not_held(self):
        doc = run(ps101(bondStrengthUncracked=None, anchorType="cast-in"))
        self.assertNotIn("group-bond", hold_ids(doc))


class UncheckedLoadPath(unittest.TestCase):
    """F3, with the P.E. ruling of 2026-12-03: a not-checked item with a demand holds the verdict."""

    def test_the_smoke_test_case_is_held(self):
        # the report's reproduction: 0.10.2 ps-101, plate 20 x 20, a small pipe-axis load
        spec = longitudinal(ps101(plateLength=20, plateWidth=20, bondStrengthUncracked=None))
        doc = run(spec)
        self.assertEqual(hold_ids(doc), ["group-bond", "column-torsion", "weld-weak-axis"])
        code, line = cli(spec)
        self.assertEqual(code, 3)
        self.assertNotIn("PASS", line)

    def test_torsion_and_weak_axis_hold_their_own_stages_only(self):
        spec = longitudinal(ps101())
        doc = run(spec)
        self.assertEqual(hold_ids(doc), ["column-torsion", "weld-weak-axis"])
        by = {h["id"]: h for h in doc["envelope"]["holds"]}
        self.assertEqual(len(by["column-torsion"]["stages"]), 1)
        self.assertTrue(by["column-torsion"]["stages"][0].startswith("Column"))
        self.assertEqual(len(by["weld-weak-axis"]["stages"]), 1)
        self.assertTrue(by["weld-weak-axis"]["stages"][0].startswith("Arm 1 to column weld"))
        self.assertIn("H3", by["column-torsion"]["basis"])
        for st in doc["envelope"]["stages"]:
            held = st["stage"] in by["column-torsion"]["stages"] + by["weld-weak-axis"]["stages"]
            self.assertEqual(st["status"], HELD if held else "pass", st["stage"])
            if held:
                self.assertEqual(st["engineStatus"], "pass")
        self.assertEqual(doc["envelope"]["status"], HELD)
        self.assertEqual(doc["criticalFindings"], 2)
        names = [c["name"] for c in doc["envelope"]["checks"] if c["result_status"] == "not checked"]
        self.assertNotIn("Column torsion (AISC 360-22 H3)", names)       # it is a hold now, not a listed limit
        code, line = cli(spec)
        self.assertEqual(code, 3)
        self.assertTrue(line.startswith("NOT ISSUABLE - manual check required: Column torsion not checked "
                                        "(AISC 360-22 H3); Weak-axis moment at the arm-to-column weld not checked"),
                        line)
        self.assertIn("Held (manual check required); engine status pass: Column torsion not checked", R.markdown(doc))

    def test_no_demand_stays_a_not_checked_row_and_does_not_block(self):
        doc = run(ps101())
        row = [c for c in doc["envelope"]["checks"] if c["name"] == "Column torsion (AISC 360-22 H3)"]
        self.assertEqual([(c["result_status"], c["status"]) for c in row], [("not checked", "na")])
        self.assertIn("does not hold the verdict", row[0]["note"])
        self.assertEqual(cli(ps101())[0], 0)


class OptimizerInheritsTheHolds(unittest.TestCase):

    def test_a_hold_on_the_loads_ranks_nothing(self):
        spec = longitudinal(ps101(optimize={"top": 5}))
        opt = run(spec)["optimizer"]
        self.assertEqual((opt["alternatives"], opt["evaluated"]), ([], 0))
        log = " ".join(opt["log"])
        self.assertIn("No alternative is ranked and the as-drawn design is not offered", log)
        self.assertIn("Column torsion not checked (AISC 360-22 H3)", log)

    def test_no_tau_uncr_ranks_nothing(self):
        opt = run(ps101(optimize={"top": 5}, bondStrengthUncracked=None))["optimizer"]
        self.assertEqual(opt["alternatives"], [])
        self.assertIn("Adhesive anchor group bond terms not applied", " ".join(opt["log"]))

    def test_no_alternative_is_ranked_on_a_plate_the_pattern_does_not_fit(self):
        spec = ps101(optimize={"top": 5, "includeDesigns": True}, plateLength=12, plateWidth=12)
        opt = run(spec)["optimizer"]
        self.assertEqual(opt["alternatives"], [])
        self.assertIn("As-drawn design not offered: held (manual check required): Anchor layout does not fit",
                      " ".join(opt["log"]))

    def test_every_ranked_alternative_fits_its_plate(self):
        """The search changes the anchor diameter; the hole of each alternative is checked against the plate.
        0.6 in from anchor centre to plate edge: a 1.25 in anchor's hole breaks the edge, a smaller one does not."""
        spec = ps101(optimize={"top": 30, "includeDesigns": True}, plateLength=16.2, plateWidth=16.2)
        self.assertEqual(hold_ids(run(dict(spec, optimize=False))), [])
        big = ps101(plateLength=16.2, plateWidth=16.2, anchorDiameter=1.25)
        self.assertEqual(hold_ids(run(big)), ["anchor-layout"])
        alts = run(spec)["optimizer"]["alternatives"]
        self.assertTrue(alts)
        for a in alts:
            bp = a["design"]["baseplate"]
            self.assertEqual(H.anchor_layout_problems(bp), [], bp["anchorDiameter"])
            self.assertLess(bp["anchorDiameter"] / 2.0, 0.6)

    def test_a_clean_design_is_still_ranked(self):
        opt = run(ps101(optimize={"top": 5}))["optimizer"]
        self.assertTrue(opt["alternatives"])
        self.assertTrue(all(a["governingRatio"] <= 1.0 for a in opt["alternatives"]))


if __name__ == "__main__":
    unittest.main()
