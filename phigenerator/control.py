"""Auditable rule-based policies; 'supervisor' is not trained AI."""

def baseline_rpm(demand_w: float) -> float:
    return 3000.0


def supervisor_rpm(demand_w: float) -> float:
    # Greedy nominal capacity estimate for a deterministic comparison.
    return max(1200.0, min(3600.0, 3000.0 * demand_w / 2400.0))
