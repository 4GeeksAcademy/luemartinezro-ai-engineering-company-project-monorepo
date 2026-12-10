"""
Tests for Incident Management endpoints (/api/incidents).

Happy path:    Create, list, get, update status, get summary
Edge case:     Invalid status transition, empty title, final state
Failure mode:  Not found, invalid category
"""

import pytest


class TestCreateIncident:
    """POST /api/incidents"""

    def test_create_incident_valid(self, client, incident_payload):
        """Happy path: valid incident returns 201 with proper fields."""
        response = client.post("/api/incidents", json=incident_payload)
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "EHR system timeout"
        assert data["status"] == "open"
        assert data["category"] == "it_system"
        assert data["origin"] == "branch"
        assert data["branch"] == "austin_north"
        assert data["id"].startswith("INC-")
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_incident_empty_title(self, client):
        """Edge case: empty title returns 422 (Pydantic min_length validation)."""
        payload = {
            "title": "",
            "description": "Some description",
            "category": "it_system",
            "origin": "branch",
            "branch": "central",
        }
        response = client.post("/api/incidents", json=payload)
        assert response.status_code == 422

    def test_create_incident_invalid_category(self, client):
        """Failure: invalid category returns 422."""
        payload = {
            "title": "Test incident",
            "description": "Some description",
            "category": "invalid_category",
            "origin": "branch",
            "branch": "central",
        }
        response = client.post("/api/incidents", json=payload)
        assert response.status_code == 422

    def test_create_incident_empty_description(self, client):
        """Edge case: empty description returns 422 (Pydantic min_length validation)."""
        payload = {
            "title": "Test incident",
            "description": "",
            "category": "it_system",
            "origin": "branch",
            "branch": "central",
        }
        response = client.post("/api/incidents", json=payload)
        assert response.status_code == 422


class TestListIncidents:
    """GET /api/incidents"""

    def test_list_incidents(self, client, seeded_incident):
        """Happy path: GET returns list of incidents."""
        response = client.get("/api/incidents")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_list_incidents_empty(self, client):
        """Edge case: empty DB returns empty list, not error."""
        response = client.get("/api/incidents")
        assert response.status_code == 200
        assert response.json() == []

    def test_filter_by_status(self, client, seeded_incident):
        """Edge case: filtering by status returns matching incidents."""
        response = client.get("/api/incidents?status=open")
        assert response.status_code == 200
        data = response.json()
        assert all(i["status"] == "open" for i in data)

    def test_filter_by_category_no_match(self, client):
        """Edge case: filter with no matches returns empty list."""
        # Create one incident first so DB isn't empty
        response = client.get("/api/incidents?category=clinical_equipment")
        assert response.status_code == 200
        assert response.json() == []


class TestGetIncident:
    """GET /api/incidents/{id}"""

    def test_get_incident_by_id(self, client, seeded_incident):
        """Happy path: existing incident returns 200."""
        incident_id = seeded_incident["id"]
        response = client.get(f"/api/incidents/{incident_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == incident_id

    def test_get_incident_not_found(self, client):
        """Failure: non-existent ID returns 404."""
        response = client.get("/api/incidents/INC-99999")
        assert response.status_code == 404


class TestUpdateIncidentStatus:
    """PATCH /api/incidents/{id}/status"""

    def test_update_status_open_to_in_progress(self, client, seeded_incident):
        """Happy path: open → in_progress succeeds."""
        incident_id = seeded_incident["id"]
        response = client.patch(
            f"/api/incidents/{incident_id}/status",
            json={"status": "in_progress"},
        )
        assert response.status_code == 200
        assert response.json()["status"] == "in_progress"

    def test_update_status_in_progress_to_resolved(self, client, seeded_incident):
        """Happy path: in_progress → resolved succeeds."""
        incident_id = seeded_incident["id"]
        # First move to in_progress
        client.patch(
            f"/api/incidents/{incident_id}/status",
            json={"status": "in_progress"},
        )
        # Then to resolved
        response = client.patch(
            f"/api/incidents/{incident_id}/status",
            json={"status": "resolved"},
        )
        assert response.status_code == 200
        assert response.json()["status"] == "resolved"

    def test_update_status_invalid_transition(self, client, seeded_incident):
        """Failure: open → resolved (skip in_progress) returns 400."""
        incident_id = seeded_incident["id"]
        response = client.patch(
            f"/api/incidents/{incident_id}/status",
            json={"status": "resolved"},
        )
        assert response.status_code == 400

    def test_update_status_from_resolved(self, client, seeded_incident):
        """Edge case: resolved is a final state — no transitions allowed."""
        incident_id = seeded_incident["id"]
        # Move to resolved via the valid path
        client.patch(f"/api/incidents/{incident_id}/status", json={"status": "in_progress"})
        client.patch(f"/api/incidents/{incident_id}/status", json={"status": "resolved"})

        # Try to change resolved → anything
        response = client.patch(
            f"/api/incidents/{incident_id}/status",
            json={"status": "open"},
        )
        assert response.status_code == 400

    def test_update_status_not_found(self, client):
        """Failure: non-existent incident returns 404."""
        response = client.patch(
            "/api/incidents/INC-99999/status",
            json={"status": "in_progress"},
        )
        assert response.status_code == 404


class TestIncidentSummary:
    """GET /api/incidents/summary"""

    def test_summary_with_incidents(self, client, seeded_incident):
        """Happy path: summary returns aggregated counts."""
        response = client.get("/api/incidents/summary")
        assert response.status_code == 200
        data = response.json()
        assert "by_status" in data
        assert "by_category" in data
        assert "by_origin" in data
        assert "by_branch" in data
        assert data["by_status"].get("open", 0) >= 1
        assert data["by_category"].get("billing_error", 0) >= 1

    def test_summary_empty_db(self, client):
        """Edge case: empty DB returns zeros for all keys, not errors."""
        response = client.get("/api/incidents/summary")
        assert response.status_code == 200
        data = response.json()
        # The API pre-initialises all enums with 0
        assert all(v == 0 for v in data["by_status"].values())
        assert all(v == 0 for v in data["by_category"].values())
        assert all(v == 0 for v in data["by_origin"].values())
        assert all(v == 0 for v in data["by_branch"].values())