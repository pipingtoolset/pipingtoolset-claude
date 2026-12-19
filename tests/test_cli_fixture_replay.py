"""Release gate: every vendored calculation fixture is replayed through its skill's command line.

The registry parity tests call the Python functions directly. A reader of a worked example
does not: they run the script, and the script validates its inputs first. A fixture case
whose inputs the command line refuses is a worked example that does not run as printed.

So each case of each module must do exactly one of two things, and
tests/fixtures/cli-replay.json says which:

  * replay: exit 0, and the printed envelope matches the case's expect and status under the
    same rules as tests/parity.py;
  * stop: exit 2 with an "<input> is required" message naming the input the file lists.
    These are inputs the command line will not default (a modulus, an edition-dependent
    limit, the equation form), so the fixture rightly carries no value for them.

A case that starts or stops replaying without the file being updated fails here, which is
the point: the list of worked examples that need a further input is reviewed, never drifts.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILLS = os.path.join(ROOT, "plugins", "piping-toolset", "skills")
sys.path.insert(0, HERE)

import parity  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "cli-replay.json"), encoding="utf-8") as _fh:
    PLAN = json.load(_fh)

with open(os.path.join(parity.CALC_CORE, "MANIFEST.json"), encoding="utf-8") as _fh:
    MANIFEST = json.load(_fh)


def run_cli(skill: str, module: str, inputs: dict) -> subprocess.CompletedProcess:
    script = os.path.join(SKILLS, *PLAN["module_cli"][skill].split("/"))
    return subprocess.run(
        [sys.executable, script, module, "--input", json.dumps(inputs)],
        capture_output=True,
        text=True,
        timeout=120,
    )


def compare(case: dict, envelope: dict) -> list:
    """The parity.run_case rules, applied to an envelope the command line printed."""
    failures = []
    tol = case.get("tol", 1e-9)
    output = envelope.get("output") or {}
    if "expect" not in case and "status" not in case:
        failures.append("case asserts nothing: provide expect and/or status")
    for key, expected in (case.get("expect") or {}).items():
        actual = output.get(key)
        if isinstance(expected, (int, float)) and not isinstance(expected, bool):
            if not isinstance(actual, (int, float)) or isinstance(actual, bool) or abs(actual - expected) > tol:
                failures.append(f"{key}: expected {expected}, got {actual!r}")
        elif actual != expected:
            failures.append(f"{key}: expected {expected!r}, got {actual!r}")
    if "status" in case and envelope.get("status") != case["status"]:
        failures.append(f"status: expected {case['status']}, got {envelope.get('status')}")
    return failures


class Plan(unittest.TestCase):
    """The plan file covers every skill with vendored fixtures, and names nothing that is not there."""

    def test_every_fixture_skill_is_accounted_for(self):
        skills = {v["skill"] for v in MANIFEST["modules"].values()}
        planned = set(PLAN["module_cli"]) | set(PLAN["no_module_cli"])
        self.assertEqual(skills, planned)
        self.assertFalse(set(PLAN["module_cli"]) & set(PLAN["no_module_cli"]))

    def test_module_cli_scripts_exist(self):
        for skill, rel in PLAN["module_cli"].items():
            self.assertTrue(os.path.isfile(os.path.join(SKILLS, *rel.split("/"))), f"{skill}: {rel}")

    def test_stops_name_real_cases_of_command_line_modules(self):
        for module, cases in PLAN["stops_at"].items():
            self.assertIn(module, MANIFEST["modules"], module)
            self.assertIn(MANIFEST["modules"][module]["skill"], PLAN["module_cli"], module)
            count = len(parity.load(module)["cases"])
            for index, name in cases.items():
                self.assertTrue(index.isdigit() and int(index) < count, f"{module} case {index}")
                self.assertNotIn(name.split(".")[-1], parity.load(module)["cases"][int(index)]["input"],
                                 f"{module} case {index} already carries {name}")


class Replay(unittest.TestCase):
    """Each case replays through the command line, or stops at the input the plan names."""

    def test_every_case(self):
        replayed = stopped = 0
        for skill in sorted(PLAN["module_cli"]):
            for module in parity.modules_for(skill):
                stops = PLAN["stops_at"].get(module, {})
                for index, case in enumerate(parity.load(module)["cases"]):
                    with self.subTest(skill=skill, module=module, case=index):
                        proc = run_cli(skill, module, case["input"])
                        expected_stop = stops.get(str(index))
                        if expected_stop is None:
                            self.assertEqual(proc.returncode, 0, f"did not replay: {proc.stderr.strip()[-300:]}")
                            self.assertEqual(compare(case, json.loads(proc.stdout)), [])
                            replayed += 1
                        else:
                            self.assertEqual(proc.returncode, 2, "replays now: remove it from stops_at in cli-replay.json")
                            self.assertIn(f"{expected_stop} is required", proc.stderr)
                            self.assertEqual(proc.stdout.strip(), "", "a refused input must print no result")
                            stopped += 1
        self.assertEqual(stopped, sum(len(c) for c in PLAN["stops_at"].values()))
        self.assertGreater(replayed, 0)


if __name__ == "__main__":
    unittest.main()
