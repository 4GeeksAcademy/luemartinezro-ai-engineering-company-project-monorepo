"""
Tests for GET /auth/me.

Happy path:     Authenticated user → returns email, role, profile
Edge case:      User without a profile → auto-creates empty profile
Failure mode:   No Bearer token → 401
Failure mode:   Malformed/invalid token → 401
"""

import pytest
from app.core.security import create_access_token


class TestAuthMe:
    """GET /auth/me"""

    def test_auth_me_authenticated(self, client, auth_headers):
        """Happy path: authenticated user gets their email, role, and profile."""
        response = client.get("/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "james@healthcore.com"
        assert data["role"] == "admin"
        assert data["is_active"] is True
        # Profile should exist (seeded with name)
        assert data["profile"] is not None
        assert data["profile"]["name"] == "James Osei"

    def test_auth_me_no_token(self, client):
        """Failure: missing Bearer token returns 401."""
        response = client.get("/auth/me")
        assert response.status_code == 401

    def test_auth_me_invalid_token(self, client):
        """Failure: malformed token returns 401."""
        headers = {"Authorization": "Bearer this-is-not-a-valid-jwt"}
        response = client.get("/auth/me", headers=headers)
        assert response.status_code == 401

    def test_auth_me_expired_token(self, client):
        """Failure: expired token returns 401."""
        from datetime import timedelta

        token = create_access_token(subject="999", expires_delta=timedelta(seconds=-1))
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/auth/me", headers=headers)
        assert response.status_code == 401