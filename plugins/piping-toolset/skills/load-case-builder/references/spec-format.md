# Load case spec format

the loadcase_gen script reads one JSON object. Build it from the Step 0 interview; every field you could not confirm stays in the spec with its assumed value **and** is listed as ASSUMED in the output.

## Thermal state

| Field | Required | Meaning |
|---|---|---|
| `key` | yes | Short symbolic handle, unique (`"op"`, `"des"`, `"steamout"`) |
| `name` | yes | Description text used in case labels |
| `T`, `P` | yes | CAESAR II vectors, e.g. `"T1"`, `"P1"` |
| `D` | no | Imposed displacement vector for this state, e.g. `"D1"` |
| `role` | no | `"operating"`, `"design"`, `"upset"`, `"steamout"` … (documentation only) |
| `cycles` | no | Equivalent full cycles N for this state (feeds the f factor in the stress check) |

## Occasional

| Field | Required | Meaning |
|---|---|---|
| `key` | yes | Unique handle (`"win_px"`) |
| `name` | yes | Description, e.g. `"Wind +X"` — must match the vector and sign (QC item 3) |
| `vector` | yes | `"U1"`/`"U2"`/`"U3"`, `"WIN1"`–`"WIN4"`, `"F1"`… |
| `sign` | no | `"+"` (default) or `"-"` |
| `base` | no | Key of the thermal state it rides on; default `"op"` |
| `kind` | no | `"psv"`, `"seismic"`, `"snow"`, `"wind"` or `"other"`; sets which Max envelope it joins |
| `scale` | no | ASD reduction factor, a number with 0 < scale < 1, supplied by the user (for example 0.6 wind, 0.7 seismic). **Only** with a written owner/EOR direction; an error under B31.1-2024. The scaled `OPE+OCC` case (labelled `REDUCED`) feeds the code-stress occasional path only. The generator adds an **unreduced companion** per occasional × friction (block `OPE+OCC-UNRED`, labelled `UNREDUCED`), and Maximum Operating, support loads and displacements read the companion, never the reduced case. With no `scale` anywhere no companion is added. |

_This edition leaves out the sections of this file that describe the input file, the output envelope, the example calls and the engine history of the full plugin's script (Top level; Project basis; Minimal example; Output; Errors). The inputs a hand check needs are listed in this skill's main file._
