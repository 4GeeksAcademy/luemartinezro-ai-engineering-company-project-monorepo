"""
Tests for POST /auth/change-password.

Happy path:     Correct current + new password → password updated
Failure mode:   Wrong current password → 400
Edge case:      New password too short → 422
"""

import pytest


class TestChangePassword:
    """POST /auth/change-password"""

    def test_change_password_success(self, client, auth_headers, seeded_user):
        """Happy path: correct current password updates to new password."""
        response = client.post(
            "/auth/change-password",
            headers=auth_headers,
            json={"current_password": "securePass123", "new_password": "newSecure789"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

        # Verify new password works for login
        login_response = client.post(
            "/auth/login",
            json={"email": "james@healthcore.com", "password": "newSecure789"},
        )
        assert login_response.status_code == 200
        assert "access_token" in login_response.json()

        # Verify old password no longer works
        old_login = client.post(
            "/auth/login",
            json={"email": "james@healthcore.com", "password": "securePass123"},
        )
        assert old_login.status_code == 401

    def test_change_password_wrong_current(self, client, auth_headers):
        """Failure: wrong current password is rejected."""
        response = client.post(
            "/auth/change-password",
            headers=auth_headers,
            json={"current_password": "wrongPassword", "new_password": "newSecure789"},
        )
        assert response.status_code == 400

    def test_change_password_short_new(self, client, auth_headers):
        """Edge case: new password under 6 chars is rejected."""
        response = client.post(
            "/auth/change-password",
            headers=auth_headers,
            json={"current_password": "securePass123", "new_password": "ab"},
        )
        assert response.status_code == 422

    def test_change_password_unauthenticated(self, client):
        """Failure: no auth token returns 401."""
        response = client.post(
            "/auth/change-password",
            json={"current_password": "anyPass", "new_password": "newPass123"},
        )
        assert response.status_code == 401