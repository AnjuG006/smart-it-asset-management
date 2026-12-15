from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_, select

from ..deps import DB, ResourceId, contains, get_or_404
from ..errors import conflict, invalid
from ..models import Subscription, SubscriptionRenewal
from ..responses import Envelope, csv_response, ok
from ..schemas import (BillingCycle, RenewalOut, RenewRequest, SubscriptionCategory,
                       SubscriptionCreate, SubscriptionDetailOut, SubscriptionOut,
                       SubscriptionStatus, SubscriptionUpdate)
from ..services.dates import next_renewal_date

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


class SubscriptionFilters:
    def __init__(
        self,
        status: SubscriptionStatus | None = None,
        category: SubscriptionCategory | None = None,
        billing_cycle: BillingCycle | None = None,
        q: str | None = Query(None, description="Search name or provider"),
        sort_by: Literal["subscription_name", "subscription_cost", "next_renewal_date"] = "next_renewal_date",
        order: Literal["asc", "desc"] = "asc",
    ):
        self.status, self.category, self.billing_cycle = status, category, billing_cycle
        self.q, self.sort_by, self.order = q, sort_by, order

    def query(self):
        query = select(Subscription)
        if self.status:
            query = query.where(Subscription.subscription_status == self.status)
        if self.category:
            query = query.where(Subscription.subscription_category == self.category)
        if self.billing_cycle:
            query = query.where(Subscription.billing_cycle == self.billing_cycle)
        if self.q and self.q.strip():
            pattern = contains(self.q.strip())
            query = query.where(or_(Subscription.subscription_name.ilike(pattern),
                                    Subscription.service_provider.ilike(pattern)))
        column = getattr(Subscription, self.sort_by)
        return query.order_by(column.desc() if self.order == "desc" else column.asc(), Subscription.id)


def _check_rules(data: dict) -> None:
    """Rules that involve two fields, checked against the final state of the row."""
    if data["used_licenses"] > data["total_licenses"]:
        raise invalid("Used licenses cannot exceed purchased licenses.", "used_licenses")
    if data["next_renewal_date"] < data["subscription_start_date"]:
        raise invalid("Next renewal date cannot be earlier than the start date.", "next_renewal_date")


def _detail(db: DB, subscription: Subscription) -> SubscriptionDetailOut:
    db.refresh(subscription)
    renewals = db.scalars(
        select(SubscriptionRenewal)
        .where(SubscriptionRenewal.subscription_id == subscription.id)
        .order_by(SubscriptionRenewal.renewed_at.desc(), SubscriptionRenewal.id.desc())
    ).all()
    out = SubscriptionDetailOut.model_validate(subscription)
    out.renewals = [RenewalOut.model_validate(row) for row in renewals]
    return out


@router.post("", status_code=status.HTTP_201_CREATED, response_model=Envelope[SubscriptionDetailOut])
def create_subscription(payload: SubscriptionCreate, db: DB):
    data = payload.model_dump()
    _check_rules(data)
    subscription = Subscription(**data)
    db.add(subscription)
    db.commit()
    return ok(_detail(db, subscription), "Subscription created successfully.")


@router.get("", response_model=Envelope[list[SubscriptionOut]])
def list_subscriptions(db: DB, filters: SubscriptionFilters = Depends()):
    return ok(db.scalars(filters.query()).all())


@router.get("/export", summary="Download the filtered subscription list as CSV")
def export_subscriptions(db: DB, filters: SubscriptionFilters = Depends()):
    header = ["Name", "Provider", "Category", "Cost (INR)", "Billing Cycle", "Start Date",
              "Next Renewal", "Purchased Licenses", "Used Licenses", "Status", "Auto-Renewal"]
    rows = [[s.subscription_name, s.service_provider, s.subscription_category, s.subscription_cost,
             s.billing_cycle, s.subscription_start_date, s.next_renewal_date, s.total_licenses,
             s.used_licenses, s.subscription_status, "Yes" if s.auto_renewal else "No"]
            for s in db.scalars(filters.query()).all()]
    return csv_response("subscriptions.csv", header, rows)


@router.get("/{subscription_pk}", response_model=Envelope[SubscriptionDetailOut])
def get_subscription(subscription_pk: ResourceId, db: DB):
    return ok(_detail(db, get_or_404(db, Subscription, subscription_pk, "Subscription")))


@router.patch("/{subscription_pk}", response_model=Envelope[SubscriptionDetailOut])
def update_subscription(subscription_pk: ResourceId, payload: SubscriptionUpdate, db: DB):
    subscription = get_or_404(db, Subscription, subscription_pk, "Subscription", lock=True)
    data = payload.model_dump(exclude_unset=True)
    merged = {
        field: data.get(field, getattr(subscription, field))
        for field in ("used_licenses", "total_licenses", "next_renewal_date", "subscription_start_date")
    }
    _check_rules(merged)
    for field, value in data.items():
        setattr(subscription, field, value)
    db.commit()
    return ok(_detail(db, subscription), "Subscription updated successfully.")


@router.post("/{subscription_pk}/renew", response_model=Envelope[SubscriptionDetailOut])
def renew_subscription(subscription_pk: ResourceId, db: DB, payload: RenewRequest | None = None):
    subscription = get_or_404(db, Subscription, subscription_pk, "Subscription", lock=True)
    if subscription.subscription_status != "Active":
        raise conflict(f"Only active subscriptions can be renewed. This one is "
                       f"{subscription.subscription_status}.")
    previous = subscription.next_renewal_date
    expected = payload.expected_renewal_date if payload else None
    if expected and expected != previous:
        raise conflict("The renewal date has changed since you loaded it. Refresh and try again.")

    new = next_renewal_date(previous, subscription.billing_cycle, subscription.subscription_start_date)
    subscription.next_renewal_date = new
    db.add(SubscriptionRenewal(
        subscription_id=subscription.id, previous_renewal_date=previous, new_renewal_date=new,
        cost=subscription.subscription_cost, billing_cycle=subscription.billing_cycle))
    db.commit()
    return ok(_detail(db, subscription), f"Renewed. Next renewal is {new.strftime('%d %B %Y')}.")
