"""Deliberately simplified energy-accounting generator digital twin.

Synthetic units: W, J, rpm, degrees Celsius and seconds. Not hardware-calibrated.
There is no actuator or physical I/O in this module.
"""
from dataclasses import dataclass
from math import isfinite

@dataclass
class Twin:
    rpm: float = 1800.0
    temperature_c: float = 25.0
    energy_input_j: float = 0.0
    energy_output_j: float = 0.0
    energy_loss_j: float = 0.0
    runtime_s: float = 0.0
    speed_response_s: float = 3.0

    def __post_init__(self):
        if (isinstance(self.speed_response_s, bool) or not isfinite(self.speed_response_s)
                or not 1 <= self.speed_response_s <= 30):
            raise ValueError("synthetic speed response must be 1 to 30 seconds")

    def step(self, target_rpm: float, demand_w: float, dt_s: float = 1.0) -> dict:
        if not all(isfinite(x) for x in (target_rpm, demand_w, dt_s)):
            raise ValueError("inputs must be finite")
        if dt_s <= 0 or dt_s > 1 or demand_w < 0 or target_rpm < 0:
            raise ValueError("invalid timestep, demand or speed")
        # First-order speed response; shutdown coasts toward zero.
        self.rpm += (target_rpm - self.rpm) * min(1.0, dt_s / self.speed_response_s)
        normalized = min(1.0, max(0.0, self.rpm / 3000.0))
        capacity_w = 2400.0 * normalized
        output_w = min(demand_w, capacity_w)
        # Synthetic conversion efficiency of 65%-82%; stays bounded below 100%.
        efficiency = 0.65 + 0.17 * normalized
        input_w = output_w / efficiency if output_w else 0.0
        loss_w = input_w - output_w
        self.temperature_c += dt_s * (0.003 * loss_w - 0.03 * (self.temperature_c - 25.0))
        self.energy_input_j += input_w * dt_s
        self.energy_output_j += output_w * dt_s
        self.energy_loss_j += loss_w * dt_s
        self.runtime_s += dt_s
        return {"rpm": round(self.rpm, 6), "output_w": round(output_w, 6),
                "unserved_w": round(demand_w - output_w, 6),
                "input_w": round(input_w, 6), "loss_w": round(loss_w, 6),
                "temperature_c": round(self.temperature_c, 6)}
