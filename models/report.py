"""
ReportManager
=============

Produces aggregated analytics: dashboard summaries, category
breakdowns, monthly trends, and a full monthly report.

Demonstrates abstraction (consumers don't write SQL — they ask the
manager) and reuse (other code can call `monthly_report()` instead of
re-implementing aggregations).
"""
from __future__ import annotations
from datetime import date, timedelta
from typing import Optional
import calendar

from .database import DatabaseManager
from .transaction import Transaction


class ReportManager:
    """High-level analytics over a user's financial data."""

    def __init__(self, user_id: int) -> None:
        self._user_id = user_id
        self._db = DatabaseManager()

    # ---- Date helpers ------------------------------------------------
    @staticmethod
    def _month_bounds(year: int, month: int) -> tuple[str, str]:
        start = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end = date(year, month, last_day)
        return start.isoformat(), end.isoformat()

    # ---- Dashboard summary -------------------------------------------
    def dashboard_summary(self) -> dict:
        """Numbers shown at the top of the dashboard."""
        today = date.today()
        m_start, m_end = self._month_bounds(today.year, today.month)
        # All-time totals
        all_time = Transaction.totals_for_user(self._user_id)
        # Current month
        this_month = Transaction.totals_for_user(self._user_id, m_start, m_end)
        # Previous month (for % change)
        prev_year = today.year if today.month > 1 else today.year - 1
        prev_month = today.month - 1 if today.month > 1 else 12
        p_start, p_end = self._month_bounds(prev_year, prev_month)
        last_month = Transaction.totals_for_user(self._user_id, p_start, p_end)

        def pct(curr: float, prev: float) -> Optional[float]:
            if prev == 0:
                return None
            return round((curr - prev) / prev * 100, 1)

        return {
            "balance": all_time["balance"],
            "total_income": all_time["income"],
            "total_expense": all_time["expense"],
            "month_income": this_month["income"],
            "month_expense": this_month["expense"],
            "month_balance": this_month["balance"],
            "income_change_pct": pct(this_month["income"], last_month["income"]),
            "expense_change_pct": pct(this_month["expense"], last_month["expense"]),
            "month_label": today.strftime("%B %Y"),
        }

    # ---- Category breakdown for pie chart ----------------------------
    def category_breakdown(self, kind: str = "expense",
                           start_date: Optional[str] = None,
                           end_date: Optional[str] = None) -> list[dict]:
        sql = """
            SELECT
              COALESCE(c.name, 'Uncategorized') AS name,
              COALESCE(c.icon, '🏷️')           AS icon,
              SUM(t.amount)                     AS total
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.user_id = ? AND t.type = ?
        """
        params: list = [self._user_id, kind]
        if start_date:
            sql += " AND t.date >= ?"; params.append(start_date)
        if end_date:
            sql += " AND t.date <= ?"; params.append(end_date)
        sql += " GROUP BY c.id ORDER BY total DESC"
        return [dict(r) for r in self._db.query(sql, params)]

    # ---- Monthly trend for bar chart (last N months) -----------------
    def monthly_trend(self, months: int = 6) -> list[dict]:
        today = date.today()
        results = []
        year, month = today.year, today.month
        # Walk backwards N months
        sequence = []
        for _ in range(months):
            sequence.append((year, month))
            month -= 1
            if month == 0:
                month = 12
                year -= 1
        sequence.reverse()  # chronological

        for y, m in sequence:
            start, end = self._month_bounds(y, m)
            t = Transaction.totals_for_user(self._user_id, start, end)
            results.append({
                "label": f"{calendar.month_abbr[m]} {y}",
                "year": y,
                "month": m,
                "income": t["income"],
                "expense": t["expense"],
                "balance": t["balance"],
            })
        return results

    # ---- Daily series for current-month line/bar chart ---------------
    def daily_series_for_month(self, year: Optional[int] = None,
                               month: Optional[int] = None) -> list[dict]:
        today = date.today()
        year = year or today.year
        month = month or today.month
        start, end = self._month_bounds(year, month)
        rows = self._db.query(
            """SELECT date, type, SUM(amount) AS total
               FROM transactions
               WHERE user_id = ? AND date >= ? AND date <= ?
               GROUP BY date, type
               ORDER BY date""",
            (self._user_id, start, end),
        )
        # Build a dense daily series
        last_day = calendar.monthrange(year, month)[1]
        by_day = {d: {"income": 0.0, "expense": 0.0}
                  for d in range(1, last_day + 1)}
        for r in rows:
            day = int(r["date"].split("-")[2])
            by_day[day][r["type"]] = float(r["total"])
        return [
            {"day": d, "income": v["income"], "expense": v["expense"]}
            for d, v in by_day.items()
        ]

    # ---- Full monthly report -----------------------------------------
    def monthly_report(self, year: Optional[int] = None,
                       month: Optional[int] = None) -> dict:
        today = date.today()
        year = year or today.year
        month = month or today.month
        start, end = self._month_bounds(year, month)

        totals = Transaction.totals_for_user(self._user_id, start, end)
        expenses_by_cat = self.category_breakdown("expense", start, end)
        income_by_cat = self.category_breakdown("income", start, end)
        transactions = Transaction.list_for_user(
            self._user_id, start_date=start, end_date=end)

        # Savings rate
        if totals["income"] > 0:
            savings_rate = round((totals["income"] - totals["expense"])
                                 / totals["income"] * 100, 1)
        else:
            savings_rate = 0.0

        # Largest expense
        largest = None
        for t in transactions:
            if t.kind() == "expense":
                if largest is None or t.amount > largest.amount:
                    largest = t

        return {
            "year": year,
            "month": month,
            "month_label": date(year, month, 1).strftime("%B %Y"),
            "start_date": start,
            "end_date": end,
            "totals": totals,
            "savings_rate": savings_rate,
            "transaction_count": len(transactions),
            "expenses_by_category": expenses_by_cat,
            "income_by_category": income_by_cat,
            "largest_expense": largest.to_dict() if largest else None,
            "daily_series": self.daily_series_for_month(year, month),
        }
