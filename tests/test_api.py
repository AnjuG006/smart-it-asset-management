from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from app.services.dates import today_ist

TODAY = today_ist()


def day(offset: int) -> str:
    return (TODAY + timedelta(days=offset)).isoformat()


def employee(client, n=1, **over):
    body = {"employee_id": f"E{n}", "employee_name": f"Person {n}",
            "email": f"p{n}@example.com", "department": "Engineering", **over}
    return client.post("/employees", json=body)


def asset(client, n=1, **over):
    body = {"asset_code": f"A{n}", "asset_name": f"Laptop {n}", "asset_category": "Laptop",
            "brand": "Dell", "model": "X", "serial_number": f"SN{n}", "purchase_date": day(-100),
            "purchase_price": "50000.00", "warranty_expiry_date": day(200), **over}
    return client.post("/assets", json=body)


def subscription(client, **over):
    body = {"subscription_name": "Tool", "service_provider": "Acme",
            "subscription_category": "Security", "subscription_cost": "1200.00",
            "billing_cycle": "Monthly", "subscription_start_date": day(-100),
            "next_renewal_date": day(10), "total_licenses": 10, "used_licenses": 4, **over}
    return client.post("/subscriptions", json=body)


def data(response):
    return response.json()["data"]


def test_employee_id_and_email_are_unique_ignoring_case(client):
    assert employee(client, 1).status_code == 201
    assert employee(client, 2, employee_id="e1").status_code == 409
    duplicate = employee(client, 3, email="P1@EXAMPLE.COM")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"][0]["field"] == "email"


def test_employee_filter_and_update(client):
    employee(client, 1)
    pk = data(employee(client, 2, department="Finance"))["id"]
    assert [e["employee_id"] for e in data(client.get("/employees?department=Finance"))] == ["E2"]
    updated = client.patch(f"/employees/{pk}", json={"employment_status": "Inactive"})
    assert data(updated)["employment_status"] == "Inactive"


def test_asset_validation_and_default_status(client):
    created = asset(client)
    assert created.status_code == 201 and data(created)["asset_status"] == "Available"
    assert asset(client, 2, asset_code="a1").status_code == 409
    assert asset(client, 3, purchase_price="0").status_code == 422
    assert asset(client, 4, warranty_expiry_date=day(-101)).status_code == 422
    pk = data(created)["id"]
    assert client.patch(f"/assets/{pk}", json={"purchase_date": day(300)}).status_code == 422
    assert client.patch(f"/assets/{pk}", json={"asset_name": None}).status_code == 422


def test_assignment_lifecycle(client):
    first = data(employee(client, 1))["id"]
    second = data(employee(client, 2))["id"]
    pk = data(asset(client))["id"]

    assigned = client.post(f"/assets/{pk}/assign", json={"employee_id": first})
    assert data(assigned)["asset_status"] == "Assigned"
    assert client.post(f"/assets/{pk}/assign", json={"employee_id": second}).status_code == 409
    assert client.patch(f"/assets/{pk}", json={"asset_status": "Retired"}).status_code == 409
    assert len(data(client.get(f"/assets?assigned_employee_id={first}"))) == 1

    released = data(client.post(f"/assets/{pk}/unassign"))
    assert released["asset_status"] == "Available" and released["assigned_employee"] is None
    assert released["history"][0]["unassigned_at"] is not None
    assert client.post(f"/assets/{pk}/unassign").status_code == 409


def test_blocked_assignments(client):
    inactive = data(employee(client, 1, employment_status="Inactive"))["id"]
    active = data(employee(client, 2))["id"]
    pk = data(asset(client))["id"]
    assert client.post(f"/assets/{pk}/assign", json={"employee_id": inactive}).status_code == 409
    for state in ("Under Maintenance", "Retired"):
        client.patch(f"/assets/{pk}", json={"asset_status": state})
        assert client.post(f"/assets/{pk}/assign", json={"employee_id": active}).status_code == 409


def test_concurrent_assignment_has_one_winner(client):
    people = [data(employee(client, n))["id"] for n in range(1, 7)]
    pk = data(asset(client))["id"]
    with ThreadPoolExecutor(max_workers=6) as pool:
        codes = list(pool.map(
            lambda e: client.post(f"/assets/{pk}/assign", json={"employee_id": e}).status_code, people))
    assert sorted(codes) == [200] + [409] * 5


def test_search_filter_and_sort(client):
    asset(client, 1, purchase_price="100.00")
    asset(client, 2, purchase_price="300.00", asset_category="Monitor", asset_name="Big screen")
    codes = lambda url: [a["asset_code"] for a in data(client.get(url))]
    assert codes("/assets?sort_by=purchase_price&order=desc") == ["A2", "A1"]
    assert codes("/assets?category=Monitor&status=Available") == ["A2"]
    assert codes("/assets?q=sn2") == ["A2"]
    assert codes("/assets?q=%25") == []  # "%" is searched literally


def test_invalid_ids(client):
    assert client.get("/assets/999").status_code == 404
    assert client.get("/assets/abc").status_code == 422
    assert client.get("/assets/99999999999").status_code == 422
    assert client.get("/nowhere").json()["success"] is False


def test_subscription_validation(client):
    assert subscription(client, subscription_cost="-1").status_code == 422
    assert subscription(client, total_licenses=0).status_code == 422
    assert subscription(client, used_licenses=11).status_code == 422
    assert subscription(client, next_renewal_date=day(-200)).status_code == 422
    pk = data(subscription(client))["id"]
    assert client.patch(f"/subscriptions/{pk}", json={"total_licenses": 3}).status_code == 422


def test_renewal(client):
    pk = data(subscription(client, subscription_start_date="2027-01-15",
                           next_renewal_date="2027-01-15", billing_cycle="Quarterly"))["id"]
    body = {"expected_renewal_date": "2027-01-15"}
    renewed = client.post(f"/subscriptions/{pk}/renew", json=body)
    assert data(renewed)["next_renewal_date"] == "2027-04-15"
    assert len(data(renewed)["renewals"]) == 1
    assert client.post(f"/subscriptions/{pk}/renew", json=body).status_code == 409  # double click
    client.patch(f"/subscriptions/{pk}", json={"subscription_status": "Cancelled"})
    assert client.post(f"/subscriptions/{pk}/renew").status_code == 409


def test_dashboard(client):
    subscription(client, subscription_cost="10000", next_renewal_date=day(0))
    subscription(client, subscription_cost="24000", billing_cycle="Yearly", next_renewal_date=day(30))
    subscription(client, subscription_cost="30000", billing_cycle="Quarterly", next_renewal_date=day(31))
    subscription(client, subscription_cost="999", subscription_status="Cancelled")
    subscription(client, subscription_cost="999", subscription_status="Expired")
    asset(client, 1, warranty_expiry_date=day(30))
    asset(client, 2, warranty_expiry_date=day(31))
    retired = data(asset(client, 3, warranty_expiry_date=day(5)))["id"]
    client.patch(f"/assets/{retired}", json={"asset_status": "Retired"})

    summary = data(client.get("/dashboard/summary"))
    assert summary["monthly_subscription_expense"] == "22000.00"
    assert summary["annual_subscription_expense"] == "264000.00"
    assert summary["active_subscriptions"] == 3
    assert summary["renewals_due"] == 2
    assert summary["warranties_expiring"] == 1
    assert summary["total_assets"] == 3
    assert summary["total_purchase_value"] == "150000.00"
    assert summary["total_unused_licenses"] == 18
    assert summary["monthly_unused_license_cost"] == "13200.00"
    assert len(data(client.get("/dashboard/upcoming-renewals"))) == 2
    assert data(client.get("/dashboard/expenses"))["by_provider"][0]["monthly_cost"] == "22000.00"


def test_csv_export_neutralises_formulas(client):
    asset(client, 1, asset_name="=HYPERLINK(1)")
    response = client.get("/assets/export")
    assert response.headers["content-type"].startswith("text/csv")
    assert "'=HYPERLINK(1)" in response.text
