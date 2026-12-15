# R3 · Synthetic overhead crossover

Rerun all 54 fixed R2 pairs at five speed-cost coefficients: 0, 50,
100, 200, and 400 modeled W at 3000 rpm. For each admitted second,
add coefficient × (post-step modeled rpm / 3000)³ to the mechanical
input and generator loss. The positive coefficient runs report this
subset separately as speed_overhead; do not count it twice.
The term is deliberately a cost-only perturbation, not a torque or
fuel map. It cannot alter delivered power, battery state, protection
decisions, or the illustrative thermal state. No overhead is accrued
at or after refusal because the simulated operation stops.

| Coefficient (modeled W) | Baseline lower input | Supervisor lower input | Not comparable |
|---:|---:|---:|---:|
| 0 | 26 | 0 | 28 |
| 50 | 26 | 0 | 28 |
| 100 | 23 | 3 | 28 |
| 200 | 0 | 26 | 28 |
| 400 | 0 | 26 | 28 |

Input comparisons require both completed runs to match service and
starting/ending storage under the R2 tolerance. The baseline serves
more in the other 28 pairs at every level. The command records first
tested levels, not calibrated thresholds or continuous break-even
estimates. The result tests sensitivity to model structure, not the
performance, safety, efficiency, or fuel use of physical equipment.

Run `python -m phigenerator.overhead --summary` or omit the flag to
retain all case records. Zero overhead retains the R2 result exactly.
