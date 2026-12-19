# Walk spec format (the build_pcf script)

A spec is a faithful transcription of the isometric. It records a start point and then
walks the line in drawing order. Every dimension is a **string in iso notation**, exactly as
printed: `"13.7/8"` (13⅞ in), `"2635'0.7/16"`, `"5'4"`, `"7/16"`. A true decimal such as
`"13.875"` is rejected, because on an iso it is almost always a misread fraction.

`scripts/examples/demo-line.json` uses every feature below.

## Directions

`"E" "W" "N" "S" "UP" "DOWN"`, or a vector `{"e": .., "n": .., "el": ..}` for sloped or skewed
runs. A vector's components are dimensions, so `{"n": "100", "el": "-1"}` is a 1 % fall going north.

## Default SKEYs

Every default is a common Isogen SKEY, **not** a confirmed one for any particular site. Override
with `skey` wherever the user's own Isogen output differs (`reading-isos.md`), and pass the
site's list to the validate_pcf script.

| Item | Default SKEY | Status |
|---|---|---|
| `flange` | `FLWN` | common |
| `blind` | `FLBL` | common |
| `elbow`, `bend` | `BEBW` | import-proven (written as `BEND` records) |
| `tee` | `TEBW` | common; check its SIF-map type |
| `olet` | `WTBW` | common; check its SIF-map type |
| `reducer` concentric / eccentric | `RCBW` / `RECC` | `RCBW` import-proven; `RECC` common |
| `valve`, `misc` | `VVFL` | import-proven |
| `support` | `SKID` | import-proven, with `ANCH`, `GUID`, `SPRG` |
| `gasket`, `cap`, `coupling` | none | set `skey` if the site needs one |

## Continuation sheets

Walk each sheet in its own spec, or chain them in one. Either way, put the `CONT. ON`
coordinate in as a `check` at each hand-off, so both sheets are tied to the same stated
point.

_This edition leaves out the sections of this file that describe the input file, the output envelope, the example calls and the engine history of the full plugin's script (Top level; Points; Items; BOM keys; Errors the builder raises (exit 1); skeyOverrides; Project basis and result status). The inputs a hand check needs are listed in this skill's main file._
