"""
Transaction hierarchy
=====================

Demonstrates the four OOP pillars:

- **Abstraction**: `Transaction` is an abstract base class (ABC) defining
  the shared interface — concrete behaviour lives in subclasses.
- **Inheritance**: `Income` and `Expense` inherit from `Transaction`.
- **Polymorphism**: each subclass implements `signed_amount()` and
  `kind()` differently; callers can treat them uniformly.
- **Encapsulation**: amount/description fields are validated via
  property setters; raw attributes are kept private (`_amount`, ...).
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from datetime import date as _date
from typing import Optional

from .database import DatabaseManager


class Transaction(ABC):
    """Abstract base for any money movement."""

    def __init__(
        self,
        id: Optional[int],
        user_id: int,
        amount: float,
        description: str,
        date: str,
        category_id: Optional[int] = None,
        category_name: Optional[str] = None,
        category_icon: Optional[str] = None,
    ) -> None:
        self._id = id
        self._user_id = user_id
        self._amount = 0.0
        self.amount = amount                    # uses setter (validation)
        self._description = (description or "").strip()
        self._date = date
        self._category_id = category_id
        self._category_name = category_name
        self._category_icon = category_icon

    # ---- Encapsulated properties -------------------------------------
    @property
    def id(self) -> Optional[int]: return self._id
    @property
    def user_id(self) -> int: return self._user_id
    @property
    def description(self) -> str: return self._description
    @property
    def date(self) -> str: return self._date
    @property
    def category_id(self) -> Optional[int]: return self._category_id
    @property
    def category_name(self) -> Optional[str]: return self._category_name
    @property
    def category_icon(self) -> Optional[str]: return self._category_icon

    @property
    def amount(self) -> float:
        return self._amount

    @amount.setter
    def amount(self, value: float) -> None:
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Amount must be a number.")
        if value < 0:
            raise ValueError("Amount cannot be negative.")
        self._amount = round(value, 2)

    # ---- Abstract methods (must be implemented by subclasses) --------
    @abstractmethod
    def signed_amount(self) -> float:
        """Positive for income, negative for expense."""

    @abstractmethod
    def kind(self) -> str:
        """Return 'income' or 'expense'."""

    # ---- Shared behaviour --------------------------------------------
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "user_id": self._user_id,
            "type": self.kind(),
            "amount": self._amount,
            "signed_amount": self.signed_amount(),
            "description": self._description,
            "date": self._date,
            "category_id": self._category_id,
            "category_name": self._category_name,
            "category_icon": self._category_icon,
        }

    def save(self) -> int:
        """Insert or update this transaction in the database."""
        db = DatabaseManager()
        if self._id is None:
            self._id = db.execute(
                """INSERT INTO transactions
                   (user_id, category_id, type, amount, description, date)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (self._user_id, self._category_id, self.kind(),
                 self._amount, self._description, self._date),
            )
        else:
            db.execute(
                """UPDATE transactions
                   SET category_id=?, amount=?, description=?, date=?
                   WHERE id=? AND user_id=?""",
                (self._category_id, self._amount, self._description,
                 self._date, self._id, self._user_id),
            )
        return self._id

    @staticmethod
    def delete(transaction_id: int, user_id: int) -> bool:
        db = DatabaseManager()
        before = db.fetch_one(
            "SELECT id FROM transactions WHERE id=? AND user_id=?",
            (transaction_id, user_id),
        )
        if not before:
            return False
        db.execute(
            "DELETE FROM transactions WHERE id=? AND user_id=?",
            (transaction_id, user_id),
        )
        return True

    # ---- Polymorphic factory -----------------------------------------
    @staticmethod
    def from_row(row) -> "Transaction":
        """Create the correct subclass from a DB row.

        This is a small example of polymorphic construction: callers
        receive either an Income or Expense without knowing the type
        in advance.
        """
        kwargs = dict(
            id=row["id"],
            user_id=row["user_id"],
            amount=row["amount"],
            description=row["description"],
            date=row["date"],
            category_id=row["category_id"],
            category_name=row["category_name"] if "category_name" in row.keys() else None,
            category_icon=row["category_icon"] if "category_icon" in row.keys() else None,
        )
        return Income(**kwargs) if row["type"] == "income" else Expense(**kwargs)

    # ---- Query helpers -----------------------------------------------
    @staticmethod
    def list_for_user(
        user_id: int,
        kind: Optional[str] = None,
        category_id: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list["Transaction"]:
        """Fetch transactions with optional filters."""
        db = DatabaseManager()
        sql = """
            SELECT t.*, c.name AS category_name, c.icon AS category_icon
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.user_id = ?
        """
        params: list = [user_id]
        if kind in ("income", "expense"):
            sql += " AND t.type = ?"
            params.append(kind)
        if category_id is not None:
            sql += " AND t.category_id = ?"
            params.append(category_id)
        if start_date:
            sql += " AND t.date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND t.date <= ?"
            params.append(end_date)
        sql += " ORDER BY t.date DESC, t.id DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        return [Transaction.from_row(r) for r in db.query(sql, params)]

    @staticmethod
    def get_by_id(transaction_id: int, user_id: int) -> Optional["Transaction"]:
        db = DatabaseManager()
        row = db.fetch_one(
            """SELECT t.*, c.name AS category_name, c.icon AS category_icon
               FROM transactions t
               LEFT JOIN categories c ON t.category_id = c.id
               WHERE t.id = ? AND t.user_id = ?""",
            (transaction_id, user_id),
        )
        return Transaction.from_row(row) if row else None

    @staticmethod
    def totals_for_user(user_id: int,
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None) -> dict:
        """Return total income, total expense, and balance."""
        db = DatabaseManager()
        sql = """
            SELECT type, COALESCE(SUM(amount), 0) AS total
            FROM transactions
            WHERE user_id = ?
        """
        params: list = [user_id]
        if start_date:
            sql += " AND date >= ?"; params.append(start_date)
        if end_date:
            sql += " AND date <= ?"; params.append(end_date)
        sql += " GROUP BY type"
        income = expense = 0.0
        for r in db.query(sql, params):
            if r["type"] == "income": income = float(r["total"])
            else:                     expense = float(r["total"])
        return {
            "income": round(income, 2),
            "expense": round(expense, 2),
            "balance": round(income - expense, 2),
        }


class Income(Transaction):
    """Concrete transaction: money coming in."""
    def signed_amount(self) -> float: return +self._amount
    def kind(self) -> str: return "income"


class Expense(Transaction):
    """Concrete transaction: money going out."""
    def signed_amount(self) -> float: return -self._amount
    def kind(self) -> str: return "expense"
