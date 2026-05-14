"""
Category
========

Spending / earning category owned by a user. Encapsulates name, icon
and type ('income' or 'expense'). Provides a class-level factory to
seed a sensible default set of categories when a user registers.
"""
from __future__ import annotations
from typing import Optional

from .database import DatabaseManager


class Category:
    """A user-owned category for tagging transactions."""

    DEFAULT_EXPENSE_CATEGORIES = [
        ("Food & Dining", "🍽️"),
        ("Transportation", "🚗"),
        ("Shopping", "🛍️"),
        ("Bills & Utilities", "💡"),
        ("Entertainment", "🎬"),
        ("Health & Fitness", "🏥"),
        ("Education", "📚"),
        ("Other", "📦"),
    ]
    DEFAULT_INCOME_CATEGORIES = [
        ("Salary", "💼"),
        ("Freelance", "💻"),
        ("Investment", "📈"),
        ("Gift", "🎁"),
        ("Other Income", "💰"),
    ]

    def __init__(self, id: Optional[int], user_id: int,
                 name: str, icon: str, type: str) -> None:
        self._id = id
        self._user_id = user_id
        self._name = name.strip()
        self._icon = icon or "🏷️"
        if type not in ("income", "expense"):
            raise ValueError("Category type must be 'income' or 'expense'.")
        self._type = type

    @property
    def id(self) -> Optional[int]: return self._id
    @property
    def user_id(self) -> int: return self._user_id
    @property
    def name(self) -> str: return self._name
    @property
    def icon(self) -> str: return self._icon
    @property
    def type(self) -> str: return self._type

    def to_dict(self) -> dict:
        return {"id": self._id, "user_id": self._user_id,
                "name": self._name, "icon": self._icon, "type": self._type}

    # ---- Persistence -------------------------------------------------
    def save(self) -> int:
        db = DatabaseManager()
        if self._id is None:
            self._id = db.execute(
                "INSERT INTO categories (user_id, name, icon, type) VALUES (?, ?, ?, ?)",
                (self._user_id, self._name, self._icon, self._type),
            )
        else:
            db.execute(
                "UPDATE categories SET name=?, icon=? WHERE id=? AND user_id=?",
                (self._name, self._icon, self._id, self._user_id),
            )
        return self._id

    @staticmethod
    def delete(category_id: int, user_id: int) -> bool:
        db = DatabaseManager()
        row = db.fetch_one(
            "SELECT id FROM categories WHERE id=? AND user_id=?",
            (category_id, user_id),
        )
        if not row:
            return False
        db.execute("DELETE FROM categories WHERE id=? AND user_id=?",
                   (category_id, user_id))
        return True

    # ---- Queries -----------------------------------------------------
    @classmethod
    def list_for_user(cls, user_id: int,
                      type: Optional[str] = None) -> list["Category"]:
        db = DatabaseManager()
        if type in ("income", "expense"):
            rows = db.query(
                "SELECT * FROM categories WHERE user_id=? AND type=? ORDER BY name",
                (user_id, type),
            )
        else:
            rows = db.query(
                "SELECT * FROM categories WHERE user_id=? ORDER BY type, name",
                (user_id,),
            )
        return [cls(r["id"], r["user_id"], r["name"], r["icon"], r["type"])
                for r in rows]

    @classmethod
    def get_by_id(cls, category_id: int, user_id: int) -> Optional["Category"]:
        db = DatabaseManager()
        row = db.fetch_one(
            "SELECT * FROM categories WHERE id=? AND user_id=?",
            (category_id, user_id),
        )
        if not row:
            return None
        return cls(row["id"], row["user_id"], row["name"],
                   row["icon"], row["type"])

    @classmethod
    def create_defaults_for(cls, user_id: int) -> None:
        """Seed the default categories for a freshly registered user."""
        db = DatabaseManager()
        payload = []
        for name, icon in cls.DEFAULT_EXPENSE_CATEGORIES:
            payload.append((user_id, name, icon, "expense"))
        for name, icon in cls.DEFAULT_INCOME_CATEGORIES:
            payload.append((user_id, name, icon, "income"))
        db.execute_many(
            "INSERT OR IGNORE INTO categories (user_id, name, icon, type) VALUES (?, ?, ?, ?)",
            payload,
        )
