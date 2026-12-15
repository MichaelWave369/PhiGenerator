# R4: Current-load speed reserve

The candidate adds a fixed 450 W-equivalent margin to the current generator
request for the existing greedy RPM mapping, then caps the target at 3,000 RPM.
It sees no future load and does not tune itself. The margin changes the RPM
proposal only, never the admitted power, battery request, or independent guard.

Run `python -m phigenerator.reserve --summary` for counts or omit `--summary`
for all 144 individual runs (48 matched settings and three policies). The new
90-second traces cover a step, a staircase, paired bursts, and an intentional
overload. Cross each with 3/9 second synthetic speed response, battery off/on,
and 0/100/200 W synthetic speed cost at 3,000 RPM. All runs start at 1,800 RPM.
The fixtures and margin are explicit research choices, not a representative
workload sample or calibrated hardware settings.

| Reference | Reserve served more | Equal service | Reference served more | Fault setting |
|---|---:|---:|---:|---:|
| Greedy supervisor | 30 | 6 | 0 | 12 |
| Fixed speed | 0 | 12 | 24 | 12 |

For input cost, compare only completed pairs with unserved demand and starting
and ending stored energy each matched within 0.001 J. No greedy-supervisor pair
met those criteria. Of 12 eligible fixed-speed pairs, the reserve used less
modeled input in four and fixed speed used less in eight. All 12 overload
settings shut down all three policies before service at the fault step, leaving
the rest of the fixed horizon unserved; they were not ranked.

The reserve helps service relative to the greedy rule on these traces, but
does not beat fixed speed on service. This result neither qualifies the
candidate nor establishes a general policy ranking, real fuel savings, or
hardware safety. No physical I/O or device integration was added.
