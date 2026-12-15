"""Everything here is computed from database rows at request time."""
from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter
from sqlalchemy import func, select

from ..deps import DB
from ..models import Asset, Subscription
from ..responses import ok
from ..schemas import AssetOut, SubscriptionOut
from ..services import expenses
from ..services.dates import ALERT_WINDOW_DAYS, alert_window_end, today_ist

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

ZERO = Decimal("0")


def _active_subscriptions(db: DB) -> list[Subscription]:
    """Cancelled and Expired subscriptions never count towards recurring expense."""
    return list(db.scalars(select(Subscription).where(Subscription.subscription_status == "Active")))


def _upcoming_renewals(db: DB) -> list[Subscription]:
    return list(db.scalars(
        select(Subscription)
        .where(Subscription.subscription_status == "Active",
               Subscription.next_renewal_date.between(today_ist(), alert_window_end()))
        .order_by(Subscription.next_renewal_date, Subscription.id)))


def _expiring_warranties(db: DB) -> list[Asset]:
    return list(db.scalars(
        select(Asset)
        .where(Asset.asset_status != "Retired",
               Asset.warranty_expiry_date.between(today_ist(), alert_window_end()))
        .order_by(Asset.warranty_expiry_date, Asset.id)))


def _count_by(db: DB, column) -> list[dict]:
    rows = db.execute(select(column, func.count()).group_by(column).order_by(func.count().desc(), column))
    return [{"label": label, "count": count} for label, count in rows]


@router.get("/summary", summary="Summary cards, asset distribution and expiring warranties")
def summary(db: DB):
    by_status = {row["label"]: row["count"] for row in _count_by(db, Asset.asset_status)}
    purchase_value = db.scalar(select(func.coalesce(func.sum(Asset.purchase_price), 0)))
    active = _active_subscriptions(db)
    monthly = sum((expenses.monthly_equivalent(s.subscription_cost, s.billing_cycle) for s in active), ZERO)
    annual = sum((expenses.annual_equivalent(s.subscription_cost, s.billing_cycle) for s in active), ZERO)
    unused_cost = sum((expenses.unused_license_monthly_cost(
        s.subscription_cost, s.billing_cycle, s.used_licenses, s.total_licenses) for s in active), ZERO)
    warranties = _expiring_warranties(db)

    return ok({
        "as_of": today_ist(),
        "window_days": ALERT_WINDOW_DAYS,
        "total_assets": sum(by_status.values()),
        "assigned_assets": by_status.get("Assigned", 0),
        "available_assets": by_status.get("Available", 0),
        "maintenance_assets": by_status.get("Under Maintenance", 0),
        "total_purchase_value": str(expenses.money(Decimal(purchase_value))),
        "active_subscriptions": len(active),
        "monthly_subscription_expense": str(expenses.money(monthly)),
        "annual_subscription_expense": str(expenses.money(annual)),
        "renewals_due": len(_upcoming_renewals(db)),
        "warranties_expiring": len(warranties),
        "total_unused_licenses": sum(s.total_licenses - s.used_licenses for s in active),
        "monthly_unused_license_cost": str(expenses.money(unused_cost)),
        "assets_by_category": _count_by(db, Asset.asset_category),
        "assets_by_status": _count_by(db, Asset.asset_status),
        "expiring_warranties": [AssetOut.model_validate(a) for a in warranties],
    })


@router.get("/expenses", summary="Monthly equivalent expense breakdown and license utilization")
def expense_breakdown(db: DB):
    active = _active_subscriptions(db)
    by_category: dict[str, Decimal] = defaultdict(Decimal)
    by_provider: dict[str, Decimal] = defaultdict(Decimal)
    for s in active:
        cost = expenses.monthly_equivalent(s.subscription_cost, s.billing_cycle)
        by_category[s.subscription_category] += cost
        by_provider[s.service_provider] += cost

    def ranked(totals):
        return [{"label": k, "monthly_cost": str(expenses.money(v))}
                for k, v in sorted(totals.items(), key=lambda item: (-item[1], item[0]))]

    utilization = sorted((SubscriptionOut.model_validate(s) for s in active),
                         key=lambda s: (s.license_utilization, s.subscription_name))
    return ok({
        "by_category": ranked(by_category),
        "by_provider": ranked(by_provider),
        "license_utilization": utilization,
    })


@router.get("/upcoming-renewals", summary="Active subscriptions renewing within 30 days (IST)")
def upcoming_renewals(db: DB):
    return ok([SubscriptionOut.model_validate(s) for s in _upcoming_renewals(db)])
