"""
Transaction routes: list, create, edit, delete.
"""
from datetime import date
from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, g, abort)

from models import Transaction, Income, Expense, Category
from .auth import login_required


transactions_bp = Blueprint("transactions", __name__, url_prefix="/transactions")


@transactions_bp.route("/")
@login_required
def index():
    kind = request.args.get("type") or None
    category_id = request.args.get("category_id", type=int)
    start_date = request.args.get("start_date") or None
    end_date = request.args.get("end_date") or None

    txns = Transaction.list_for_user(
        g.user.id, kind=kind, category_id=category_id,
        start_date=start_date, end_date=end_date,
    )
    categories = Category.list_for_user(g.user.id)
    return render_template(
        "transactions.html",
        transactions=[t.to_dict() for t in txns],
        categories=[c.to_dict() for c in categories],
        filter_type=kind or "",
        filter_category_id=category_id or "",
        filter_start_date=start_date or "",
        filter_end_date=end_date or "",
    )


@transactions_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    categories = Category.list_for_user(g.user.id)
    if request.method == "POST":
        kind = request.form.get("type", "expense")
        amount = request.form.get("amount", "")
        description = request.form.get("description", "")
        date_str = request.form.get("date") or date.today().isoformat()
        category_id = request.form.get("category_id", type=int) or None

        # Validate category ownership / type
        if category_id is not None:
            cat = Category.get_by_id(category_id, g.user.id)
            if not cat or cat.type != kind:
                category_id = None  # silently drop a mismatched category

        try:
            cls = Income if kind == "income" else Expense
            txn = cls(
                id=None, user_id=g.user.id,
                amount=amount, description=description,
                date=date_str, category_id=category_id,
            )
            txn.save()
            flash("Transaction saved.", "success")
            return redirect(url_for("transactions.index"))
        except ValueError as e:
            flash(str(e), "error")
    return render_template(
        "transaction_form.html",
        transaction=None,
        categories=[c.to_dict() for c in categories],
        today=date.today().isoformat(),
    )


@transactions_bp.route("/<int:txn_id>/edit", methods=["GET", "POST"])
@login_required
def edit(txn_id):
    txn = Transaction.get_by_id(txn_id, g.user.id)
    if not txn:
        abort(404)
    categories = Category.list_for_user(g.user.id)

    if request.method == "POST":
        amount = request.form.get("amount", "")
        description = request.form.get("description", "")
        date_str = request.form.get("date") or date.today().isoformat()
        category_id = request.form.get("category_id", type=int) or None
        if category_id is not None:
            cat = Category.get_by_id(category_id, g.user.id)
            if not cat or cat.type != txn.kind():
                category_id = None

        try:
            txn.amount = amount
            txn._description = description.strip()
            txn._date = date_str
            txn._category_id = category_id
            txn.save()
            flash("Transaction updated.", "success")
            return redirect(url_for("transactions.index"))
        except ValueError as e:
            flash(str(e), "error")

    return render_template(
        "transaction_form.html",
        transaction=txn.to_dict(),
        categories=[c.to_dict() for c in categories],
        today=date.today().isoformat(),
    )


@transactions_bp.route("/<int:txn_id>/delete", methods=["POST"])
@login_required
def delete(txn_id):
    ok = Transaction.delete(txn_id, g.user.id)
    if ok:
        flash("Transaction deleted.", "success")
    else:
        flash("Transaction not found.", "error")
    return redirect(url_for("transactions.index"))
