"""Finite sensitivity grid for the synthetic R1 comparisons. No device I/O."""
import argparse
from itertools import product
import json

from .scenarios import run_scenario

PROFILES = ("r0", "steady", "surge")
INITIAL_RPM = (0.0, 1800.0, 3000.0)
RESPONSE_S = (1.0, 3.0, 9.0)
ENERGY_TIE_J = 0.001
STEPS = 120


def prefer(baseline: float, supervisor: float) -> str:
    if abs(supervisor - baseline) <= ENERGY_TIE_J:
        return "tie"
    return "baseline" if baseline < supervisor else "supervisor"


def summarize_pair(baseline: dict, supervisor: dict) -> dict:
    a, b = baseline["energy_j"], supervisor["energy_j"]
    complete = (baseline["shutdown"] is None and supervisor["shutdown"] is None
                and baseline["admitted_seconds"] == supervisor["admitted_seconds"]
                == baseline["requested_seconds"] == supervisor["requested_seconds"])
    service = prefer(a["unserved"], b["unserved"]) if complete else "not_comparable"
    matched_storage = (prefer(a["battery_initial"], b["battery_initial"]) == "tie"
                       and prefer(a["battery_final"], b["battery_final"]) == "tie")
    return {
        "less_unserved": service,
        "less_mechanical_input_at_matched_service_and_storage": (
            prefer(a["mechanical_input"], b["mechanical_input"])
            if service == "tie" and matched_storage else "not_comparable"),
        "supervisor_minus_baseline_unserved_j": round(b["unserved"] - a["unserved"], 6),
        "supervisor_minus_baseline_mechanical_input_j": round(
            b["mechanical_input"] - a["mechanical_input"], 6),
        "supervisor_minus_baseline_final_storage_j": round(
            b["battery_final"] - a["battery_final"], 6),
    }


def run_sweep(*, overhead_w: float = 0.0) -> dict:
    cases = []
    service_counts = dict.fromkeys(("baseline", "supervisor", "tie", "not_comparable"), 0)
    input_counts = service_counts.copy()
    for profile, initial, response, enabled in product(PROFILES, INITIAL_RPM, RESPONSE_S, (False, True)):
        settings = {"battery_enabled": enabled, "initial_rpm": initial, "response_s": response}
        runs = [run_scenario(profile, STEPS, policy, overhead_w=overhead_w, **settings) for policy in ("baseline", "supervisor")]
        outcome = summarize_pair(*runs)
        service_counts[outcome["less_unserved"]] += 1
        input_counts[outcome["less_mechanical_input_at_matched_service_and_storage"]] += 1
        cases.append({"profile": profile, **settings, "runs": runs, "outcome": outcome})
    return {"kind": "SIMULATION_ONLY", "schema": "phigenerator.sensitivity.v1",
            "tie_tolerance_j": ENERGY_TIE_J, "seconds_per_run": STEPS,
            "pair_count": len(cases), "run_count": 2 * len(cases),
            "less_unserved": service_counts,
            "less_mechanical_input_at_matched_service_and_storage": input_counts,
            "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="omit detailed cases")
    args = parser.parse_args()
    result = run_sweep()
    if args.summary:
        result.pop("cases")
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
