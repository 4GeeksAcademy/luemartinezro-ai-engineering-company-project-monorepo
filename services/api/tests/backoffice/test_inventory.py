"""
Tests for the Inventory Management module.

Uses an in-memory SQLite database (via engine override) to test all
inventory CRUD endpoints with the standard auth fixtures.
"""

import pytest
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.main import app
from app.routers import inventory as inventory_router
from app.models.inventory import MedicalSupply, InboundOrder, OutboundOrder
from app.db.inventory import get_db


# ── Override the database dependency with an in-memory SQLite engine ────────

_test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

def _override_get_db():
    """Yield an in-memory SQLite session."""
    SQLModel.metadata.create_all(_test_engine)
    with Session(_test_engine) as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db


# ── Fixtures ────────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _reset_db():
    """Drop and re-create all tables before each test."""
    SQLModel.metadata.drop_all(_test_engine)
    SQLModel.metadata.create_all(_test_engine)
    yield


_supply_counter = 0


def _seed_supply(db: Session, sku_suffix: str = "") -> MedicalSupply:
    """Create a sample medical supply for testing."""
    global _supply_counter
    _supply_counter += 1
    sku = sku_suffix or f"TST-BAND-{_supply_counter:03d}"
    supply = MedicalSupply(
        name=f"Test Bandages {_supply_counter}",
        sku=sku,
        category="clinical_equipment",
        warehouse="austin_north",
        unit="box",
    )
    db.add(supply)
    db.commit()
    db.refresh(supply)
    return supply


# ── Tests: GET /inventory/products ──────────────────────────────────────────


class TestListProducts:
    """Tests for listing medical supplies."""

    def test_empty_list(self, client: TestClient, auth_headers: dict):
        """Should return an empty list when no products exist."""
        response = client.get("/inventory/products", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    def test_list_with_seeded_products(self, client: TestClient, auth_headers: dict):
        """Should return seeded products with computed stock."""
        with Session(_test_engine) as db:
            _seed_supply(db)
            _seed_supply(db)
            db.flush()  # ensure IDs are generated

        response = client.get("/inventory/products", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    def test_list_with_search_filter(self, client: TestClient, auth_headers: dict):
        """Should filter products by name search."""
        with Session(_test_engine) as db:
            s1 = MedicalSupply(name="Surgical Gloves", sku="SG-001", category="clinical_equipment", warehouse="austin_north")
            s2 = MedicalSupply(name="Face Masks", sku="FM-001", category="clinical_equipment", warehouse="austin_north")
            db.add(s1)
            db.add(s2)
            db.commit()
            db.flush()

        response = client.get("/inventory/products?search=gloves", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["name"] == "Surgical Gloves"

    def test_list_with_category_filter(self, client: TestClient, auth_headers: dict):
        """Should filter products by category."""
        with Session(_test_engine) as db:
            s1 = MedicalSupply(name="Monitor", sku="IT-001", category="it_system", warehouse="central")
            s2 = MedicalSupply(name="Bandages", sku="CL-001", category="clinical_equipment", warehouse="austin_north")
            db.add(s1)
            db.add(s2)
            db.commit()
            db.flush()

        response = client.get("/inventory/products?category=it_system", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["category"] == "it_system"

    def test_requires_auth(self, client: TestClient):
        """Should return 401 without authentication."""
        response = client.get("/inventory/products")
        assert response.status_code == 401


# ── Tests: POST /inventory/products ─────────────────────────────────────────


class TestCreateProduct:
    """Tests for creating medical supplies."""

    def test_create_valid_product(self, client: TestClient, auth_headers: dict):
        """Should create a new medical supply."""
        payload = {
            "name": "Surgical Scalpel",
            "sku": "SUP-SCALPEL-001",
            "category": "clinical_equipment",
            "warehouse": "austin_north",
            "unit": "unit",
        }
        response = client.post("/inventory/products", json=payload, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Surgical Scalpel"
        assert data["sku"] == "SUP-SCALPEL-001"
        assert float(data["current_stock"]) == 0.0
        assert data["is_active"] is True

    def test_create_duplicate_sku(self, client: TestClient, auth_headers: dict):
        """Should return 409 when SKU already exists."""
        payload = {
            "name": "Scalpel",
            "sku": "SUP-SCALPEL-001",
            "category": "clinical_equipment",
            "warehouse": "austin_north",
        }
        client.post("/inventory/products", json=payload, headers=auth_headers)
        response = client.post("/inventory/products", json=payload, headers=auth_headers)
        assert response.status_code == 409

    def test_requires_auth(self, client: TestClient):
        """Should return 401 without authentication."""
        response = client.post(
            "/inventory/products",
            json={"name": "Test", "sku": "TST-001", "category": "clinical_equipment", "warehouse": "austin_north"},
        )
        assert response.status_code == 401


# ── Tests: GET /inventory/products/{id} ─────────────────────────────────────


class TestGetProduct:
    """Tests for retrieving a single medical supply."""

    def test_get_existing_product(self, client: TestClient, auth_headers: dict):
        """Should return the product with computed stock."""
        with Session(_test_engine) as db:
            supply = _seed_supply(db)

        response = client.get(f"/inventory/products/{supply.id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == supply.id
        assert data["name"] == supply.name

    def test_get_nonexistent_product(self, client: TestClient, auth_headers: dict):
        """Should return 404 for non-existent product."""
        response = client.get("/inventory/products/9999", headers=auth_headers)
        assert response.status_code == 404


# ── Tests: PATCH /inventory/products/{id} ───────────────────────────────────


class TestUpdateProduct:
    """Tests for updating a medical supply."""

    def test_update_product_name(self, client: TestClient, auth_headers: dict):
        """Should update a product's name."""
        with Session(_test_engine) as db:
            supply = _seed_supply(db)

        response = client.patch(
            f"/inventory/products/{supply.id}",
            json={"name": "Updated Bandages"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Bandages"

    def test_update_nonexistent_product(self, client: TestClient, auth_headers: dict):
        """Should return 404 for non-existent product."""
        response = client.patch(
            "/inventory/products/9999",
            json={"name": "Test"},
            headers=auth_headers,
        )
        assert response.status_code == 404


# ── Tests: POST /inventory/orders/inbound ───────────────────────────────────


class TestCreateInboundOrder:
    """Tests for creating inbound orders."""

    def test_create_valid_inbound(self, client: TestClient, auth_headers: dict):
        """Should create an inbound order and update stock."""
        supply_id: int
        with Session(_test_engine) as db:
            supply = _seed_supply(db)
            supply_id = supply.id

        payload = {
            "medical_supply_id": supply_id,
            "quantity": "100",
            "warehouse": "austin_north",
        }
        response = client.post("/inventory/orders/inbound", json=payload, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert float(data["quantity"]) == 100.0
        assert data["warehouse"] == "austin_north"
        assert data["medical_supply_id"] == supply_id

        # Verify stock updated
        response = client.get(f"/inventory/products/{supply_id}", headers=auth_headers)
        assert float(response.json()["current_stock"]) == 100.0

    def test_inbound_nonexistent_supply(self, client: TestClient, auth_headers: dict):
        """Should return 404 when supply doesn't exist."""
        payload = {
            "medical_supply_id": 9999,
            "quantity": "10",
            "warehouse": "austin_north",
        }
        response = client.post("/inventory/orders/inbound", json=payload, headers=auth_headers)
        assert response.status_code == 404


# ── Tests: POST /inventory/orders/outbound ──────────────────────────────────


class TestCreateOutboundOrder:
    """Tests for creating outbound orders."""

    def test_create_valid_outbound(self, client: TestClient, auth_headers: dict):
        """Should create an outbound order if sufficient stock exists."""
        supply_id: int
        with Session(_test_engine) as db:
            supply = _seed_supply(db)
            supply_id = supply.id
            # Add inbound stock first
            inbound = InboundOrder(
                medical_supply_id=supply_id,
                quantity=Decimal("100"),
                user_uuid="1",
                warehouse="austin_north",
            )
            db.add(inbound)
            db.commit()

        payload = {
            "medical_supply_id": supply_id,
            "quantity": "30",
            "warehouse": "austin_north",
        }
        response = client.post("/inventory/orders/outbound", json=payload, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert float(data["quantity"]) == 30.0

        # Verify stock reduced
        response = client.get(f"/inventory/products/{supply_id}", headers=auth_headers)
        assert float(response.json()["current_stock"]) == 70.0

    def test_outbound_insufficient_stock(self, client: TestClient, auth_headers: dict):
        """Should return 400 when insufficient stock."""
        supply_id: int
        with Session(_test_engine) as db:
            supply = _seed_supply(db)
            supply_id = supply.id

        payload = {
            "medical_supply_id": supply_id,
            "quantity": "100",
            "warehouse": "austin_north",
        }
        response = client.post("/inventory/orders/outbound", json=payload, headers=auth_headers)
        assert response.status_code == 400
        assert "Insufficient stock" in response.json()["detail"]

    def test_outbound_nonexistent_supply(self, client: TestClient, auth_headers: dict):
        """Should return 404 when supply doesn't exist."""
        payload = {
            "medical_supply_id": 9999,
            "quantity": "10",
            "warehouse": "austin_north",
        }
        response = client.post("/inventory/orders/outbound", json=payload, headers=auth_headers)
        assert response.status_code == 404


# ── Tests: GET /inventory/orders ────────────────────────────────────────────


class TestListOrders:
    """Tests for listing orders."""

    def test_empty_orders(self, client: TestClient, auth_headers: dict):
        """Should return empty lists when no orders exist."""
        response = client.get("/inventory/orders", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total_inbound"] == 0
        assert data["total_outbound"] == 0

    def test_list_with_orders(self, client: TestClient, auth_headers: dict):
        """Should list both inbound and outbound orders."""
        with Session(_test_engine) as db:
            supply = _seed_supply(db)
            db.add(InboundOrder(
                medical_supply_id=supply.id, quantity=Decimal("50"),
                user_uuid="1", warehouse="austin_north",
            ))
            db.add(OutboundOrder(
                medical_supply_id=supply.id, quantity=Decimal("10"),
                user_uuid="1", warehouse="austin_north",
            ))
            db.commit()
            # Reference IDs inside session
            _ = supply.id

        response = client.get("/inventory/orders", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total_inbound"] == 1
        assert data["total_outbound"] == 1
        assert len(data["inbound"]) == 1
        assert len(data["outbound"]) == 1

    def test_requires_auth(self, client: TestClient):
        """Should return 401 without authentication."""
        response = client.get("/inventory/orders")
        assert response.status_code == 401


# ── Stock Computation ───────────────────────────────────────────────────────


class TestStockComputation:
    """Tests for the computed stock logic."""

    def test_stock_multiple_inbound_outbound(self, client: TestClient, auth_headers: dict):
        """Stock should be SUM(inbound) - SUM(outbound)."""
        supply_id: int
        with Session(_test_engine) as db:
            supply = _seed_supply(db)
            supply_id = supply.id
            db.add(InboundOrder(
                medical_supply_id=supply_id, quantity=Decimal("100"),
                user_uuid="1", warehouse="austin_north",
            ))
            db.add(InboundOrder(
                medical_supply_id=supply_id, quantity=Decimal("50"),
                user_uuid="1", warehouse="austin_north",
            ))
            db.add(OutboundOrder(
                medical_supply_id=supply_id, quantity=Decimal("30"),
                user_uuid="1", warehouse="austin_north",
            ))
            db.add(OutboundOrder(
                medical_supply_id=supply_id, quantity=Decimal("20"),
                user_uuid="1", warehouse="austin_north",
            ))
            db.commit()

        response = client.get(f"/inventory/products/{supply_id}", headers=auth_headers)
        # 100 + 50 - 30 - 20 = 100
        assert float(response.json()["current_stock"]) == 100.0

    def test_stock_independent_per_warehouse(self, client: TestClient, auth_headers: dict):
        """Stock should be computed per warehouse, not global."""
        supply_id: int
        with Session(_test_engine) as db:
            supply = _seed_supply(db)
            supply_id = supply.id
            db.add(InboundOrder(
                medical_supply_id=supply_id, quantity=Decimal("100"),
                user_uuid="1", warehouse="austin_north",
            ))
            db.add(InboundOrder(
                medical_supply_id=supply_id, quantity=Decimal("200"),
                user_uuid="1", warehouse="dallas_uptown",
            ))
            db.commit()

        # The supply is registered at "austin_north", so stock should be 100
        response = client.get(f"/inventory/products/{supply_id}", headers=auth_headers)
        # Note: the supply.warehouse is austin_north, so it only counts austin_north stock
        assert float(response.json()["current_stock"]) == 100.0

    def test_negative_stock_not_possible(self, client: TestClient, auth_headers: dict):
        """Should not allow outbound that would cause negative stock."""
        supply_id: int
        with Session(_test_engine) as db:
            supply = _seed_supply(db)
            supply_id = supply.id

        payload = {
            "medical_supply_id": supply_id,
            "quantity": "1",
            "warehouse": "austin_north",
        }
        response = client.post("/inventory/orders/outbound", json=payload, headers=auth_headers)
        assert response.status_code == 400