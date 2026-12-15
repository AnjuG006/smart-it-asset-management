"""Money rules. All arithmetic uses Decimal; rounding happens only for output,
so totals are not distorted by summing already-rounded values."""
from decimal import ROUND_HALF_UP, Decimal

from .dates import CYCLE_MONTHS

TWO_PLACES = Decimal("0.01")
LOW_UTILIZATION_THRESHOLD = Decimal("50")


def money(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def monthly_equivalent(cost: Decimal, billing_cycle: str) -> Decimal:
    """Unrounded monthly cost."""
    return cost / CYCLE_MONTHS[billing_cycle]


def annual_equivalent(cost: Decimal, billing_cycle: str) -> Decimal:
    return cost * (12 // CYCLE_MONTHS[billing_cycle])


def utilization_percent(used: int, total: int) -> Decimal:
    return Decimal(used) * 100 / Decimal(total)


def is_low_utilization(used: int, total: int) -> bool:
    return utilization_percent(used, total) < LOW_UTILIZATION_THRESHOLD


def unused_license_monthly_cost(cost: Decimal, billing_cycle: str, used: int, total: int) -> Decimal:
    """Monthly equivalent x (unused / purchased), unrounded. An estimate only."""
    return monthly_equivalent(cost, billing_cycle) * (total - used) / total
