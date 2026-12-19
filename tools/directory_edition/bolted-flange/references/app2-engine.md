# Detailed flange analysis - the sequence and its checks

Method: BPVC VIII-2 Part 4.16 (formerly VIII-1 Mandatory Appendix 2; pre-2025 paragraph map shown): 4.16.6 bolt loads, 4.16.7 moments, stresses, acceptance and rigidity, Tables 4.16.4 to 4.16.11. The paragraph map is in the method ladder reference of this skill. The 2025 edition of VIII-1 sends the reader to 4.16. B31.3 304.5.1(b) permits either route with B31.3 allowables.

**This edition gives the order of the analysis, not the equation bodies.** Read each equation and table body from the printed 4.16.6 and 4.16.7 of the edition of record, and write each one on the sheet where it is used. The full plugin runs this same sequence in its fixture-verified engine and lists every expression it evaluates.

## Symbols

| Symbol | Meaning | Units |
|---|---|---|
| P, Peq | Design pressure; equivalent pressure including external loads | psi |
| Fax, Mext | External axial force (tension positive); external bending moment | lbf, ft-lbf |
| A, B, C, t | Flange OD, bore, bolt circle, thickness | in |
| g0, g1, h | Hub small-end thickness, large-end thickness, length | in |
| G, N, b0, b | Gasket reaction diameter, contact width, basic and effective seating width | in |
| m, y | Gasket factor; gasket seating stress | -, psi |
| Sa, Sb | Bolt allowable at ambient (seating) and at design temperature | psi |
| Sf, SfAmbient | Flange allowable at design temperature and at ambient | psi |
| Sn, SnAmbient | Attached pipe or neck allowable at design temperature and at ambient | psi |
| n, aRoot, Ab, Am | Bolt count; root area of one bolt; actual and required total bolt area | -, in² |
| H, Hp, Wm1, Wm2, Wg | Hydrostatic end force; gasket compression load; operating bolt load; seating minimum bolt load; seating design bolt load | lbf |
| HD, HT, HG | Hydrostatic end force on the bore area; the remainder; gasket load (operating) | lbf |
| hD, hT, hG | Moment arms of HD, HT, HG | in |
| Mo, Mg | Operating and gasket seating moments | in-lbf |
| SH, SR, ST | Longitudinal hub, radial and tangential stresses | psi |
| K, T, Z, Y, U | Terms involving K, the ratio of A to B | - |
| F, V, f, e, d, L | Hub factors and derived hub terms | - |
| J, KI | Rigidity index; rigidity factor | -, - |

## The sequence

1. **External loads as an equivalent pressure.** The external moment, taken as a magnitude, and the axial force are converted to pressure terms on the gasket reaction diameter G and added to the design pressure. The result is Peq, by the same expression as the screen in the main file of this skill. Peq must be positive. VIII-2 4.16.13 defines FA as the external tensile net-section force and neglects compression, so use the larger of F and zero unless the owner agrees to credit compression, and state the choice on the sheet. This treatment is common practice, but it is **not** the Code's own external-moment construction, which uses the flange ring properties. Report the pressure-only result beside the Peq result so the effect of the external loads is not buried.
2. **Gasket.** Take the basic seating width b0 from the contact width N, then the effective width b by the flat-facing rule of Eq. 4.16.1 to 4.16.3, which changes form at a b0 of 0.25 in (6 mm). For a ring joint, or any facing other than the flat rule, read b from the effective-width table. G is an input.
3. **Bolt loads (4.16.6).** In order: the hydrostatic end force H on the area inside G at Peq (use pi/4, not a rounded value); the gasket compression load Hp from b, G, m and Peq; the operating bolt load Wm1 as their sum; the seating minimum bolt load Wm2 from b, G and y; the required bolt area Am as the larger of Wm1 over Sb and Wm2 over Sa; the actual area Ab from the bolt count and the root area; and the seating design load Wg from the mean of Am and Ab at Sa. Ab must be at least Am. Wg grows with Ab, so oversized bolting raises the seating moment.
4. **Terms involving K (Table 4.16.4).** K is A over B and must exceed 1. Read T, Z, Y and U from the table's expressions and confirm their constants on the printed page.
5. **Hub terms (integral only).** The hub length parameter ho from B and g0 (from B and t for a loose ring), the ratios g1 over g0 and h over ho, the hub factors F, V and f from Table 4.16.5, then e, d and L from the table's expressions. L is 1 for a loose ring.
6. **Moment arms (Table 4.16.6).** hG from C and G; hD and hT by flange type. If the radial distance from the bolt circle to the hub comes out zero or negative, check the bolt circle against the hub.
7. **Forces.** HD on the bore area at Peq; HT as the remainder of H; HG as Wm1 less H, which is Hp.
8. **Bolt-spacing correction (Table 4.16.11) and moments.** Compare the actual bolt spacing, from C and the bolt count, with the threshold of twice the bolt diameter plus t; the correction factor is never below 1. The operating moment Mo is the sum of HD, HT and HG each times its arm; the seating moment Mg is Wg times hG. VIII-2 applies the correction when the user or a designated agent specifies it, so state on the sheet whether it was required; applying it is the conservative choice. **The correction scales the stress moments only; the rigidity moment is the uncorrected one.** Applying it to both puts J high by the same factor.
9. **Stresses (Table 4.16.8).** Operating case: Mo with Sf and Sn. Seating case: Mg with SfAmbient and SnAmbient. Work SH, SR and ST for an integral flange; a loose ring has ST only.
10. **Acceptance (Table 4.16.9).** Five checks per case, and the case utilization is the largest ratio: SH against the lesser of 1.5 Sf and 2.5 Sn (hub welded to pipe); SR against Sf; ST against Sf; the mean of SH and SR against Sf; the mean of SH and ST against Sf. If Sn is not available the cap is 1.5 Sf alone: say that the 2.5 Sn cap is unchecked. Sn must come from the same table line basis as Sf (B31.3 304.5.1(b): the product S x E x W).
11. **Rigidity (Table 4.16.10).** Use the uncorrected moments, with E at design temperature for the operating case and at ambient for seating. The rigidity factor KI is 0.3 for an integral flange and 0.2 for a loose one unless the user specifies otherwise. J is the ratio of the flange's rotation under the moment to the rotation the criterion allows, and it must not exceed 1. A flange can meet every stress limit and still have J above 1: it is too flexible to hold the gasket load, so leakage and seating are at risk. Do not ignore J.
12. **Reporting.** The flange is within the method only when Ab is at least Am, the worst case utilization is at most 1 and J is at most 1 in both cases. Name the governing case, the one with the larger utilization.

## Integral versus loose

| | Integral (weld-neck, hubbed) | Loose (ring, no hub) |
|---|---|---|
| Hub inputs | g0, g1 and h required, with g1 at least g0 | Not used |
| Stresses | SH, SR, ST | ST only |
| L | From the hub terms | 1 |
| Moment arm hD | From the bolt circle to the mid-thickness of the hub large end | Half the difference of C and B |
| Rigidity | The integral form of Table 4.16.10, with V, L and ho | The loose form, with the natural log of K |
| ho | From B and g0 | From B and t |

Running a loose flange as integral, or the reverse, changes the result materially; the flange type is on the basis interview. Not covered: welded slip-on, loose with hub, reverse, split loose, nut-stop and non-circular flanges.

## Hub factors F, V and f

In this edition the user reads F, V and f from the Table 4.16.5 equations (or the retired figures, which map to that table) and gives the three values with their source. Without them an integral flange stops at step 5; say so and do not estimate them. f has a floor of 1. A loose flange without a hub uses no hub factor.

The full plugin's engine can also evaluate the three factors itself from a reconstructed series, and it grades such a run as screening with reconstructed factors. That route needs the engine and is not available here.

Every result worked from this file is a hand calculation with result status screening. Report ratios and "within" or "exceeds"; write no issue-grade wording.

## Known limits

- External load treatment is the pressure-equivalent method of step 1, not the Code's Moe.
- Peq also enters the gasket-seating case, because Wg depends on Am and Am depends on Wm1, which depends on Peq. This is conservative for the seating bolt load, and the seating-case result moves with the external loads even though seating takes place before pressurisation.
- The VIII-2 4.16.7.2 Step 9(b) shear check (0.8 of the neck or pipe allowable on lap-joint and weld shear) and the Code's own Moe term (4.16.16, Table 4.16.7) are not worked here; name both on the sheet.
- Self-energizing gaskets are outside this sequence: it needs a contact width N above zero.
- G, N and b are gasket-geometry inputs; the facing is not checked against Table 4.16.3.
- Temperature effects (creep relaxation, thermal gradients) are not modelled; B16.5 2.5.2 advises caution above 200 C (Class 150) and 400 C (other classes).
- Hydrotest: work the sequence again with the test pressure and the test-condition allowables the user cites, if the owner requires the test case.
