"""
Budget routes.
"""
from datetime import date
from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, g, abort)

from models import Budget, Category
from .auth import login_required


budgets_bp = Blueprint("budgets", __name__, url_prefix="/budgets")


@budgets_bp.route("/")
@login_required
def index():
    today = date.today()
    year = request.args.get("year", type=int) or today.year
    month = request.args.get("month", type=int) or today.month

    budgets = Budget.list_for_user(g.user.id, month=month, year=year)
    expense_cats = Category.list_for_user(g.user.id, type="expense")
    return render_template(
        "budgets.html",
        budgets=[b.to_dict() for b in budgets],
        categories=[c.to_dict() for c in expense_cats],
        year=year,
        month=month,
    )


@budgets_bp.route("/new", methods=["POST"])
@login_required
def create():
    today = date.today()
    try:
        amount = request.form.get("amount", "")
        category_id = request.form.get("category_id", type=int) or None
        month = request.form.get("month", type=int) or today.month
        year = request.form.get("year", type=int) or today.year

        if category_id is not None:
            cat = Category.get_by_id(category_id, g.user.id)
            if not cat or cat.type != "expense":
                raise ValueError("Invalid category.")

        budget = Budget(None, g.user.id, category_id, amount, month, year)
        budget.save()
        flash("Budget saved.", "success")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("budgets.index", year=year, month=month))


@budgets_bp.route("/<int:budget_id>/edit", methods=["POST"])
@login_required
def edit(budget_id):
    budget = Budget.get_by_id(budget_id, g.user.id)
    if not budget:
        abort(404)
    try:
        budget.amount = request.form.get("amount", "")
        budget.save()
        flash("Budget updated.", "success")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("budgets.index",
                            year=budget.year, month=budget.month))


@budgets_bp.route("/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete(budget_id):
    if Budget.delete(budget_id, g.user.id):
        flash("Budget deleted.", "success")
    else:
        flash("Budget not found.", "error")
    return redirect(url_for("budgets.index"))
