"""Command-line deterministic experiment harness."""
import argparse
import json
from .control import baseline_rpm, supervisor_rpm
from .safety import supervise
from .twin import Twin


def run(steps: int = 120, policy: str = "baseline") -> dict:
    if steps < 1 or steps > 100000:
        raise ValueError("steps must be between 1 and 100000")
    if policy not in ("baseline", "supervisor"):
        raise ValueError("unknown policy")
    twin = Twin()
    served_j = 0.0
    demanded_j = 0.0
    decisions = {}
    for t in range(steps):
        demand = (400.0, 1000.0, 1800.0, 800.0)[(t // 30) % 4]
        demanded_j += demand
        proposed = (baseline_rpm if policy == "baseline" else supervisor_rpm)(demand)
        decision = supervise(proposed, temperature_c=twin.temperature_c,
                             power_w=demand, age_s=0.0)
        decisions[decision.reason] = decisions.get(decision.reason, 0) + 1
        observation = twin.step(decision.rpm_target, demand)
        served_j += observation["output_w"]
        if decision.shutdown:
            # Shutdown is latched: no further simulated operation.
            break
    return {"kind": "SIMULATION_ONLY", "policy": policy,
            "policy_class": "deterministic_rules_not_ai",
            "seconds": twin.runtime_s, "demand_j": round(demanded_j, 4),
            "served_j": round(served_j, 4),
            "input_j": round(twin.energy_input_j, 4),
            "output_j": round(twin.energy_output_j, 4),
            "loss_j": round(twin.energy_loss_j, 4),
            "unserved_j": round(demanded_j - served_j, 4),
            "final_temperature_c": round(twin.temperature_c, 4),
            "decisions": decisions}


def main() -> None:
    parser = argparse.ArgumentParser(description="PhiGenerator synthetic simulation")
    parser.add_argument("--steps", type=int, default=120)
    parser.add_argument("--policy", choices=["baseline", "supervisor"], default="baseline")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = run(args.steps, args.policy)
    print(json.dumps(result, indent=2 if args.json else None, sort_keys=True))


if __name__ == "__main__":
    main()
