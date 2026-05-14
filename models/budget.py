"""
Budget
======

A per-category monthly spending limit. Computes its own progress by
joining against the transactions table.
"""
from __future__ import annotations
from datetime import date
from typing import Optional

from .database import DatabaseManager


class Budget:
    """A monthly spending limit on a particular category."""

    def __init__(
        self,
        id: Optional[int],
        user_id: int,
        category_id: Optional[int],
        amount: float,
        month: int,
        year: int,
        category_name: Optional[str] = None,
        category_icon: Optional[str] = None,
    ) -> None:
        self._id = id
        self._user_id = user_id
        self._category_id = category_id
        self._amount = 0.0
        self.amount = amount
        if not (1 <= int(month) <= 12):
            raise ValueError("Month must be 1-12.")
        if int(year) < 2000:
            raise ValueError("Year looks invalid.")
        self._month = int(month)
        self._year = int(year)
        self._category_name = category_name
        self._category_icon = category_icon

    # ---- Properties --------------------------------------------------
    @property
    def id(self): return self._id
    @property
    def user_id(self): return self._user_id
    @property
    def category_id(self): return self._category_id
    @property
    def month(self): return self._month
    @property
    def year(self): return self._year
    @property
    def category_name(self): return self._category_name
    @property
    def category_icon(self): return self._category_icon

    @property
    def amount(self) -> float:
        return self._amount

    @amount.setter
    def amount(self, value: float) -> None:
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Budget amount must be numeric.")
        if value < 0:
            raise ValueError("Budget amount cannot be negative.")
        self._amount = round(value, 2)

    # ---- Progress computation ----------------------------------------
    def spent(self) -> float:
        """How much has been spent against this budget so far."""
        db = DatabaseManager()
        # Build YYYY-MM date range
        start = f"{self._year:04d}-{self._month:02d}-01"
        # next month start (handle December)
        if self._month == 12:
            end = f"{self._year + 1:04d}-01-01"
        else:
            end = f"{self._year:04d}-{self._month + 1:02d}-01"

        sql = """
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM transactions
            WHERE user_id = ? AND type = 'expense'
              AND date >= ? AND date < ?
        """
        params: list = [self._user_id, start, end]
        if self._category_id is not None:
            sql += " AND category_id = ?"
            params.append(self._category_id)
        row = db.fetch_one(sql, params)
        return round(float(row["total"]) if row else 0.0, 2)

    def progress(self) -> dict:
        spent = self.spent()
        pct = (spent / self._amount * 100) if self._amount > 0 else 0
        return {
            "spent": spent,
            "remaining": round(self._amount - spent, 2),
            "percent": round(min(pct, 999), 1),
            "over_budget": spent > self._amount,
        }

    def to_dict(self) -> dict:
        p = self.progress()
        return {
            "id": self._id,
            "user_id": self._user_id,
            "category_id": self._category_id,
            "category_name": self._category_name,
            "category_icon": self._category_icon,
            "amount": self._amount,
            "month": self._month,
            "year": self._year,
            **p,
        }

    # ---- Persistence -------------------------------------------------
    def save(self) -> int:
        db = DatabaseManager()
        if self._id is None:
            # Upsert: if a budget already exists for the same user/cat/month/year, update it
            existing = db.fetch_one(
                """SELECT id FROM budgets WHERE user_id=? AND
                   IFNULL(category_id,-1)=IFNULL(?, -1) AND month=? AND year=?""",
                (self._user_id, self._category_id, self._month, self._year),
            )
            if existing:
                self._id = existing["id"]
                db.execute("UPDATE budgets SET amount=? WHERE id=?",
                           (self._amount, self._id))
            else:
                self._id = db.execute(
                    """INSERT INTO budgets
                       (user_id, category_id, amount, month, year)
                       VALUES (?, ?, ?, ?, ?)""",
                    (self._user_id, self._category_id, self._amount,
                     self._month, self._year),
                )
        else:
            db.execute(
                """UPDATE budgets
                   SET category_id=?, amount=?, month=?, year=?
                   WHERE id=? AND user_id=?""",
                (self._category_id, self._amount, self._month, self._year,
                 self._id, self._user_id),
            )
        return self._id

    @staticmethod
    def delete(budget_id: int, user_id: int) -> bool:
        db = DatabaseManager()
        row = db.fetch_one(
            "SELECT id FROM budgets WHERE id=? AND user_id=?",
            (budget_id, user_id),
        )
        if not row:
            return False
        db.execute("DELETE FROM budgets WHERE id=? AND user_id=?",
                   (budget_id, user_id))
        return True

    # ---- Queries -----------------------------------------------------
    @classmethod
    def list_for_user(cls, user_id: int,
                      month: Optional[int] = None,
                      year: Optional[int] = None) -> list["Budget"]:
        today = date.today()
        month = month or today.month
        year = year or today.year
        db = DatabaseManager()
        rows = db.query(
            """SELECT b.*, c.name AS category_name, c.icon AS category_icon
               FROM budgets b
               LEFT JOIN categories c ON b.category_id = c.id
               WHERE b.user_id=? AND b.month=? AND b.year=?
               ORDER BY c.name""",
            (user_id, month, year),
        )
        return [cls(r["id"], r["user_id"], r["category_id"], r["amount"],
                    r["month"], r["year"],
                    r["category_name"], r["category_icon"]) for r in rows]

    @classmethod
    def get_by_id(cls, budget_id: int, user_id: int) -> Optional["Budget"]:
        db = DatabaseManager()
        row = db.fetch_one(
            """SELECT b.*, c.name AS category_name, c.icon AS category_icon
               FROM budgets b
               LEFT JOIN categories c ON b.category_id = c.id
               WHERE b.id=? AND b.user_id=?""",
            (budget_id, user_id),
        )
        if not row:
            return None
        return cls(row["id"], row["user_id"], row["category_id"], row["amount"],
                   row["month"], row["year"],
                   row["category_name"], row["category_icon"])
