import pytest
from datetime import date
from httpx import AsyncClient


def expense_payload(**overrides):
    defaults = {
        "title": "Team lunch",
        "amount": 45.50,
        "currency": "USD",
        "category": "food",
        "expense_date": str(date.today()),
        "notes": "Monthly team lunch",
    }
    return {**defaults, **overrides}


@pytest.mark.asyncio
async def test_create_expense(client: AsyncClient, auth_headers: dict):
    resp = await client.post("/expenses", json=expense_payload(), headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Team lunch"
    assert data["category"] == "food"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_expenses_only_own(client: AsyncClient, auth_headers: dict, second_user_headers: dict):
    await client.post("/expenses", json=expense_payload(title="My expense"), headers=auth_headers)
    await client.post("/expenses", json=expense_payload(title="Other expense"), headers=second_user_headers)

    resp = await client.get("/expenses", headers=auth_headers)
    assert resp.status_code == 200
    titles = [e["title"] for e in resp.json()]
    assert "Other expense" not in titles


@pytest.mark.asyncio
async def test_filter_by_category(client: AsyncClient, auth_headers: dict):
    await client.post("/expenses", json=expense_payload(title="Bus fare", category="transport"), headers=auth_headers)
    await client.post("/expenses", json=expense_payload(title="Dinner", category="food"), headers=auth_headers)

    resp = await client.get("/expenses?category=transport", headers=auth_headers)
    assert resp.status_code == 200
    results = resp.json()
    assert all(e["category"] == "transport" for e in results)


@pytest.mark.asyncio
async def test_summary_totals(client: AsyncClient, auth_headers: dict):
    today = str(date.today())
    month = today[:7]

    await client.post("/expenses", json=expense_payload(title="Food 1", amount=20.0, category="food", expense_date=today), headers=auth_headers)
    await client.post("/expenses", json=expense_payload(title="Food 2", amount=30.0, category="food", expense_date=today), headers=auth_headers)
    await client.post("/expenses", json=expense_payload(title="Taxi", amount=15.0, category="transport", expense_date=today), headers=auth_headers)

    resp = await client.get(f"/expenses/summary?month={month}", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_amount" in data
    assert "by_category" in data
    assert "count" in data
    assert data["by_category"].get("food", 0) >= 50.0


@pytest.mark.asyncio
async def test_update_expense(client: AsyncClient, auth_headers: dict):
    create_resp = await client.post("/expenses", json=expense_payload(), headers=auth_headers)
    expense_id = create_resp.json()["id"]

    resp = await client.patch(f"/expenses/{expense_id}", json={"title": "Updated lunch", "amount": 55.0}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated lunch"
    assert float(resp.json()["amount"]) == 55.0


@pytest.mark.asyncio
async def test_delete_expense(client: AsyncClient, auth_headers: dict):
    create_resp = await client.post("/expenses", json=expense_payload(title="To delete"), headers=auth_headers)
    expense_id = create_resp.json()["id"]

    del_resp = await client.delete(f"/expenses/{expense_id}", headers=auth_headers)
    assert del_resp.status_code == 204

    get_resp = await client.get(f"/expenses/{expense_id}", headers=auth_headers)
    assert get_resp.status_code == 404
