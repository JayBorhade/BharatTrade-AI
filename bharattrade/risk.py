"""Pure position-sizing helpers. These functions never place orders."""
from dataclasses import dataclass

@dataclass(frozen=True)
class PositionPlan:
    quantity: int
    risk_amount: float
    capital_required: float
    risk_per_share: float


def size_position(*, entry: float, stop: float, max_risk_inr: float, available_capital_inr: float) -> PositionPlan:
    values = (entry, stop, max_risk_inr, available_capital_inr)
    if any(v <= 0 for v in values):
        raise ValueError("All inputs must be positive.")
    if stop >= entry:
        raise ValueError("For a long trade, stop must be below entry.")
    risk_per_share = entry - stop
    qty_by_risk = int(max_risk_inr // risk_per_share)
    qty_by_capital = int(available_capital_inr // entry)
    quantity = max(0, min(qty_by_risk, qty_by_capital))
    return PositionPlan(quantity, round(quantity * risk_per_share, 2), round(quantity * entry, 2), round(risk_per_share, 2))
