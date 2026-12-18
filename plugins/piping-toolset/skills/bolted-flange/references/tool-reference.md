# Tool reference - modules, fields, envelope and pre-flight

Always run the script for the live field names. Names are case-sensitive. Units are U.S. customary: psi, lbf, in, in².

## Pre-flight (before the engine)

Rejected with exit 2:

- unknown input field names (the message lists the valid ones);
- no moment, or more than one moment unit, on the screen; both `Mext` and `Mext_in_lbf` on the detailed module;
- `attachment` other than integral or loose; `hubFactorMethod` other than series (the Table 4.16.5 curve fits are not in this skill; use the override inputs);
- `Edesign`, `Eambient` or `SfAmbient` missing on the detailed module (the engine would default them silently);
- hub overrides on a loose flange; `F_override` or `V_override` not above 0; `f_override` below 1;
- negative design pressure on the screen;
- the engine's own conditions: G, ratedPressure, N, t not positive; m or y negative; Sa, Sb, Sf not positive; fewer than four bolts; A > C > G > B not satisfied; hub dimensions missing or g1 below g0; Peq not positive.

Warnings added (quote them in the findings):

- the screen is a leakage screen, not a stress check; design pressure already above the rating; a G under 1 in;
- `M_ft_lbf` converted to in-lbf; compression taken as F = 0 on the screen; compression reducing Peq on the detailed module; no `Fax` or `Mext` given (pressure-only);
- external loads raising the analysed pressure, and that this is not an Appendix 2 / 4.16 construction;
- defaults applied (b, boltDia, SnAmbient, rigidityFactor, hubFactorMethod);
- the result-grade banner (`SCREENING / RECONSTRUCTED FACTORS` or the issue-grade line) as the first finding, and for a partial override the factors still on the series;
- Sn not supplied (2.5 Sn cap unchecked); hub-factor overrides in use;
- bolt area inadequate; bolt-spacing correction applied; radial hub clearance not positive; rigidity J above 1; a loose flange reporting zero hub and radial stress.

## Connector-supplied values (`code_values`)

Every module accepts an optional top-level `code_values` block: the route for a value the Engineering Data connector returned, or a value the user read, together with its citation. Shape (a template, not a code value):

```
"code_values": {
  "ratedPressure": {"value": <number from the lookup>, "unit": "psig",
                    "citation": {"standard": "...", "edition": "...", "table": "...", "row": "...", "column": "rating"},
                    "source": "connector"}
}
```

| Field | Meaning |
|---|---|
| name (the key) | The module input it fills, spelled exactly as `list` prints it; this skill has no nested inputs, and `gasket.m` and `gasket.y` are accepted spellings of `m` and `y`. A name the module does not declare stops the run (exit code 2) |
| `value` | A number (or a string), the number as the lookup returned it |
| `unit` | Required. The unit the lookup returned, so ksi stays `"ksi"`; `null` for a dimensionless value. The script converts a unit it can convert exactly (ksi to psi) and says so in `warnings`; any other mismatch is rejected |
| `citation` | `standard`, `edition`, `table` and `row` (all non-empty strings), and `column` when there is one, copied from the lookup's `citation` |
| `source` | `connector` for a returned value, `user` for a value the user read |

Rules:

- An input missing from the main inputs is filled from `code_values[name].value`. An input present in both places with different values stops the run, exit code 2, with `code_values.<name> conflicts with input <name>`; fix the job file, do not edit one side to match.
- The envelope gains `code_value_provenance`, `{name: {unit, citation, source}}`, for every entry. `inputs` shows the values used, and `user_supplied` lists a filled input as it lists a typed one. Quote any unit-conversion note in `warnings`, and copy the provenance into section 3 of the calc sheet with its source column.
- Put only the entries the module being run declares in that job file; an entry for another module's input is an error. The script makes no network calls.
- The entries each module declares: `ratedPressure` for `connections.flange-equivalent-pressure`; `A`, `C`, `t`, `m`, `y`, `nBolts`, `Sa`, `Sb`, `Sf`, `SfAmbient`, `Sn`, `SnAmbient` for `aux.app2-flange-integral`; `gasket_ID`, `gasket_OD`, `bolt_D`, `nBolts`, `X`, `Y`, `t` for `connections.flange-derive`.
- The connector returns allowables in ksi and ratings in psig: pass the unit as returned and the script converts ksi to psi. Dimensions are in inches; `m` is dimensionless (`"unit": null`).
- `Sf` under B31.3 is S x E x W: form the product by a script run, enter it with `"unit": "ksi"`, cite the `S` line in `citation`, list the `E` and `W` lines in `row`, and show the three lookups and the product on the sheet.

## Result status (`result_status`, `checks`, `not_checked`)

Every envelope carries `result_status`, the worst word among the checks it performs (a `not checked` row is listed but never sets it), and `checks`, a list of `{name, result_status, status, note}`. `status` is pass / fail / na as before and no number or `status` value moves. `not_checked` lists, in the same shape, the methods this module never performs; they are listed and never block. Severity, worst first: manual check required, assumed, pointer only, screening, not checked, calculated.

| Module | Checks and the word each carries |
|---|---|
| `connections.flange-derive` | `geometry derivation`: calculated |
| `connections.flange-equivalent-pressure` | `pressure-equivalent screen`: screening, always (a leakage screen, not a stress check); `owner acceptance (<document>)` when the record gives one: calculated for a fraction, pointer only for a text value (that check does not run) |
| `aux.app2-flange-integral` | `bolt area Ab >= Am`: calculated; `flange stresses, operating and seating` and `rigidity J <= 1`: screening with the unresolved-factor mark while any hub factor the flange type uses came from the series, otherwise calculated; `hub stress cap 2.5 Sn` and `external loads`: not checked when Sn, or both Fax and Mext, are missing |
| every module, from the record | `ASSUMED inputs`: one row, assumed (0.9.1; manual check required before), note `confirm before issue: <items>`, when the record has an ASSUMED item |
| both pressure modules, from the record | `code route`: calculated for B31.3 (304.5.1(b)), not checked for B31.1 (name the VIII-1 edition), manual check required for any other standard; `B31.3 Chapter IX`: manual check required for high pressure service or a Chapter IX route; the `B16.5 2.5.2 advisory` is always listed in `not_checked` (the script embeds no threshold; the note carries the recorded design temperature, or says none was given) |

`not_checked` always names the UG-44(b) / VIII-2 4.16.12 interaction, ASME III NC-3658.3, EN 1591-1 and PCC-1 Appendix O; the detailed module adds the VIII-2 4.16.7.2 Step 9(b) shear check and the Code external-moment term Moe; the screen adds bolt, gasket and flange stress.

Banner rule: while `result_status` is manual check required, assumed or pointer only, or screening with an unresolved hub factor, no PASS or issue-grade wording is printed; a calculated run's ISSUE-GRADE banner is replaced by the status word and the blocking checks. `format sheet` option prints `Result status: <word> - <why>` under the banner, then section 1 Basis when a record was given, the checks, the not-checked list and the findings.

_This edition leaves out the sections of this file that describe the input file, the output envelope and the example calls of the full plugin's script (Modules; connections.flange-derive; connections.flange-equivalent-pressure; aux.app2-flange-integral; Envelope; Illustrative calls; Project basis (project_basis, project-basis)). The inputs a hand check needs are listed in this skill's main file._
