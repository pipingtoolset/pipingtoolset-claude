# What it computes, and what it refuses

One page, for deciding whether to trust it on a job.

**The rule for every skill:** a script does the arithmetic, you supply every code-table value, and
anything you leave out is marked ASSUMED on the calc sheet. A result is a check for an engineer to
review. It is not a sealed calculation.

| Skill | It computes | You bring | It will not |
|---|---|---|---|
| `pipe-stress-check` | Sustained, occasional and expansion hand checks; the f factor by edition; the formal-analysis exemption; spans | Allowable stresses, moduli and SIFs from your copy | Compute or recall a SIF, or assume f = 1.0 without a cycle count |
| `load-case-builder` | Complete B31.1 / B31.3 static case sets for CAESAR II and AutoPIPE, with a checklist and an extraction table | States, occasional loads, edition | Fill in an occasional load or an edition you did not give |
| `pipe-support` | Arm, column, welds, base plate, anchors and pier for your restraint loads, with ranked alternatives | Loads, geometry, the anchor's evaluation report | Give a "typical" anchor value, or pass a support while a check is on hold |
| `nozzle-load` | Pump, compressor, turbine, exchanger, heater, tank and vessel nozzle checks against the allowables you read | The allowable row, axes and load point | Quote an equipment load table |
| `bolted-flange` | The equivalent-pressure screen first, then the detailed flange analysis | Rating, dimensions, gasket factors, allowables | Call the screen a stress check |
| `stress-import` | An analysis-ready PCF with every support on a node, from drawings, PCF or model exports | The drawing or export, your site's symbol keys | Move geometry to make a file import |

## Where numbers come from

| Source | Used for |
|---|---|
| You, from your licensed copy | Allowables, ratings, SIFs, load tables, gasket and anchor data |
| The optional connector, with your paid plan | The same tables, each value with its standard, edition, table and row |
| Built into `pipe-support`, and listed in its `code-basis.md` | AISC shapes and AISC 360 factors, ASCE 7-22 and ACI 318 factors |
| The assistant's memory | Nothing. Ask for "just the number" and the answer should be no |

## When it stops

- **FAIL** is reported with its clause and the load combination that governs.
- **Manual check required** means a needed input or check is missing. It is not a pass.
- **Screening** means a quick test, not the full analysis.

## If it gets something wrong

Open a [wrong-number report](https://github.com/pipingtoolset/pipingtoolset-claude/issues/new/choose). A fix that
could have made an earlier result unsafe is labelled **UNCONSERVATIVE-FIX** in the
[changelog](../CHANGELOG.md).
