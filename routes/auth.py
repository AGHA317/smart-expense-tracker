"""
Authentication routes.
"""
from functools import wraps
from flask import (Blueprint, render_template, request, redirect,
                   url_for, session, flash, g)

from models import User


auth_bp = Blueprint("auth", __name__)


def login_required(view):
    """Protect routes that require an authenticated session."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "info")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@auth_bp.before_app_request
def load_logged_in_user():
    """Populate g.user on every request if a session exists."""
    user_id = session.get("user_id")
    g.user = User.get_by_id(user_id) if user_id else None


# ---- Routes -----------------------------------------------------------
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "")
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        try:
            if password != confirm:
                raise ValueError("Passwords do not match.")
            user = User.register(username, email, password)
            session.clear()
            session["user_id"] = user.id
            flash(f"Welcome aboard, {user.username}!", "success")
            return redirect(url_for("main.dashboard"))
        except ValueError as e:
            flash(str(e), "error")
    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        user = User.authenticate(identifier, password)
        if user:
            session.clear()
            session["user_id"] = user.id
            flash(f"Welcome back, {user.username}!", "success")
            next_url = request.args.get("next") or url_for("main.dashboard")
            return redirect(next_url)
        flash("Invalid username/email or password.", "error")
    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
