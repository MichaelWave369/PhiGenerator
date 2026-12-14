"""Deterministic safety supervisor for synthetic observations only."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Limits:
    min_rpm: float = 1200.0
    max_rpm: float = 3600.0
    max_temperature_c: float = 95.0
    max_power_w: float = 2400.0
    max_observation_age_s: float = 1.0

@dataclass(frozen=True)
class Decision:
    rpm_target: float
    shutdown: bool
    reason: str


def supervise(candidate_rpm: float, *, temperature_c: float, power_w: float,
              age_s: float, limits: Limits = Limits()) -> Decision:
    numbers = (candidate_rpm, temperature_c, power_w, age_s)
    if any(not isfinite(v) for v in numbers):
        return Decision(0.0, True, "nonfinite_telemetry")
    if age_s < 0 or age_s > limits.max_observation_age_s:
        return Decision(0.0, True, "stale_telemetry")
    if temperature_c >= limits.max_temperature_c:
        return Decision(0.0, True, "overtemperature")
    if power_w < 0 or power_w > limits.max_power_w:
        return Decision(0.0, True, "power_envelope")
    clamped = min(limits.max_rpm, max(limits.min_rpm, candidate_rpm))
    return Decision(clamped, False, "clamped" if clamped != candidate_rpm else "accepted")
