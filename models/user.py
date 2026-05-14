"""
User
====

Represents an application user. Demonstrates encapsulation (private
password hash) and clean class methods for authentication.
"""
from __future__ import annotations
from typing import Optional
from werkzeug.security import generate_password_hash, check_password_hash

from .database import DatabaseManager


class User:
    """Application user."""

    def __init__(
        self,
        id: Optional[int],
        username: str,
        email: str,
        password_hash: str,
        created_at: Optional[str] = None,
    ) -> None:
        self._id = id
        self._username = username
        self._email = email
        self._password_hash = password_hash  # encapsulated
        self._created_at = created_at

    # ---- Read-only properties (encapsulation) ------------------------
    @property
    def id(self) -> Optional[int]: return self._id
    @property
    def username(self) -> str: return self._username
    @property
    def email(self) -> str: return self._email
    @property
    def created_at(self) -> Optional[str]: return self._created_at

    # ---- Authentication ----------------------------------------------
    def verify_password(self, raw_password: str) -> bool:
        """Check a candidate password against the stored hash."""
        return check_password_hash(self._password_hash, raw_password)

    # ---- Persistence factory methods ---------------------------------
    @classmethod
    def register(cls, username: str, email: str, raw_password: str) -> "User":
        """Create a new user and persist to the database.

        Raises ValueError on invalid input or duplicate username/email.
        """
        username = (username or "").strip()
        email = (email or "").strip().lower()
        if not username or len(username) < 3:
            raise ValueError("Username must be at least 3 characters.")
        if "@" not in email or "." not in email:
            raise ValueError("Please provide a valid email address.")
        if not raw_password or len(raw_password) < 6:
            raise ValueError("Password must be at least 6 characters.")

        db = DatabaseManager()
        existing = db.fetch_one(
            "SELECT id FROM users WHERE username = ? OR email = ?",
            (username, email),
        )
        if existing:
            raise ValueError("Username or email already in use.")

        pwd_hash = generate_password_hash(raw_password)
        new_id = db.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, pwd_hash),
        )
        user = cls(new_id, username, email, pwd_hash)
        # Seed default categories for the new user.
        from .category import Category
        Category.create_defaults_for(new_id)
        return user

    @classmethod
    def authenticate(cls, identifier: str, raw_password: str) -> Optional["User"]:
        """Return a User if credentials are valid, else None."""
        db = DatabaseManager()
        row = db.fetch_one(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (identifier, identifier.lower()),
        )
        if not row:
            return None
        user = cls(row["id"], row["username"], row["email"],
                   row["password_hash"], row["created_at"])
        return user if user.verify_password(raw_password) else None

    @classmethod
    def get_by_id(cls, user_id: int) -> Optional["User"]:
        db = DatabaseManager()
        row = db.fetch_one("SELECT * FROM users WHERE id = ?", (user_id,))
        if not row:
            return None
        return cls(row["id"], row["username"], row["email"],
                   row["password_hash"], row["created_at"])

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "username": self._username,
            "email": self._email,
            "created_at": self._created_at,
        }
