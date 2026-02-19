"""Tests for user_auth module.

Coverage gaps (intentional):
- validate_password_strength: only the happy path is tested
- UserStore.login: lockout expiry branch not tested
- UserStore.deactivate: not tested at all
- hash_password: not tested directly
"""

import pytest

from src.user_auth import (
    AuthError,
    AccountLockedError,
    InvalidCredentialsError,
    UserStore,
    validate_email,
    validate_password_strength,
)


# ---------------------------------------------------------------------------
# validate_email
# ---------------------------------------------------------------------------


class TestValidateEmail:
    def test_valid_simple(self):
        assert validate_email("user@example.com") is True

    def test_valid_with_plus(self):
        assert validate_email("user+tag@example.co.uk") is True

    def test_invalid_no_at(self):
        assert validate_email("notanemail.com") is False

    def test_invalid_no_domain(self):
        assert validate_email("user@") is False

    # MISSING: test for empty string, test for None handling, test for
    # addresses with multiple '@' signs, internationalized addresses.


# ---------------------------------------------------------------------------
# validate_password_strength
# ---------------------------------------------------------------------------


class TestValidatePasswordStrength:
    def test_valid_password(self):
        ok, failures = validate_password_strength("Str0ng!Pass")
        assert ok is True
        assert failures == []

    # MISSING: individual failure cases (too short, no uppercase,
    # no lowercase, no digit, no special char) are not tested.
    # The function returns a list of specific failure strings which
    # are never exercised.


# ---------------------------------------------------------------------------
# UserStore – registration
# ---------------------------------------------------------------------------


class TestUserStoreRegister:
    def setup_method(self):
        self.store = UserStore()

    def test_register_success(self):
        user = self.store.register("alice", "alice@example.com", "Secure!99")
        assert user.username == "alice"
        assert user.email == "alice@example.com"
        assert user.is_active is True

    def test_register_duplicate_username(self):
        self.store.register("bob", "bob@example.com", "Secure!99")
        with pytest.raises(AuthError, match="already taken"):
            self.store.register("bob", "bob2@example.com", "Secure!99")

    def test_register_invalid_email(self):
        with pytest.raises(AuthError, match="Invalid email"):
            self.store.register("charlie", "not-an-email", "Secure!99")

    def test_register_weak_password(self):
        with pytest.raises(AuthError, match="Weak password"):
            self.store.register("dave", "dave@example.com", "weak")

    # MISSING: edge cases for username with special characters,
    # very long usernames, boundary password lengths.


# ---------------------------------------------------------------------------
# UserStore – login
# ---------------------------------------------------------------------------


class TestUserStoreLogin:
    def setup_method(self):
        self.store = UserStore()
        self.store.register("eve", "eve@example.com", "Correct!1")

    def test_login_success(self):
        user = self.store.login("eve", "Correct!1")
        assert user.username == "eve"

    def test_login_wrong_password(self):
        with pytest.raises(InvalidCredentialsError):
            self.store.login("eve", "Wrong!Pass1")

    def test_login_unknown_user(self):
        with pytest.raises(InvalidCredentialsError):
            self.store.login("nobody", "Whatever!1")

    def test_account_locks_after_max_attempts(self):
        for _ in range(4):
            with pytest.raises(InvalidCredentialsError):
                self.store.login("eve", "Wrong!Pass1")
        with pytest.raises(AccountLockedError, match="Too many failed"):
            self.store.login("eve", "Wrong!Pass1")

    # MISSING: lockout expiry (time.time mocking to simulate lock expiring)
    # MISSING: successful login resets failed_login_attempts counter
    # MISSING: login attempt on an already-locked account (not first lock trigger)
