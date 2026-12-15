def test_unauthenticated_redirects_to_login(client):
    res = client.get("/dashboard", follow_redirects=False)
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]


def test_login_admin_redirects_to_dashboard(client):
    res = client.post(
        "/login",
        data={"username": "admin", "password": "admin123"},
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "/dashboard" in res.headers["Location"]


def test_login_cashier_redirects_to_billing(client):
    res = client.post(
        "/login",
        data={"username": "cashier1", "password": "cashier123"},
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "/billing" in res.headers["Location"]


def test_login_invalid_credentials_rejected(client):
    res = client.post(
        "/login",
        data={"username": "admin", "password": "wrongpassword"},
    )
    assert res.status_code == 401
    assert b"Invalid username or password" in res.data


def test_cashier_blocked_from_admin_routes(cashier_client):
    assert cashier_client.get("/dashboard").status_code == 403
    assert cashier_client.get("/products/").status_code == 403
    assert cashier_client.get("/reports/").status_code == 403


def test_logout_clears_session(admin_client):
    res = admin_client.get("/logout", follow_redirects=False)
    assert res.status_code == 302
    assert admin_client.get("/dashboard", follow_redirects=False).status_code == 302
