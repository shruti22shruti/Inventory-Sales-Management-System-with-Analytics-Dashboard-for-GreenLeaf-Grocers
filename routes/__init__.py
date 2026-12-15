from routes.auth import auth_bp
from routes.billing import billing_bp
from routes.dashboard import dashboard_bp
from routes.products import products_bp
from routes.reports import reports_bp

__all__ = ["auth_bp", "dashboard_bp", "products_bp", "billing_bp", "reports_bp"]
