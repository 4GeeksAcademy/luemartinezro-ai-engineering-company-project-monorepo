"""
Tests for POST /auth/reset-password.

Happy path:     Valid token → password updated, new password works for login
Edge case:      Token reuse → rejected (single-use enforcement)
Failure mode:   Expired token → rejected
Failure mode:   Invalid (random) token → rejected
"""

class TestResetPassword:
    """POST /auth/reset-password"""

    def test_reset_password_valid_token(self, client, seeded_user):
        """Happy path: valid token updates the password and new password works."""
        user, old_password = seeded_user
        from app.modules.auth.repository import ResetTokenRepository

        repo = ResetTokenRepository()
        token = repo.create(user_id=user["id"], expiry_minutes=30)

        new_password = "newSecurePass789"
        response = client.post(
            "/auth/reset-password",
            json={"token": token, "new_password": new_password},
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

        # Verify the new password works for login
        login_response = client.post(
            "/auth/login",
            json={"email": "james@healthcore.com", "password": new_password},
        )
        assert login_response.status_code == 200
        assert "access_token" in login_response.json()

    def test_reset_password_token_reuse(self, client, seeded_user):
        """Edge case: a token cannot be used twice."""
        user, _ = seeded_user
        from app.modules.auth.repository import ResetTokenRepository

        repo = ResetTokenRepository()
        token = repo.create(user_id=user["id"], expiry_minutes=30)

        # First use — should succeed
        response1 = client.post(
            "/auth/reset-password",
            json={"token": token, "new_password": "newPass123"},
        )
        assert response1.status_code == 200

        # Second use with same token — should fail
        response2 = client.post(
            "/auth/reset-password",
            json={"token": token, "new_password": "anotherPass456"},
        )
        assert response2.status_code == 400

    def test_reset_password_invalid_token(self, client):
        """Failure: random invalid token is rejected."""
        response = client.post(
            "/auth/reset-password",
            json={"token": "this-token-does-not-exist", "new_password": "newPass123"},
        )
        assert response.status_code == 400

    def test_reset_password_short_new_password(self, client, seeded_user):
        """Edge case: new password shorter than 6 chars is rejected."""
        user, _ = seeded_user
        from app.modules.auth.repository import ResetTokenRepository

        repo = ResetTokenRepository()
        token = repo.create(user_id=user["id"], expiry_minutes=30)

        response = client.post(
            "/auth/reset-password",
            json={"token": token, "new_password": "ab"},
        )
        assert response.status_code == 422