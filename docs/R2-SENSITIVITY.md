# R2 · Synthetic sensitivity sweep

The 120-second experiment pairs the baseline and the rule-based
supervisor under the same conditions. It crosses three load profiles
(R0, steady and surge), three initial speeds (0, 1800, 3000 modeled rpm),
three synthetic response constants (1, 3, 9 seconds) and both storage
settings: 54 pairs or 108 simulations. These are fixed inputs, not a
sample from a real generator population. The simulator’s protection rules
and default R0/R1 numerical behavior are unchanged.

Compare unserved energy first, with a 0.001 J tie tolerance. Compare
mechanical input only if both runs completed without shutdown, unserved
energy matched, and both starting and ending stored energy matched
within that same tolerance. Keep all raw differences even when a pair is
not eligible for the input comparison. No ratio is labeled fuel economy.

## Observed on the fixed grid

- Baseline left less load unserved in **28 of 54** pairs and tied in **26**.
- In the **26** comparable pairs, baseline used less modeled mechanical
  input in all 26. The other 28 pairs were not eligible for an input ranking.
- The supervisory rule did not win either qualified comparison.

The synthetic plant explicitly makes conversion efficiency increase with
speed and charges no idle fuel or mechanical overhead. That can favor
the fixed-speed baseline; spreading the initial speeds and response
constants does not test those structural assumptions. These counts are
neither statistical confidence nor a prediction for hardware. The next
useful modeling change is to test an explicit, clearly synthetic
speed-dependent overhead term and look for policy crossover before
attempting controller optimization.
