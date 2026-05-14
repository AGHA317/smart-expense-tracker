"""
Category management.
"""
from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, g)

from models import Category
from .auth import login_required


categories_bp = Blueprint("categories", __name__, url_prefix="/categories")


@categories_bp.route("/")
@login_required
def index():
    cats = Category.list_for_user(g.user.id)
    return render_template("categories.html",
                           categories=[c.to_dict() for c in cats])


@categories_bp.route("/new", methods=["POST"])
@login_required
def create():
    try:
        name = request.form.get("name", "").strip()
        icon = request.form.get("icon", "🏷️").strip() or "🏷️"
        type_ = request.form.get("type", "expense")
        if not name:
            raise ValueError("Category name is required.")
        cat = Category(None, g.user.id, name, icon, type_)
        cat.save()
        flash("Category created.", "success")
    except ValueError as e:
        flash(str(e), "error")
    except Exception:
        flash("A category with that name already exists.", "error")
    return redirect(url_for("categories.index"))


@categories_bp.route("/<int:cat_id>/delete", methods=["POST"])
@login_required
def delete(cat_id):
    if Category.delete(cat_id, g.user.id):
        flash("Category deleted.", "success")
    else:
        flash("Category not found.", "error")
    return redirect(url_for("categories.index"))
