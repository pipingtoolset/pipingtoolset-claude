# Tool reference - modules, envelope and pre-flight

Detail for the "Running the tool" section of `SKILL.md`. The script is the nozzle_load script; run the script for the exact field names (case-sensitive) before writing a job file.

## Load sets

Every load set is an object with the six keys `Fx`, `Fy`, `Fz`, `Mx`, `My`, `Mz`, in the equipment's nozzle axes and one consistent unit system. USC modules expect lbf and ft-lbf; the Annex F `units` field selects USC or SI for the unit system of the `annexF` stress constants and for the arm conversion (12 or 1000).

## Owner factor

`ownerFactor` (0 < f ≤ 1) is optional. On `equipment.pvp2011-allowables` it is part of the derivation. On the other modules that take it, the CLI layer multiplies the entered allowables before the module runs, adds a warning that says so, and echoes the original inputs unchanged. `connections.api610-annexf` with `pumpType` vertical-inline rejects it (exit 2): the factor would scale only the Table 5 ranges, not the F.6 to F.11 principal-stress limit that sets the status. For horizontal pumps the "within the Table 5 range" note is reworded to refer to the factored range. Omit it for no factor.

## Pre-flight check

A pre-flight check runs before the engine and stops with exit code 2 on:

- an unknown module id, an unknown top-level field, or an unknown key inside a load set, a position `{x, y, z}` or a bore `{Do, Di}` (for example `FX` for `Fx`);
- a missing `standard` label on the check and the sum;
- a missing or unknown `basis` for SM-23, a missing `coefficient` under any basis but `api617`, `NPS` or `coefficient` at or below zero for SM-23, a non-positive allowable or limit, a `multiplier` at or below zero, an `ownerFactor` outside (0, 1], or any `ownerFactor` other than 1 with `pumpType` vertical-inline; a non-string `table`;
- an Annex F `pumpType` or `units` outside the allowed values, and missing positions (horizontal) or bores (vertical in-line), or a bore with `Do` not greater than `Di`;
- a missing or non-positive `annexF` constant for the pump type (the message names the key), or an unknown key inside `annexF`; the run stops (exit 2) rather than defaulting it;
- Annex P geometry that is not positive, `L` not greater than `a`, `t` not less than `R`;
- a PVP2011 `table` outside 1A, 1B and 2, a `material` outside the listed values, a non-positive thickness or stress, a `row` given together with an interpolation set, an interpolation NPS outside the two rows, an incomplete interpolation set.

It adds warnings for implausible inputs and for every scope limit: a bay multiplier below 1; a single nozzle in a sum; λ outside 0.1 to 30; T below the table basis; design temperature above 650 F or not stated; a material other than killed carbon steel; aluminium; D/T above 320 or not given; the character of the loads not stated. Quote every warning in the findings.

## Result status and checks

The envelope gains `result_status` (the worst word among the checks performed; a `not checked` row is listed but never sets it; an ASSUMED item in the record adds one `ASSUMED inputs` row graded assumed), `checks` (`name`, `result_status`, `status`, `note`), `result_status_line` (the line under the sheet title) and `banner`. Existing `status` words and values do not change. Severity: manual check required, then assumed, then pointer only, then screening, then not checked, then calculated. No `unresolved_factor` arises here: every constant is a user input or a named constant of the paper.

| Word | When it appears in this skill |
|---|---|
| calculated | the ratio, sum or equation checks on allowables the user entered, with no scope limit tripped |
| screening | the PVP2011 derivation inside the paper's basis; a check or sum against a set marked with `derivedSetStatus` |
| manual check required | a PVP2011 scope limit outside the paper's basis or not stated (NPS range, design temperature, material, D/T, character of the loads, eq. (4) on Table 1B or 2, interpolation above the proportional bound); Annex P lambda outside the plotted range; a derived set that reported this word; a derived-set label with no `derivedSetStatus` |
| assumed | the record has an ASSUMED item: the one `ASSUMED inputs` row, note `confirm before issue: <items>` (0.9.1; manual check required before) |
| pointer only | an owner practice limit recorded in the project basis as a pointer (an item named as a factor, fraction, percent, margin or limit with no numeric value, or a plain-text item with one of those words and no decimal or percent value) while no `ownerFactor` is entered: that check does not run |
| not checked | SM-23 vendor-sheet combined resultant items; Annex F shaft displacement limits and approval, and the skipped per-component screen of a vertical in-line run without `componentMultiple`; API 560 terminal movements when the standard label names 560; the Annex P acceptance boundary |

`banner` is PASS or FAIL for the pass and fail modules and NA for the `na` modules. PASS is replaced by the status word in capitals under manual check required, assumed or pointer only (and under screening with an unresolved factor); FAIL always prints. The sheet repeats the banner and the status line.

## What the tool does not do

It does not read tables, does not know any equipment's allowables, does not resolve loads to a point except for pump Annex F, does not check movements, does not draw the API 650 nomograms, and does not decide who must approve a load beyond a standard's limit. Every allowable, limit, figure reading and stress comes from the user's licensed copy.

## Connector-supplied values (`code_values`)

Every module accepts an optional top-level `code_values` block: the route for a value the Engineering Data connector returned, or a value the user read, together with its citation. Shape (a template, not a code value):

```
"code_values": {
  "S_vessel": {"value": <number from the lookup>, "unit": "ksi",
               "citation": {"standard": "...", "edition": "...", "table": "...", "row": "...", "column": "S"},
               "source": "connector"}
}
```

| Field | Meaning |
|---|---|
| name (the key) | The module input it fills, spelled exactly as `list` prints it. A nested input uses a dotted name: `applied.Fx`, `allowable.Mz`, `limits.Fy`, `row.Fx`, `lowerRow.Mx`, `upperRow.My`, `annexF.kSigma`, `suctionBore.Do`, `dischargePosition.x`. A name the module does not declare stops the run (exit code 2) |
| `value` | A number (or a string), the number as the lookup returned it |
| `unit` | Required. The unit the lookup returned, so ksi stays `"ksi"`; `null` for a dimensionless value. The script converts a unit it can convert exactly (ksi to psi) and says so in `warnings`; any other mismatch is rejected |
| `citation` | `standard`, `edition`, `table` and `row` (all non-empty strings), and `column` when there is one, copied from the lookup's `citation` |
| `source` | `connector` for a returned value, `user` for a value the user read |

Rules:

- An input missing from the main inputs is filled from `code_values[name].value`. An input present in both places with different values stops the run, exit code 2, with `code_values.<name> conflicts with input <name>`; fix the job file, do not edit one side to match.
- The envelope gains `code_value_provenance`, `{name: {unit, citation, source}}`, for every entry. `inputs` shows the values used, and `user_supplied` lists a filled input as it lists a typed one. Quote any unit-conversion note in `warnings`, and copy the provenance into section 3 of the calc sheet with its source column.
- Put only the entries the module being run declares in that job file; an entry for another module's input is an error. The script makes no network calls.
- `S_vessel` and `S_nozzle` (`equipment.pvp2011-allowables`) come back in ksi: pass `"unit": "ksi"` and let the script convert. The load-table slots (`allowable`, `suctionAllowable`, `dischargeAllowable`, `limits`) can come back as values too: see [Equipment load tables from the connector](#equipment-load-tables-from-the-connector).
- Every other table row, coefficient, constant and figure reading is pointer-only today: the user reads it, and it is entered as an ordinary input or as a `code_values` entry with `"source": "user"` and the pointer's standard, edition and table in `citation` (the force and moment components of a load set are unit-checked: lbf and ft-lbf, or N and N-m for the `api610-annexf` sets when `units` is `SI`; `nozzle-load-sum` limits take the unit of your load sets and are not checked). An `ownerFactor` is applied after the fill, to the values as filled.

## Equipment load tables from the connector

Currently the connector serves four equipment load tables as cited values at the Ultimate tier: API 610 Tables 5a and 5b, API 660 Table 2, API 661 Table 4 and API 560 Tables 7 to 10. Each table's tier and whether it returns a value or a pointer are stated in each reply and can change, so read the `mode` of every reply and never assume it.

1. `verify_connector` once per session, then `describe_dataset` for the dataset id (its key fields and columns, and the daily lookup limit) and `list_keys` for the exact row text. Do not type a row label from memory: a `lookup_value` with a guessed label returns "No row matches that key", and the fix is `list_keys`, not a retry with another guess. Pass every key field the listed row carries, `line` included.
2. One `lookup_value` call per value. A six-component set is six calls, each with its own citation; a pump's suction and discharge sets are twelve. Use the unit-system columns that match the job: USC lbf and ft-lbf, SI N and N-m.
3. Enter each result as one scalar `code_values` entry with `"source": "connector"`, the lookup's own `unit` and its citation copied whole: `allowable.Fx` to `allowable.Mz`, `suctionAllowable.Fx` to `suctionAllowable.Mz`, `dischargeAllowable.*`, or `limits.*`. The scalar contract above carries them as it is; no other key changes shape.
4. Copy the six citations into section 3 of the calc sheet with `connector` in the source column. If the vendor datasheet gives different values, use those.

| Dataset | Key fields | Columns used |
|---|---|---|
| `api610-nozzle-loads` | `table` (`5a` USC or `5b` SI), `nozzle` (a row label as the table prints it, for example "Each top nozzle", never "suction" or "discharge"), `nps`, `line` | `FX FY FZ MX MY MZ`; not the resultants `FR`, `MR` |
| `api660-nozzle-loads` | `sizeNps`, `flangeClass` (a string, `"150"`), `line` | `FxLbf FyLbf FzLbf MxFtLbf MyFtLbf MzFtLbf`, or `FxN FyN FzN MxNm MyNm MzNm` for SI |
| `api661-nozzle-loads` | `sizeNps` | the same six columns as 660, each a per-nozzle value (7.1.10.1). The header-sum limit of 7.1.10.2 is not a served row: the `limits` slot is read from the copy and entered as a user value |
| `api560-terminal-loads` | `table` (`7` to `10`), `sizeNps`, `component` (`Tubes` or `Manifolds`), `orientation` where the table has it, `line` | the same six columns as 660; not the movement columns of Tables 8 and 10, which this skill does not check |

The table lists the datasets' structure (`describe_dataset` states it in each session), not table values. `line` addresses a row by position when the key fields match more than one. On a `mode` of `pointer`, a reply naming a plan the account is not on, a daily-limit message or any other error, the value is not available through the connector: say in one line what the reply said, do not press the user toward a plan, and use the interview, where the user reads the row from their copy or the vendor datasheet.

_This edition leaves out the sections of this file that describe the input file, the output envelope and the example calls of the full plugin's script (Module table; The annexF block; Per-module outputs; Illustrative call; Project basis record). The inputs a hand check needs are listed in this skill's main file._
