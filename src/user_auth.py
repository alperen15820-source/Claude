"""User authentication module."""

import hashlib
import re
import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class User:
    username: str
    email: str
    password_hash: str
    is_active: bool = True
    failed_login_attempts: int = 0
    locked_until: Optional[float] = None
    created_at: float = field(default_factory=time.time)


class AuthError(Exception):
    pass


class AccountLockedError(AuthError):
    pass


class InvalidCredentialsError(AuthError):
    pass


MAX_FAILED_ATTEMPTS = 5
LOCKOUT_DURATION = 300  # seconds


def hash_password(password: str) -> str:
    """Hash a password using SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()


def validate_email(email: str) -> bool:
    """Return True if the email address looks valid."""
    pattern = r"^[\w.+\-]+@([\w-]+\.)+[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    """
    Check password strength.

    Returns (is_valid, list_of_failures).
    """
    failures = []
    if len(password) < 8:
        failures.append("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password):
        failures.append("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        failures.append("Password must contain at least one lowercase letter.")
    if not re.search(r"\d", password):
        failures.append("Password must contain at least one digit.")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        failures.append("Password must contain at least one special character.")
    return len(failures) == 0, failures


class UserStore:
    """In-memory user store."""

    def __init__(self) -> None:
        self._users: dict[str, User] = {}

    def register(self, username: str, email: str, password: str) -> User:
        """Register a new user."""
        if username in self._users:
            raise AuthError(f"Username '{username}' is already taken.")
        if not validate_email(email):
            raise AuthError(f"Invalid email address: {email}")
        valid, failures = validate_password_strength(password)
        if not valid:
            raise AuthError("Weak password: " + " ".join(failures))
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        self._users[username] = user
        return user

    def login(self, username: str, password: str) -> User:
        """Authenticate a user and return the User object."""
        user = self._users.get(username)
        if user is None:
            raise InvalidCredentialsError("Invalid username or password.")

        if user.locked_until is not None:
            if time.time() < user.locked_until:
                remaining = int(user.locked_until - time.time())
                raise AccountLockedError(
                    f"Account locked. Try again in {remaining} seconds."
                )
            # Lock has expired — reset state
            user.failed_login_attempts = 0
            user.locked_until = None

        if user.password_hash != hash_password(password):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                user.locked_until = time.time() + LOCKOUT_DURATION
                raise AccountLockedError(
                    "Too many failed attempts. Account locked for 5 minutes."
                )
            raise InvalidCredentialsError("Invalid username or password.")

        # Successful login
        user.failed_login_attempts = 0
        return user

    def deactivate(self, username: str) -> None:
        """Deactivate a user account."""
        user = self._users.get(username)
        if user is None:
            raise AuthError(f"User '{username}' not found.")
        user.is_active = False

    def get_user(self, username: str) -> Optional[User]:
        return self._users.get(username)
