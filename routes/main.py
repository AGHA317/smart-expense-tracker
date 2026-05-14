"""
Main routes: landing, dashboard.
"""
from flask import Blueprint, render_template, redirect, url_for, g, jsonify

from models import ReportManager, Transaction, Budget
from .auth import login_required


main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    if g.user:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    rm = ReportManager(g.user.id)
    summary = rm.dashboard_summary()
    recent = [t.to_dict() for t in
              Transaction.list_for_user(g.user.id, limit=5)]
    budgets = [b.to_dict() for b in Budget.list_for_user(g.user.id)]
    return render_template(
        "dashboard.html",
        summary=summary,
        recent=recent,
        budgets=budgets,
    )


# ---- JSON endpoints used by charts ------------------------------------
@main_bp.route("/api/dashboard/charts")
@login_required
def dashboard_charts():
    rm = ReportManager(g.user.id)
    return jsonify({
        "expense_breakdown": rm.category_breakdown("expense"),
        "income_breakdown":  rm.category_breakdown("income"),
        "monthly_trend":     rm.monthly_trend(6),
        "daily_series":      rm.daily_series_for_month(),
    })
