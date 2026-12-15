from datetime import date
from decimal import Decimal

import pytest

from app.services import expenses
from app.services.dates import next_renewal_date


@pytest.mark.parametrize("cycle,expected", [
    ("Monthly", date(2027, 2, 15)), ("Quarterly", date(2027, 4, 15)),
    ("Half-Yearly", date(2027, 7, 15)), ("Yearly", date(2028, 1, 15)),
])
def test_renewal_examples_from_the_assignment(cycle, expected):
    assert next_renewal_date(date(2027, 1, 15), cycle) == expected


def test_month_end_is_clamped_and_then_restored():
    start = date(2027, 1, 31)
    feb = next_renewal_date(start, "Monthly", start)
    assert feb == date(2027, 2, 28)
    assert next_renewal_date(feb, "Monthly", start) == date(2027, 3, 31)


def test_leap_years():
    assert next_renewal_date(date(2028, 1, 31), "Monthly") == date(2028, 2, 29)
    assert next_renewal_date(date(2028, 2, 29), "Yearly") == date(2029, 2, 28)


def test_cost_examples_from_the_assignment():
    rows = [(Decimal("10000"), "Monthly"), (Decimal("24000"), "Yearly"), (Decimal("30000"), "Quarterly")]
    assert sum(expenses.monthly_equivalent(*r) for r in rows) == Decimal("22000")
    assert sum(expenses.annual_equivalent(*r) for r in rows) == Decimal("264000")


def test_utilization_and_unused_cost():
    assert expenses.utilization_percent(12, 20) == Decimal("60")
    assert expenses.is_low_utilization(9, 20)
    assert not expenses.is_low_utilization(10, 20)  # exactly 50% is not "below 50%"
    assert expenses.unused_license_monthly_cost(Decimal("24000"), "Yearly", 12, 20) == Decimal("800")
