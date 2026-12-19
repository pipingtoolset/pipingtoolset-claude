# Detailed flange analysis - the sequence and its checks

Method: BPVC VIII-2 Part 4.16 (formerly VIII-1 Mandatory Appendix 2). The paragraph map is in the method ladder reference of this skill. B31.3 304.5.1(b) permits this route with B31.3 allowables.

**This edition gives the order of the analysis in words.** Read each equation, symbol and table body from the printed 4.16.6 and 4.16.7 of the edition of record, and write each one on the sheet where it is used. The full plugin works this same sequence in its fixture-verified engine.

## The sequence

1. **External loads as an equivalent pressure.** The external moment and the tensile axial force are converted to pressure terms on the gasket reaction diameter and added to the design pressure, by the same expression as the screen in the main file of this skill. Compression is neglected unless the owner agrees to credit it; state the choice on the sheet. This is common practice and is not the Code's own external-moment construction, so report the pressure-only result beside it.
2. **Gasket.** Basic seating width from the contact width, then the effective width by the flat-facing rule of 4.16, or from the effective-width table for a ring joint or any other facing.
3. **Bolt loads (4.16.6).** Hydrostatic end force, gasket compression load, operating bolt load, seating minimum bolt load, required bolt area, actual bolt area, seating design bolt load. The actual bolt area must be at least the required area. Oversized bolting raises the seating moment.
4. **Flange factors (Table 4.16.4).** The factors that depend on the ratio of flange outside diameter to bore.
5. **Hub factors (integral flanges only, Table 4.16.5).** The user reads the three hub factors from the table and gives them with their source. Without them an integral flange stops here; say so and do not estimate them.
6. **Moment arms (Table 4.16.6).** By flange type.
7. **Flange forces.** The end force on the bore area, the remainder of the hydrostatic end force, and the gasket load.
8. **Bolt-spacing correction (Table 4.16.11) and moments.** The operating moment and the gasket seating moment. State on the sheet whether the spacing correction was required; applying it is the conservative choice. **The correction scales the stress moments only; the rigidity moment is the uncorrected one.**
9. **Stresses (Table 4.16.8).** Operating case with the allowables at design temperature, seating case with the allowables at ambient. Longitudinal hub, radial and tangential stress for an integral flange; tangential stress only for a loose ring.
10. **Acceptance (Table 4.16.9).** Five checks per case; the case utilization is the largest ratio. The attached pipe or neck allowable must come from the same table line basis as the flange allowable. If it is not available, say that its cap on the hub stress is unchecked.
11. **Rigidity (Table 4.16.10).** Use the uncorrected moments, with the modulus at design temperature for the operating case and at ambient for seating. The rigidity index must not exceed 1. A flange can meet every stress limit and still fail rigidity; do not ignore it.
12. **Reporting.** The flange is within the method only when the bolt area is sufficient, the worst case utilization is at most 1 and the rigidity index is at most 1 in both cases. Name the governing case.

## Integral versus loose

An integral flange (weld-neck, hubbed) needs the hub dimensions and hub factors and has three stresses. A loose ring flange with no hub uses no hub factor and has the tangential stress only, with its own moment arm and its own form of the rigidity check. Working a loose flange as integral, or the reverse, changes the result materially; the flange type is on the basis interview. Not covered: welded slip-on, loose with hub, reverse, split loose, nut-stop and non-circular flanges.

Every result worked from this file is a hand calculation with result status screening. Report ratios and "within" or "exceeds"; write no issue-grade wording.

## Known limits

- External load treatment is the pressure-equivalent method of step 1, not the Code's own moment term.
- The equivalent pressure also enters the gasket-seating case through the required bolt area. This is conservative for the seating bolt load.
- The 4.16.7.2 shear check on lap-joint and weld shear is not worked here; name it on the sheet.
- Self-energizing gaskets are outside this sequence.
- Gasket geometry is an input; the facing is not checked against Table 4.16.3.
- Temperature effects such as creep relaxation and thermal gradients are not modelled.
- Hydrotest: work the sequence again with the test pressure and the test-condition allowables the user cites, if the owner requires the test case.
