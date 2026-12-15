"""Bounded synthetic speed-cost crossover, not a generator calibration."""
import argparse
import json

from .sensitivity import run_sweep

LEVELS_W = (0.0, 50.0, 100.0, 200.0, 400.0)
INPUT_KEY = "less_mechanical_input_at_matched_service_and_storage"


def run_study() -> dict:
    levels = []
    first_wins = {}
    for watts in LEVELS_W:
        report = run_sweep(overhead_w=watts)
        for case in report["cases"]:
            key = (case["profile"], case["initial_rpm"], case["response_s"], case["battery_enabled"])
            if case["outcome"][INPUT_KEY] == "supervisor" and key not in first_wins:
                first_wins[key] = {"profile": key[0], "initial_rpm": key[1],
                                   "response_s": key[2], "battery_enabled": key[3],
                                   "first_tested_supervisor_win_w_at_3000_rpm": watts}
        levels.append({"overhead_w_at_3000_rpm": watts, "sweep": report})
    return {"kind": "SIMULATION_ONLY", "schema": "phigenerator.speed-overhead.v1",
            "cost_model": "coefficient times (modeled rpm / 3000)^3; admitted steps only",
            "run_count": sum(level["sweep"]["run_count"] for level in levels),
            "levels": levels, "first_tested_supervisor_wins": list(first_wins.values())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="omit individual run records")
    args = parser.parse_args()
    study = run_study()
    if args.summary:
        for level in study["levels"]:
            level["sweep"].pop("cases")
    print(json.dumps(study, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
