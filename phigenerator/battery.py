"""A synthetic energy store, not a battery, charger, or BMS interface."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Flow:
    charge_w: float
    discharge_w: float
    loss_j: float


@dataclass
class Battery:
    capacity_j: float = 7200.0
    stored_j: float = 1800.0
    max_charge_w: float = 300.0
    max_discharge_w: float = 450.0
    charge_efficiency: float = 0.9
    discharge_efficiency: float = 0.8

    def __post_init__(self):
        fields = (self.capacity_j, self.stored_j, self.max_charge_w, self.max_discharge_w,
                  self.charge_efficiency, self.discharge_efficiency)
        if (not all(isfinite(x) for x in fields) or not self.capacity_j > 0
                or not 0 <= self.stored_j <= self.capacity_j
                or min(self.max_charge_w, self.max_discharge_w) < 0
                or not 0 < self.charge_efficiency <= 1 or not 0 < self.discharge_efficiency <= 1):
            raise ValueError("invalid synthetic battery configuration")

    def step(self, *, surplus_w: float, deficit_w: float, dt_s: float = 1.0) -> Flow:
        if (not all(isfinite(x) for x in (surplus_w, deficit_w, dt_s))
                or not 0 < dt_s <= 1 or min(surplus_w, deficit_w) < 0 or (surplus_w and deficit_w)):
            raise ValueError("invalid or opposing battery flows")
        before = self.stored_j
        if surplus_w:
            charge_j = min(min(surplus_w, self.max_charge_w) * dt_s,
                           (self.capacity_j - before) / self.charge_efficiency)
            retained_j = min(charge_j * self.charge_efficiency, self.capacity_j - before)
            self.stored_j = min(self.capacity_j, before + retained_j)
            return Flow(charge_j / dt_s, 0.0, charge_j - retained_j)
        discharge_j = min(min(deficit_w, self.max_discharge_w) * dt_s,
                          before * self.discharge_efficiency)
        withdrawn_j = min(before, discharge_j / self.discharge_efficiency)
        self.stored_j = max(0.0, before - withdrawn_j)
        return Flow(0.0, discharge_j / dt_s, withdrawn_j - discharge_j)
