"""Deterministic, matched synthetic load and storage comparisons. No device I/O."""
import argparse
import json
from collections.abc import Callable
from math import isclose, isfinite
from types import MappingProxyType

from .battery import Battery, Flow
from .control import baseline_rpm, supervisor_rpm
from .safety import supervise
from .twin import Twin

# Each tuple contains (phase length in seconds, demanded W).
PROFILES = MappingProxyType({
    "r0": ((30, 400), (30, 1000), (30, 1800), (30, 800)),
    "steady": ((120, 900),),
    "surge": ((24, 300), (8, 2300), (12, 900), (6, 2150)),
    "overload": ((20, 400), (1, 2500), (99, 400)),
})
POLICIES = MappingProxyType({"baseline": baseline_rpm, "supervisor": supervisor_rpm})


def run_scenario(profile: str, steps: int, policy: str, *, battery_enabled: bool,
                 initial_rpm: float = 1800.0, response_s: float = 3.0,
                 overhead_w: float = 0.0) -> dict:
    if profile not in PROFILES or policy not in POLICIES:
        raise ValueError("unknown load profile or policy")
    return _run_profile(profile, PROFILES[profile], steps, policy, POLICIES[policy],
                        battery_enabled=battery_enabled, initial_rpm=initial_rpm,
                        response_s=response_s, overhead_w=overhead_w)


def _run_profile(profile: str, phases: tuple[tuple[int, int], ...], steps: int, policy: str,
                 target_rpm: Callable[[float], float], *, battery_enabled: bool,
                 initial_rpm: float, response_s: float, overhead_w: float) -> dict:
    """Shared simulation path for built-in experiment fixtures."""
    if isinstance(steps, bool) or not isinstance(steps, int) or not 1 <= steps <= 100000:
        raise ValueError("steps must be an integer between 1 and 100000")
    if type(battery_enabled) is not bool:
        raise ValueError("battery_enabled must be a boolean")

    cycle = tuple(w for seconds, w in phases for _ in range(seconds))
    cycles, remainder = divmod(steps, len(cycle))
    demand_j = cycles * sum(cycle) + sum(cycle[:remainder])
    if isinstance(initial_rpm, bool) or not isfinite(initial_rpm) or not 0 <= initial_rpm <= 3600:
        raise ValueError("invalid synthetic initial speed")
    if isinstance(overhead_w, bool) or not isfinite(overhead_w) or not 0 <= overhead_w <= 1000:
        raise ValueError("invalid synthetic speed overhead")
    twin = Twin(rpm=initial_rpm, speed_response_s=response_s)
    store = Battery() if battery_enabled else None
    initial_j = store.stored_j if store else 0.0
    served_j = charge_j = discharge_j = store_loss_j = curtailed_j = 0.0
    overhead_j = 0.0
    decisions = {}
    shutdown = None
    for t in range(steps):
        demand_w = float(cycle[t % len(cycle)])
        # Favor load first. During low demand, request only usable charging headroom.
        charge_request_w = (min(store.max_charge_w, max(0.0, (store.capacity_j - store.stored_j)
                                                       / store.charge_efficiency))
                            if store and demand_w <= 800 else 0.0)
        request_w = demand_w + charge_request_w
        decision = supervise(target_rpm(request_w), temperature_c=twin.temperature_c,
                             power_w=request_w, age_s=0.0)
        decisions[decision.reason] = decisions.get(decision.reason, 0) + 1
        if decision.shutdown:
            # Both source and buffer are disconnected for this step and the remaining horizon.
            shutdown = {"second_zero_based": t, "reason": decision.reason}
            break
        previous_j = twin.energy_output_j
        twin.step(decision.rpm_target, request_w)
        # Separate synthetic cost: one second of post-step speed overhead.
        # It is not coupled back to capacity, the thermal proxy, or admission.
        overhead_j += overhead_w * (twin.rpm / 3000.0) ** 3
        # The timestep is one second. Use the unrounded cumulative electrical output delta.
        generated_w = twin.energy_output_j - previous_j
        surplus_w = max(0.0, generated_w - demand_w)
        deficit_w = max(0.0, demand_w - generated_w)
        flow = store.step(surplus_w=surplus_w, deficit_w=deficit_w) if store else Flow(0, 0, 0)
        served_j += min(demand_w, generated_w + flow.discharge_w)
        charge_j += flow.charge_w
        discharge_j += flow.discharge_w
        store_loss_j += flow.loss_j
        curtailed_j += max(0.0, surplus_w - flow.charge_w)

    final_j = store.stored_j if store else 0.0
    mechanical_j = twin.energy_input_j + overhead_j
    generator_loss_j = twin.energy_loss_j + overhead_j
    accounted_j = served_j + generator_loss_j + store_loss_j + curtailed_j + final_j - initial_j
    if not isclose(mechanical_j, accounted_j, rel_tol=1e-10, abs_tol=1e-7):
        raise ArithmeticError("synthetic system energy balance failed")
    return {
        "kind": "SIMULATION_ONLY", "schema": "phigenerator.scenario.v1",
        "policy": policy, "policy_class": "deterministic_rules_not_ai", "profile": profile,
        "requested_seconds": steps, "admitted_seconds": int(twin.runtime_s), "shutdown": shutdown,
        "decisions": decisions,
        "energy_j": {key: round(value, 6) for key, value in {
            "demand": demand_j, "served": served_j, "unserved": max(0.0, demand_j - served_j),
            "mechanical_input": mechanical_j, "generator_output": twin.energy_output_j,
            "generator_loss": generator_loss_j, "battery_loss": store_loss_j,
            **({"speed_overhead": overhead_j} if overhead_w else {}),
            "battery_charge": charge_j, "battery_discharge": discharge_j,
            "battery_initial": initial_j, "battery_final": final_j,
            "curtailed": curtailed_j, "balance_error": mechanical_j - accounted_j,
        }.items()},
        "battery_enabled": battery_enabled,
        "battery_capacity_j": store.capacity_j if store else None,
        "battery_final_soc": round(final_j / store.capacity_j, 8) if store else None,
    }


def compare(profile: str, steps: int) -> dict:
    return {"kind": "SIMULATION_ONLY", "schema": "phigenerator.comparison.v1", "runs": [
        run_scenario(profile, steps, policy, battery_enabled=enabled)
        for enabled in (False, True) for policy in POLICIES
    ]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, default="surge")
    parser.add_argument("--steps", type=int, default=120)
    args = parser.parse_args()
    try:
        data = compare(args.profile, args.steps)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(data, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
