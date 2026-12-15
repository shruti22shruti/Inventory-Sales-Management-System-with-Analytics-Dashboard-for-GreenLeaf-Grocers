from database.db import get_connection


def test_checkout_calculates_discount_and_deducts_stock(cashier_client, test_db_path):
    # Product 1: $4.00, stock 25; Product 2: $2.50, stock 4
    res = cashier_client.post(
        "/billing/checkout",
        json={
            "items": [
                {"product_id": 1, "quantity": 3},
                {"product_id": 2, "quantity": 2},
            ],
            "discount_percent": 10,
        },
    )
    assert res.status_code == 201
    payload = res.get_json()
    assert payload["ok"] is True
    # Subtotal = 3*4.00 + 2*2.50 = 17.00; 10% discount = 1.70; Total = 15.30
    assert payload["sale"]["subtotal"] == 17.00
    assert payload["sale"]["discount_amount"] == 1.70
    assert payload["sale"]["total_amount"] == 15.30

    conn = get_connection(test_db_path)
    p1_stock = conn.execute("SELECT stock_qty FROM products WHERE product_id = 1").fetchone()[0]
    p2_stock = conn.execute("SELECT stock_qty FROM products WHERE product_id = 2").fetchone()[0]
    conn.close()
    assert p1_stock == 22
    assert p2_stock == 2


def test_checkout_rejects_quantity_exceeding_stock(cashier_client, test_db_path):
    # Product 2 only has 4 units in stock
    res = cashier_client.post(
        "/billing/checkout",
        json={"items": [{"product_id": 2, "quantity": 10}], "discount_percent": 0},
    )
    assert res.status_code == 400
    assert "Insufficient stock" in res.get_json()["error"]

    # Ensure stock remained untouched
    conn = get_connection(test_db_path)
    p2_stock = conn.execute("SELECT stock_qty FROM products WHERE product_id = 2").fetchone()[0]
    conn.close()
    assert p2_stock == 4


def test_checkout_rejects_negative_and_zero_quantities(cashier_client):
    res_neg = cashier_client.post(
        "/billing/checkout",
        json={"items": [{"product_id": 1, "quantity": -2}], "discount_percent": 0},
    )
    assert res_neg.status_code == 400

    res_empty = cashier_client.post(
        "/billing/checkout",
        json={"items": [], "discount_percent": 0},
    )
    assert res_empty.status_code == 400


def test_receipt_html_pdf_and_csv_downloads(cashier_client):
    checkout = cashier_client.post(
        "/billing/checkout",
        json={"items": [{"product_id": 1, "quantity": 2}], "discount_percent": 5},
    )
    sale_id = checkout.get_json()["sale"]["sale_id"]

    html_res = cashier_client.get(f"/billing/receipt/{sale_id}")
    assert html_res.status_code == 200
    assert b"Organic Apples" in html_res.data

    pdf_res = cashier_client.get(f"/billing/receipt/{sale_id}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content_type == "application/pdf"
    assert pdf_res.data.startswith(b"%PDF")

    csv_res = cashier_client.get(f"/billing/receipt/{sale_id}/csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.content_type
    assert b"Organic Apples" in csv_res.data


def test_barcode_search_api(cashier_client):
    res = cashier_client.get("/billing/api/search?barcode=890100000001")
    assert res.status_code == 200
    data = res.get_json()
    assert data["found"] is True
    assert data["products"][0]["name"] == "Organic Apples"

    missing = cashier_client.get("/billing/api/search?barcode=000000000000")
    assert missing.status_code == 404
