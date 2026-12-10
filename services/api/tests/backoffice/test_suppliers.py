"""
Tests for Supplier management endpoints (/suppliers).

Happy path:    Create, list, get, update rate, toggle status, delete
Edge case:     Filter by country, empty categories
Failure mode:  Invalid country, zero rate, not found, delete missing
"""

import pytest


class TestCreateSupplier:
    """POST /suppliers"""

    def test_create_supplier(self, client, supplier_payload):
        """Happy path: valid supplier data creates a record with 201."""
        response = client.post("/suppliers", json=supplier_payload)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "MedSupply Texas LLC"
        assert data["country"] == "US"
        assert data["status"] == "active"
        assert data["rate"] == 1500.00
        assert "id" in data
        assert "updated_at" in data

    def test_create_supplier_invalid_country(self, client):
        """Failure: country other than US/UK returns 422."""
        payload = {
            "name": "Invalid Supplier",
            "country": "CA",
            "categories": ["MEDICAL_SUPPLIES"],
            "rate": 1000.00,
            "status": "active",
        }
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_create_supplier_zero_rate(self, client):
        """Edge: rate of 0 returns 422."""
        payload = {
            "name": "Free Supplier",
            "country": "US",
            "categories": ["MEDICAL_SUPPLIES"],
            "rate": 0,
            "status": "active",
        }
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_create_supplier_empty_name(self, client):
        """Edge: too-short name returns 422."""
        payload = {
            "name": "A",
            "country": "US",
            "categories": ["MEDICAL_SUPPLIES"],
            "rate": 500.00,
            "status": "active",
        }
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422


class TestListSuppliers:
    """GET /suppliers"""

    def test_list_all_suppliers(self, client, seeded_supplier):
        """Happy path: GET returns a list of suppliers."""
        response = client.get("/suppliers")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_filter_by_country(self, client, seeded_supplier, supplier_payload):
        """Edge: country filter returns only matching suppliers."""
        # Also add a UK supplier
        uk_payload = {
            "name": "UK Pharma Distributors",
            "country": "UK",
            "categories": ["PHARMACEUTICALS"],
            "rate": 3000.00,
            "status": "active",
        }
        client.post("/suppliers", json=uk_payload)

        us_response = client.get("/suppliers?country=US")
        uk_response = client.get("/suppliers?country=UK")

        assert us_response.status_code == 200
        uk_data = uk_response.json()
        assert all(s["country"] == "UK" for s in uk_data)

    def test_filter_invalid_country(self, client):
        """Failure: invalid country filter returns 400."""
        response = client.get("/suppliers?country=MX")
        assert response.status_code == 400


class TestGetSupplier:
    """GET /suppliers/{id}"""

    def test_get_supplier_by_id(self, client, seeded_supplier):
        """Happy path: existing supplier returns 200."""
        supplier_id = seeded_supplier["id"]
        response = client.get(f"/suppliers/{supplier_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == supplier_id
        assert data["name"] == "PharmaCare Solutions"

    def test_get_supplier_not_found(self, client):
        """Failure: non-existent ID returns 404."""
        response = client.get("/suppliers/99999")
        assert response.status_code == 404


class TestUpdateSupplierRate:
    """PATCH /suppliers/{id}/rate"""

    def test_update_rate_valid(self, client, seeded_supplier):
        """Happy path: valid rate update succeeds."""
        supplier_id = seeded_supplier["id"]
        response = client.patch(
            f"/suppliers/{supplier_id}/rate",
            json={"rate": 3500.00},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["rate"] == 3500.00
        assert "updated_at" in data

    def test_update_rate_negative(self, client, seeded_supplier):
        """Failure: negative rate returns 422."""
        supplier_id = seeded_supplier["id"]
        response = client.patch(
            f"/suppliers/{supplier_id}/rate",
            json={"rate": -100},
        )
        assert response.status_code == 422

    def test_update_rate_not_found(self, client):
        """Failure: non-existent supplier returns 404."""
        response = client.patch(
            "/suppliers/99999/rate",
            json={"rate": 1000.00},
        )
        assert response.status_code == 404


class TestUpdateSupplierStatus:
    """PATCH /suppliers/{id}/status"""

    def test_toggle_status(self, client, seeded_supplier):
        """Happy path: status change to suspended works."""
        supplier_id = seeded_supplier["id"]
        response = client.patch(
            f"/suppliers/{supplier_id}/status",
            json={"status": "suspended"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "suspended"

    def test_invalid_status_value(self, client, seeded_supplier):
        """Failure: invalid status value returns 422."""
        supplier_id = seeded_supplier["id"]
        response = client.patch(
            f"/suppliers/{supplier_id}/status",
            json={"status": "archived"},
        )
        assert response.status_code == 422


class TestDeleteSupplier:
    """DELETE /suppliers/{id}"""

    def test_delete_supplier(self, client, seeded_supplier):
        """Happy path: delete returns 204."""
        supplier_id = seeded_supplier["id"]
        response = client.delete(f"/suppliers/{supplier_id}")
        assert response.status_code == 204

        # Verify it's gone
        get_response = client.get(f"/suppliers/{supplier_id}")
        assert get_response.status_code == 404

    def test_delete_supplier_not_found(self, client):
        """Failure: delete on missing ID returns 404."""
        response = client.delete("/suppliers/99999")
        assert response.status_code == 404