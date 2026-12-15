from database.db import get_connection
from reports.analytics import compute_sales_analytics
from utils.validators import validate_date_range, validate_product_payload


def test_product_validation_rejects_negative_and_bad_dates():
    _, errors = validate_product_payload(
        {
            "name": "Bad Item",
            "category": "Bakery",
            "unit_price": "-5.00",
            "stock_qty": "-1",
            "reorder_level": "5",
            "expiry_date": "2026-99-99",
        }
    )
    assert len(errors) >= 3
    assert any("Unit price" in e for e in errors)
    assert any("Stock quantity" in e for e in errors)
    assert any("Invalid date" in e for e in errors)


def test_date_range_validation():
    _, _, err = validate_date_range("2026-12-10", "2026-12-01")
    assert err == "Start date cannot be after end date."


def test_low_stock_and_expiry_alerts_detected(app, test_db_path):
    conn = get_connection(test_db_path)
    try:
        analytics = compute_sales_analytics(db_conn=conn, expiry_days=15)
        low_names = [i["name"] for i in analytics["alerts"]["low_stock"]]
        exp_names = [i["name"] for i in analytics["alerts"]["expiry"]]
        assert "Fresh Milk 1L" in low_names
        assert "Fresh Milk 1L" in exp_names
        assert "Organic Apples" not in low_names
    finally:
        conn.close()


def test_pandas_analytics_computes_kpis_and_slow_movers(cashier_client, test_db_path):
    # Create a sale for product 1 only, leaving product 3 (Truffle Risotto) slow-moving
    cashier_client.post(
        "/billing/checkout",
        json={"items": [{"product_id": 1, "quantity": 5}], "discount_percent": 0},
    )

    conn = get_connection(test_db_path)
    try:
        analytics = compute_sales_analytics(db_conn=conn)
        assert analytics["kpis"]["total_revenue"] == 20.00
        assert analytics["kpis"]["total_bills"] == 1
        assert analytics["kpis"]["avg_bill_value"] == 20.00
        assert analytics["kpis"]["top_category_name"] == "Fresh Produce"
        assert analytics["kpis"]["top_category_share"] == 100.0

        slow_names = [s["name"] for s in analytics["slow_moving"]]
        assert "Truffle Risotto" in slow_names
    finally:
        conn.close()


def test_report_csv_exports(admin_client, cashier_client):
    cashier_client.post(
        "/billing/checkout",
        json={"items": [{"product_id": 1, "quantity": 2}], "discount_percent": 0},
    )

    for rtype in ["daily_sales", "monthly_sales", "top_products", "low_stock", "expiry", "slow_moving"]:
        res = admin_client.get(f"/reports/export/{rtype}")
        assert res.status_code == 200
        assert "text/csv" in res.content_type


def test_reports_date_range_filtering(admin_client, cashier_client):
    from datetime import date

    cashier_client.post(
        "/billing/checkout",
        json={"items": [{"product_id": 1, "quantity": 2}], "discount_percent": 0},
    )
    today = date.today().isoformat()
    res = admin_client.get(f"/reports/?start_date={today}&end_date={today}")
    assert res.status_code == 200

    api_res = admin_client.get(f"/reports/api/data?start_date={today}&end_date={today}")
    assert api_res.status_code == 200
    payload = api_res.get_json()
    assert payload["ok"] is True
    assert payload["analytics"]["kpis"]["total_bills"] == 1
    assert payload["analytics"]["kpis"]["total_revenue"] == 8.00
