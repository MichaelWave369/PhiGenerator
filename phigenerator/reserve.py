"""Compare a current-load speed reserve against both inherited policies. Simulation only."""
import argparse
from itertools import product
import json
from types import MappingProxyType

from .control import baseline_rpm, supervisor_rpm
from .scenarios import _run_profile
from .sensitivity import summarize_pair

RESERVE_W = 450.0
INITIAL_RPM = 1800.0
RESPONSE_S = (3.0, 9.0)
OVERHEAD_W = (0.0, 100.0, 200.0)
# Explicit new traces, frozen for this comparison; the final trace is a safety control.
PROFILES = MappingProxyType({
    "quiet_then_step": ((42, 250), (10, 2160), (18, 250), (20, 1000)),
    "staircase": ((15, 300), (15, 620), (15, 980), (15, 1300), (15, 1600), (15, 980)),
    "paired_bursts": ((18, 420), (5, 2050), (12, 540), (5, 2050), (50, 420)),
    "overload_control": ((30, 420), (1, 2410), (59, 900)),
})
INPUT_KEY = "less_mechanical_input_at_matched_service_and_storage"


def reserve_rpm(request_w: float) -> float:
    # The margin changes only the target. Admission still sees the actual request.
    return min(baseline_rpm(request_w), supervisor_rpm(request_w + RESERVE_W))


def run_study(*, include_cases: bool = True) -> dict:
    metrics = ("less_unserved", INPUT_KEY)
    comparisons = ("baseline", "supervisor")
    counts = {ref: {metric: dict.fromkeys((ref, "reserve", "tie", "not_comparable"), 0)
                    for metric in metrics} for ref in comparisons}
    cases = []
    for profile, response, battery, overhead in product(PROFILES, RESPONSE_S, (False, True), OVERHEAD_W):
        phases = PROFILES[profile]
        steps = sum(seconds for seconds, _ in phases)
        settings = dict(battery_enabled=battery, initial_rpm=INITIAL_RPM,
                        response_s=response, overhead_w=overhead)
        runs = {name: _run_profile(profile, phases, steps, name, policy, **settings)
                for name, policy in (("baseline", baseline_rpm), ("supervisor", supervisor_rpm),
                                     ("reserve", reserve_rpm))}
        outcomes = {}
        for ref in comparisons:
            pair = summarize_pair(runs[ref], runs["reserve"])
            outcome = {}
            for metric in metrics:
                result = pair[metric]
                label = {"baseline": ref, "supervisor": "reserve"}.get(result, result)
                outcome[metric] = label
                counts[ref][metric][label] += 1
            outcomes[ref] = outcome
        cases.append({"profile": profile, **settings, "runs": runs, "outcomes": outcomes})
    return {"kind": "SIMULATION_ONLY", "schema": "phigenerator.reserve-study.v1",
            "reserve_w_equivalent": RESERVE_W, "profiles": dict(PROFILES), "case_count": len(cases),
            "run_count": len(cases) * 3, "comparisons": counts,
            **({"cases": cases} if include_cases else {})}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="omit detailed cases")
    args = parser.parse_args()
    print(json.dumps(run_study(include_cases=not args.summary), indent=2,
                     sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
