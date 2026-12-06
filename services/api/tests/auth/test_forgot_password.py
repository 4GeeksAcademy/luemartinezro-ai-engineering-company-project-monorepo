"""
Tests for POST /auth/forgot-password.

Happy path:     Known email → reset token created, returns 200
Edge case:      Unknown email → returns 200 (prevents enumeration)
Failure mode:   Invalid email format → 422
"""

import pytest


class TestForgotPassword:
    """POST /auth/forgot-password"""

    def test_forgot_password_known_email(self, client, seeded_user):
        """Happy path: a known email address triggers token creation (200)."""
        response = client.post(
            "/auth/forgot-password",
            json={"email": "james@healthcore.com"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

    def test_forgot_password_unknown_email(self, client):
        """Edge case: an unknown email still returns 200 (prevents enumeration)."""
        response = client.post(
            "/auth/forgot-password",
            json={"email": "not-a-user@healthcore.com"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

    def test_forgot_password_invalid_email(self, client):
        """Failure: malformed email address returns 422."""
        response = client.post(
            "/auth/forgot-password",
            json={"email": "not-an-email"},
        )
        assert response.status_code == 422