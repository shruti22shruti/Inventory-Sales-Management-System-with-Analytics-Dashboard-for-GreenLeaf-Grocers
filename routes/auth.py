from functools import wraps
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from models.user import UserModel

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    """Require an authenticated session."""
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view(**kwargs)

    return wrapped_view


def admin_required(view):
    """Require an authenticated admin user."""
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login"))
        if g.user["role"] != "admin":
            flash("Access restricted: Admin privileges required.", "danger")
            return redirect(url_for("billing.pos")), 403
        return view(**kwargs)

    return wrapped_view


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(
            url_for("dashboard.index" if g.user["role"] == "admin" else "billing.pos")
        )

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("login.html"), 400

        user = UserModel.authenticate(username, password)
        if user is None:
            flash("Invalid username or password.", "danger")
            return render_template("login.html"), 401

        session.clear()
        session.permanent = True
        session["user_id"] = user["user_id"]
        session["role"] = user["role"]
        flash(f"Welcome back, {user['full_name'] or user['username']}!", "success")

        if user["role"] == "admin":
            return redirect(url_for("dashboard.index"))
        return redirect(url_for("billing.pos"))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
