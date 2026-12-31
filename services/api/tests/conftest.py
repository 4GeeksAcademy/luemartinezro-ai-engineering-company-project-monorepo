"""
pytest conftest for HealthCore API tests.

Provides:
- A temporary TinyDB instance (isolated per session)
- A TestClient for the FastAPI app
- Pre-seeded users for auth tests
- Pre-seeded data for backoffice tests
"""

import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from tinydb import TinyDB
from tinydb.storages import MemoryStorage

from app.main import app
from app.core.settings import settings
from app.core.security import hash_password


# ── Force TinyDB to use an in-memory storage ───────────────────────────────


@pytest.fixture(autouse=True)
def _reset_tinydb():
    """
    Before each test, replace TinyDB with an in-memory instance.

    This prevents test data from leaking between tests and avoids
    writing to the real tinydb.json file.
    Also clears the in-memory caches so test isolation is complete.
    """
    import app.db.tinydb as tinydb_module
    from app.routers.incident_manager import INCIDENT_SUMMARY_CACHE
    from app.routers.suppliers import SUPPLIER_LIST_CACHE

    # Reset databases
    tinydb_module._db = TinyDB(storage=MemoryStorage)

    # Reset caches — otherwise stale data survives across tests
    INCIDENT_SUMMARY_CACHE.clear()
    SUPPLIER_LIST_CACHE.clear()

    yield


# ── FastAPI TestClient ─────────────────────────────────────────────────────


@pytest.fixture
def client():
    """Return a TestClient for the FastAPI app."""
    with TestClient(app) as c:
        yield c


# ── Auth helpers ───────────────────────────────────────────────────────────


@pytest.fixture
def user_service():
    """Return an instance of UserService with the in-memory DB."""
    from app.modules.users.service import UserService
    return UserService()


@pytest.fixture
def auth_service():
    """Return an instance of AuthService with the in-memory DB."""
    from app.modules.auth.service import AuthService
    return AuthService()


@pytest.fixture
def seeded_user(user_service):
    """
    Create a standard test user.

    Returns (user_dict, plain_password).
    """
    from app.modules.users.schemas import UserCreate

    payload = UserCreate(
        email="james@healthcore.com",
        password="securePass123",
        role="admin",
        name="James Osei",
        phone="+1-512-555-0100",
        address="100 Main St, Austin, TX",
    )
    user = user_service.create_user(payload)
    return user, "securePass123"


@pytest.fixture
def auth_headers(client, seeded_user):
    """
    Return Authorization headers for the seeded admin user.

    Makes a real login call to get a valid JWT.
    """
    user, password = seeded_user
    response = client.post(
        "/auth/login",
        json={"email": "james@healthcore.com", "password": password},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def seeded_second_user(user_service):
    """
    Create a second test user (non-admin, for permission tests).
    """
    from app.modules.users.schemas import UserCreate

    payload = UserCreate(
        email="marcus.reid@healthcore.com",
        password="doctorPass456",
        role="user",
        name="Marcus Reid",
    )
    user = user_service.create_user(payload)
    return user, "doctorPass456"


@pytest.fixture
def second_user_headers(client, seeded_second_user):
    """Return auth headers for the second (non-admin) user."""
    user, password = seeded_second_user
    response = client.post(
        "/auth/login",
        json={"email": "marcus.reid@healthcore.com", "password": password},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ── Supplier helpers ───────────────────────────────────────────────────────


@pytest.fixture
def supplier_payload():
    """Return a valid supplier creation payload."""
    return {
        "name": "MedSupply Texas LLC",
        "country": "US",
        "categories": ["MEDICAL_SUPPLIES"],
        "rate": 1500.00,
        "status": "active",
    }


@pytest.fixture
def seeded_supplier(client):
    """Create a supplier via API and return the response data."""
    payload = {
        "name": "PharmaCare Solutions",
        "country": "US",
        "categories": ["PHARMACEUTICALS"],
        "rate": 2500.00,
        "status": "active",
    }
    response = client.post("/suppliers", json=payload)
    return response.json()


# ── Incident helpers ───────────────────────────────────────────────────────


@pytest.fixture
def incident_payload():
    """Return a valid incident creation payload."""
    return {
        "title": "EHR system timeout",
        "description": "EHR system timed out during patient intake at Austin North.",
        "category": "it_system",
        "origin": "branch",
        "branch": "austin_north",
    }


@pytest.fixture
def seeded_incident(client):
    """Create an incident via API and return the response data."""
    payload = {
        "title": "Billing system error",
        "description": "Billing system returned 500 errors for claims submission.",
        "category": "billing_error",
        "origin": "internal",
        "branch": "central",
    }
    response = client.post("/api/incidents", json=payload)
    return response.json()