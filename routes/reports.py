from flask import Blueprint, Response, current_app, flash, jsonify, redirect, render_template, request, url_for
from reports.analytics import compute_sales_analytics
from reports.exporters import export_report_csv
from routes.auth import admin_required
from utils.alerts import get_low_stock_alerts, send_low_stock_email_alert
from utils.validators import validate_date_range

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("/")
@admin_required
def index():
    start_raw = request.args.get("start_date", "")
    end_raw = request.args.get("end_date", "")
    start_date, end_date, err = validate_date_range(start_raw, end_raw)
    if err:
        flash(err, "danger")
        start_date, end_date = None, None

    analytics = compute_sales_analytics(
        start_date=start_date,
        end_date=end_date,
        expiry_days=current_app.config.get("EXPIRY_ALERT_DAYS", 15),
        slow_moving_days=current_app.config.get("SLOW_MOVING_DAYS", 30),
    )

    return render_template(
        "reports/index.html",
        analytics=analytics,
        start_date=start_date or "",
        end_date=end_date or "",
    )


@reports_bp.route("/api/data")
@admin_required
def api_data():
    start_raw = request.args.get("start_date", "")
    end_raw = request.args.get("end_date", "")
    start_date, end_date, err = validate_date_range(start_raw, end_raw)
    if err:
        return jsonify({"ok": False, "error": err}), 400

    analytics = compute_sales_analytics(
        start_date=start_date,
        end_date=end_date,
        expiry_days=current_app.config.get("EXPIRY_ALERT_DAYS", 15),
        slow_moving_days=current_app.config.get("SLOW_MOVING_DAYS", 30),
    )
    return jsonify({"ok": True, "analytics": analytics})


@reports_bp.route("/export/<string:report_type>")
@admin_required
def export_csv(report_type: str):
    start_raw = request.args.get("start_date", "")
    end_raw = request.args.get("end_date", "")
    start_date, end_date, err = validate_date_range(start_raw, end_raw)
    if err:
        flash(err, "danger")
        return redirect(url_for("reports.index")), 400

    analytics = compute_sales_analytics(start_date=start_date, end_date=end_date)
    try:
        csv_text, filename = export_report_csv(report_type, analytics)
    except ValueError:
        flash("Invalid report export type.", "danger")
        return redirect(url_for("reports.index")), 400

    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@reports_bp.route("/send-low-stock-email", methods=["POST"])
@admin_required
def trigger_low_stock_email():
    low_stock_items = get_low_stock_alerts()
    result = send_low_stock_email_alert(current_app.config, low_stock_items)
    return jsonify(result)
