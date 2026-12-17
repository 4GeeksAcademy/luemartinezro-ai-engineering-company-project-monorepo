"""Tests for the /inventory endpoints."""

import pytest

from app.db.tinydb import get_table
from app.routers.inventory import PRODUCTS_TABLE


@pytest.fixture
def product_id():
    return get_table(PRODUCTS_TABLE).insert({
        "name": "Nitrile Examination Gloves (M)",
        "sku": "MS-GLV-NIT-M",
        "unit": "box of 100",
        "category": "medical_supplies",
        "supplier": "MedSupply Texas LLC",
        "min_stock": 10,
        "current_stock": 5,
    })


def test_requires_auth(client):
    assert client.get("/inventory/products").status_code == 401
    assert client.get("/inventory/orders").status_code == 401


def test_list_products(client, auth_headers, product_id):
    res = client.get("/inventory/products", headers=auth_headers)
    assert res.status_code == 200
    assert res.json()[0]["id"] == product_id
    assert res.json()[0]["current_stock"] == 5


def test_inbound_increases_stock(client, auth_headers, seeded_user, product_id):
    res = client.post("/inventory/orders/inbound", json={"product_id": product_id, "quantity": 7}, headers=auth_headers)
    assert res.status_code == 201
    body = res.json()
    assert body["order_type"] == "inbound"
    assert body["product_name"] == "Nitrile Examination Gloves (M)"
    assert body["user_uuid"] == str(seeded_user[0]["id"])
    stock = client.get(f"/inventory/products/{product_id}", headers=auth_headers).json()["current_stock"]
    assert stock == 12


def test_outbound_insufficient_stock(client, auth_headers, product_id):
    res = client.post("/inventory/orders/outbound", json={"product_id": product_id, "quantity": 6}, headers=auth_headers)
    assert res.status_code == 400
    assert "Insufficient stock" in res.json()["detail"]


def test_outbound_decreases_stock_and_history(client, auth_headers, product_id):
    res = client.post("/inventory/orders/outbound", json={"product_id": product_id, "quantity": 5}, headers=auth_headers)
    assert res.status_code == 201
    orders = client.get("/inventory/orders", headers=auth_headers).json()
    assert len(orders) == 1 and orders[0]["order_type"] == "outbound"
    stock = client.get(f"/inventory/products/{product_id}", headers=auth_headers).json()["current_stock"]
    assert stock == 0


def test_unknown_product_returns_404(client, auth_headers):
    res = client.post("/inventory/orders/inbound", json={"product_id": 999, "quantity": 1}, headers=auth_headers)
    assert res.status_code == 404
