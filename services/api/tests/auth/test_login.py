"""
Tests for POST /auth/login.

Happy path:    Valid credentials → JWT token
Edge case:     Inactive user → rejected
Failure mode:  Invalid password → 401
Failure mode:  Nonexistent email → 401
Edge case:     Empty password → 422 (Pydantic validation)
"""

import pytest


class TestLogin:
    """POST /auth/login"""

    def test_login_success(self, client, seeded_user):
        """Happy path: valid email + password returns a bearer token."""
        user, password = seeded_user
        response = client.post(
            "/auth/login",
            json={"email": "james@healthcore.com", "password": password},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_inactive_user(self, client, user_service, seeded_user):
        """Edge case: an inactive user cannot log in."""
        # Deactivate the user
        from app.modules.users.schemas import UserUpdate

        user, password = seeded_user
        user_service.update_user(user["id"], UserUpdate(is_active=False))

        response = client.post(
            "/auth/login",
            json={"email": "james@healthcore.com", "password": password},
        )
        assert response.status_code == 401

    def test_login_invalid_password(self, client, seeded_user):
        """Failure: wrong password returns 401."""
        response = client.post(
            "/auth/login",
            json={"email": "james@healthcore.com", "password": "wrongPassword"},
        )
        assert response.status_code == 401

    def test_login_nonexistent_email(self, client):
        """Failure: email not registered returns 401."""
        response = client.post(
            "/auth/login",
            json={"email": "unknown@healthcore.com", "password": "anyPassword123"},
        )
        assert response.status_code == 401

    def test_login_empty_password(self, client, seeded_user):
        """Edge case: empty password returns 401 (authentication failure)."""
        response = client.post(
            "/auth/login",
            json={"email": "james@healthcore.com", "password": ""},
        )
        assert response.status_code == 401