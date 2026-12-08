"""Verdict holds - conditions under which a stage that passes its strength rows is still not
a PASS (0.10.3, owner P.E. rulings of 2026-12-03).

A hold never changes a ratio. It turns a "pass" stage into "manual check required", keeps the
engine's own word in engineStatus, and is listed in the envelope so the report, the result
status and the optimizer all see it. A failing stage stays "fail" and still carries the hold.

    anchor-layout    the anchor pattern does not fit the base plate or the pier: anchor centres
                     on or outside the plate edge, a hole that breaks the plate edge, an edge
                     distance below the minimum the spec supplies (plateEdgeDistanceMin), or a
                     concrete edge distance larger than the pier allows. Held on the base plate
                     and anchorage stages.
    group-bond       an adhesive anchor in tension with no tau_uncr: the bond row is the single
                     anchor Nba without the group terms of ACI 17.6.5.1, which may be
                     unconservative. Held on the anchorage stage.
    column-torsion   a nonzero torsion on the column: AISC 360-22 H3 is not in the cascade.
                     Held on the column stage.
    weld-weak-axis   a nonzero weak-axis moment at an arm-to-column weld: the weld group carries
                     strong-axis moment and direct shear only. Held on that weld stage.

A limit the engine does not check holds the verdict only when there is a demand on it; with no
demand the item stays listed as not checked and does not block (ruling 3 of 2026-12-03, which
amends ruling 3.5 of 2026-11-02).

Units: in, kip, ksi.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

MANUAL_CHECK = "manual check required"
_TOL = 1e-9
_WEAK_AXIS = re.compile(r"^Arm (\d+): the weak-axis moment .*?\(([-0-9.eE+]+) kip-in\)")
_NO_TAU_UNCR = "No tau_uncr supplied"

SEARCHABLE = ("anchor-layout",)   # the optimizer's anchor-diameter step can change this one; no other

TITLES = {
    "anchor-layout": "Anchor layout does not fit the base plate or pier",
    "group-bond": "Adhesive anchor group bond terms not applied (no tau_uncr)",
    "column-torsion": "Column torsion not checked (AISC 360-22 H3)",
    "weld-weak-axis": "Weak-axis moment at the arm-to-column weld not checked",
}


def _pos(v: Any) -> Optional[float]:
    """v as a positive finite float, else None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v) if v == v and 0 < v < float("inf") else None


def _g(x: float) -> str:
    return f"{x:.4g}"


def anchor_layout_problems(bp: Optional[Dict[str, Any]]) -> List[str]:
    """What is wrong with the anchor pattern of a baseplate block, as sentences; [] when it fits.

    The pattern is the rectangle anchorSpacingLength x anchorSpacingWidth centred on the plate
    (plateLength x plateWidth) and on the pier (pierLength x pierWidth). The hole is
    anchorHoleDiameter when given, otherwise the anchor diameter itself, which is the smallest
    hole the anchor passes through. plateEdgeDistanceMin, when given, is the minimum distance
    from a hole centre to the plate edge the engineer reads from the governing table or project
    standard; no table value is built in."""
    if not isinstance(bp, dict):
        return []
    out: List[str] = []
    da = _pos(bp.get("anchorDiameter"))
    hole = _pos(bp.get("anchorHoleDiameter")) or da
    e_min = _pos(bp.get("plateEdgeDistanceMin"))
    ca1 = _pos(bp.get("anchorEdgeDistance"))
    if da and hole and hole < da - _TOL:
        out.append(f"anchorHoleDiameter {_g(hole)} in is smaller than the anchor diameter {_g(da)} in")
    pier_room = []
    for axis, plate_key, s_key, pier_key in (("length", "plateLength", "anchorSpacingLength", "pierLength"),
                                             ("width", "plateWidth", "anchorSpacingWidth", "pierWidth")):
        plate, s, pier = _pos(bp.get(plate_key)), bp.get(s_key), _pos(bp.get(pier_key))
        if isinstance(s, bool) or not isinstance(s, (int, float)) or s != s or s < 0:
            continue
        if plate:
            edge = (plate - s) / 2.0
            if edge <= _TOL:
                out.append(f"anchor spacing {_g(s)} in along the plate {axis} is not less than the plate "
                           f"{axis} {_g(plate)} in: the anchor centres are on or outside the plate edge")
            elif hole and edge <= hole / 2.0 + _TOL:
                out.append(f"along the plate {axis} the anchor centre is {_g(edge)} in from the plate edge, "
                           f"which a {_g(hole)} in hole breaks through")
            elif e_min and edge < e_min - _TOL:
                out.append(f"along the plate {axis} the anchor centre is {_g(edge)} in from the plate edge, "
                           f"below plateEdgeDistanceMin = {_g(e_min)} in")
        if pier:
            room = (pier - s) / 2.0
            pier_room.append(room)
            if room <= _TOL:
                out.append(f"anchor spacing {_g(s)} in along the pier {axis} is not less than the pier "
                           f"{axis} {_g(pier)} in: the anchors are on or outside the concrete edge")
            if plate and plate > pier + _TOL:
                out.append(f"plate {axis} {_g(plate)} in is larger than the pier {axis} {_g(pier)} in")
    if ca1 and len(pier_room) == 2 and min(pier_room) > _TOL and ca1 > max(pier_room) + _TOL:
        out.append(f"anchorEdgeDistance {_g(ca1)} in is more than this pier and spacing leave on either "
                   f"axis ({_g(pier_room[0])} in and {_g(pier_room[1])} in), so the concrete breakout and "
                   "edge terms are computed for more concrete than there is")
    return out


def _hold(hid: str, detail: str, basis: str, remedy: str, components: Sequence[str],
          stage_prefix: Optional[str] = None, combo: Optional[str] = None) -> Dict[str, Any]:
    return {"id": hid, "title": TITLES[hid], "detail": detail, "basis": basis, "remedy": remedy,
            "components": list(components), "stagePrefix": stage_prefix, "combo": combo}


def find_holds(design: Dict[str, Any], runs: Sequence[Tuple[str, Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """The holds for a design over its analysed combinations: runs is [(combination id, assembly
    result)]. Demand-driven holds name the combination with the largest demand."""
    holds: List[Dict[str, Any]] = []

    has_anchorage = any(st.get("component") == "anchorage"
                        for _, res in runs for st in res["output"]["stages"])
    if has_anchorage:
        problems = anchor_layout_problems(design.get("baseplate"))
        if problems:
            holds.append(_hold(
                "anchor-layout", "; ".join(problems) + ". The strength rows are computed for a layout "
                "that cannot be built as entered.",
                "geometry of the baseplate block (plate, anchor spacing, hole, pier)",
                "Enter the plate and anchor dimensions as detailed (preset geometry is a placeholder): "
                "plateLength / plateWidth, anchorSpacingLength / anchorSpacingWidth, anchorEdgeDistance "
                "and the pier size, so the pattern fits, then re-run.",
                ("baseplate", "anchorage")))

    bond: Optional[Tuple[float, str]] = None
    torsion: Optional[Tuple[float, str]] = None
    weak: Dict[int, Tuple[float, str]] = {}
    for cid, res in runs:
        t = res["output"].get("baseReactions", {}).get("torsion")
        if isinstance(t, (int, float)) and abs(t) > _TOL and (torsion is None or abs(t) > torsion[0]):
            torsion = (abs(t), cid)
        for w in res.get("warnings") or []:
            m = _WEAK_AXIS.match(w)
            if m:
                arm, val = int(m.group(1)), abs(float(m.group(2)))
                if val > _TOL and (arm not in weak or val > weak[arm][0]):
                    weak[arm] = (val, cid)
        if any(w.startswith(_NO_TAU_UNCR) for w in res.get("warnings") or []):
            for st in res["output"]["stages"]:
                if st.get("component") != "anchorage":
                    continue
                for c in st.get("checks") or []:
                    d = c.get("demand")
                    if str(c.get("label", "")).startswith("Adhesive bond") and isinstance(d, (int, float)) \
                            and d > _TOL and (bond is None or d > bond[0]):
                        bond = (float(d), cid)
    if bond:
        holds.append(_hold(
            "group-bond", f"anchor tension {_g(bond[0])} kip per anchor under {bond[1]}, checked against the "
            "single-anchor bond strength only; the group terms cNa, ANa/ANao, psi_ed,Na and psi_cp,Na "
            "were not applied, which may be unconservative where anchors are closer than 2 cNa to each "
            "other or cNa to an edge.",
            "ACI CODE-318-25 17.6.5.1 (group bond strength in tension)",
            "Enter bondStrengthUncracked (tau_uncr) from the anchor product's evaluation report so the "
            "group equation runs, then re-run.",
            ("anchorage",), combo=bond[1]))
    if torsion:
        holds.append(_hold(
            "column-torsion", f"{_g(torsion[0])} kip-in of torsion per column under {torsion[1]} "
            "(longitudinal pipe loads acting at their offsets on the arm) is reported at the base and is "
            "not checked.",
            "AISC 360-22 H3 (members subject to torsion and combined torsion, flexure, shear and axial force)",
            "Check the column for torsion by hand (H3, with AISC Design Guide 9 for open shapes), or "
            "restrain the longitudinal load elsewhere, then record the check with the calculation.",
            ("column",), combo=torsion[1]))
    for arm in sorted(weak):
        val, cid = weak[arm]
        holds.append(_hold(
            "weld-weak-axis", f"Arm {arm}: {_g(val)} kip-in of weak-axis moment under {cid} (longitudinal "
            "pipe loads) is checked in the arm member but not in the arm-to-column weld group, which is "
            "sized for strong-axis moment and direct shear only.",
            "AISC 360-22 J2.4 (weld group under combined loading)",
            "Check the weld group for the biaxial moment by hand, or detail the connection so the "
            "longitudinal load does not reach it, then record the check with the calculation.",
            ("weld",), stage_prefix=f"Arm {arm} to column weld", combo=cid))
    return holds


def apply_holds(stages: List[Dict[str, Any]], holds: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Mark the stages each hold lands on (in place) and return the holds, each with the names of
    the stages it holds. A hold with no stage to land on is still returned (it then blocks the
    envelope through the caller)."""
    for h in holds:
        hit = []
        for st in stages:
            if st.get("component") not in h["components"]:
                continue
            if h["stagePrefix"] and not str(st.get("stage", "")).startswith(h["stagePrefix"]):
                continue
            if st.get("status") not in ("pass", "fail", MANUAL_CHECK):
                continue
            st.setdefault("engineStatus", st["status"])
            if st["status"] == "pass":
                st["status"] = MANUAL_CHECK
            st.setdefault("holds", []).append(h["id"])
            hit.append(st["stage"])
        h["stages"] = hit
    return list(holds)


def hold_summary(holds: Sequence[Dict[str, Any]]) -> str:
    """One line naming every hold, for a banner or a log."""
    return "; ".join(dict.fromkeys(h["title"] for h in holds))
