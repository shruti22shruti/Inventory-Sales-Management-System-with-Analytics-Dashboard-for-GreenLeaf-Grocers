from flask import Blueprint, g, redirect, render_template, url_for
from models.sale import SaleModel
from reports.analytics import compute_sales_analytics
from routes.auth import admin_required, login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def home():
    if g.user["role"] == "admin":
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("billing.pos"))


@dashboard_bp.route("/dashboard")
@admin_required
def index():
    analytics = compute_sales_analytics()
    recent_sales = SaleModel.list_recent(limit=8)
    return render_template(
        "dashboard.html",
        kpis=analytics["kpis"],
        alerts=analytics["alerts"],
        top_products=analytics["top_products"][:5],
        category_share=analytics["category_share"],
        recent_sales=recent_sales,
    )
