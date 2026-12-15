import io


def test_admin_can_create_edit_and_delete_product(admin_client):
    # Create
    res = admin_client.post(
        "/products/add",
        data={
            "name": "Sourdough Loaf",
            "barcode": "890100000099",
            "category": "Bakery",
            "unit_price": "5.50",
            "stock_qty": "20",
            "reorder_level": "6",
            "expiry_date": "2027-01-10",
            "supplier_id": "1",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Sourdough Loaf" in res.data

    # Edit product_id=4
    res_edit = admin_client.post(
        "/products/4/edit",
        data={
            "name": "Artisan Sourdough Loaf",
            "barcode": "890100000099",
            "category": "Bakery",
            "unit_price": "6.00",
            "stock_qty": "18",
            "reorder_level": "6",
            "expiry_date": "2027-01-12",
            "supplier_id": "1",
        },
        follow_redirects=True,
    )
    assert res_edit.status_code == 200
    assert b"Artisan Sourdough Loaf" in res_edit.data

    # Delete product_id=4 (no sales yet)
    res_del = admin_client.post("/products/4/delete", follow_redirects=True)
    assert res_del.status_code == 200
    assert b"Product deleted successfully" in res_del.data


def test_csv_import_and_export(admin_client):
    csv_content = (
        "name,barcode,category,unit_price,stock_qty,reorder_level,expiry_date\n"
        "Greek Yogurt,890100000777,Dairy & Eggs,3.99,30,10,2027-03-01\n"
    ).encode("utf-8")

    res = admin_client.post(
        "/products/import",
        data={"csv_file": (io.BytesIO(csv_content), "import.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Imported 1 product(s)" in res.data
    assert b"Greek Yogurt" in res.data

    exp = admin_client.get("/products/export")
    assert exp.status_code == 200
    assert "text/csv" in exp.content_type
    assert b"Greek Yogurt" in exp.data


def test_cannot_delete_product_with_sales_history(admin_client, cashier_client):
    checkout = cashier_client.post(
        "/billing/checkout",
        json={"items": [{"product_id": 1, "quantity": 1}], "discount_percent": 0},
    )
    assert checkout.status_code == 201

    res_del = admin_client.post("/products/1/delete", follow_redirects=True)
    assert b"Cannot delete product with existing sales history" in res_del.data
