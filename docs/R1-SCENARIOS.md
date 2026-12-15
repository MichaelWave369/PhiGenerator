# R1 · Matched load and battery experiments

The four deterministic profiles are `r0`, `steady`, `surge` and `overload`.
One invocation compares two R0 generator target rules against the same
load horizon, separately with and without a small synthetic energy store.
Every enabled run begins with the same stored energy. The same simple
buffer policy is used with both governors: serve load first, request a
bounded top-up on low demand, and use the store to cover a deficit.
No learned model, hardware or device interfaces are involved.

The runner supervises the requested generator load before each one-second
step. On a refusal, the generator **and** store serve nothing at that
step or afterward. The report includes that remaining demand as unserved
rather than shortening the comparison horizon. The legacy R0 runner is
not changed by this rule.

Joules accrue from watts times seconds. Battery charge/discharge fields
are bus-side transfers; the stored-energy field excludes conversion loss.
System reconciliation uses unrounded totals internally:

    mechanical input = served load + generator loss + battery loss
                       + curtailed output + final stored energy − initial stored energy

Final SOC is a fraction of synthetic capacity. Energy numerically stored
or consumed is not a hardware measurement. This model omits voltage,
current, chemistry, thermal limits of the store, fuel, and physical
standby behavior. Its governor thresholds and store coefficients are
software fixtures, not engineering setpoints.

## Example: 120 seconds of surge

| Governor | Store | Unserved energy (J) | Mechanical input (J) | Final stored energy (J) |
|---|---|---:|---:|---:|
| Baseline | Off | 0 | 127,624 | 0 |
| Rule-based supervisor | Off | 9,457 | 125,225 | 0 |
| Baseline | On | 0 | 135,004 | 7,200 |
| Rule-based supervisor | On | 2,000 | 147,795 | 7,200 |

Rounded for display. With the buffer, the supervisory rule served more
of this load but drew more modeled mechanical energy. The baseline alone
served the full load in this specific run. Enabled cases start with
1,800 J in the store and finish with more, so raw input ratios are not
equivalent-efficiency comparisons. No real-world fuel or performance
claim follows.
