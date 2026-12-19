# Spec format (the support_calc script)

Units: in, kip, ksi (f'c in psi; soil in ksf). Load blocks in CAESAR II mode may use
`"units": "lb-ft"` (CAESAR II English: lb and ft-lb, the default) or `"kip-in"`.

_This edition leaves out the sections of this file that describe the input file, the output envelope, the example calls and the engine history of the full plugin's script (Top level; pipes[].loads (CAESAR II restraint loads at the support node); design (assembly input); Outputs; Stand-alone modules; code_values; project_basis). The inputs a hand check needs are listed in this skill's main file._
