from datetime import date, timedelta
import pytest
from werkzeug.security import generate_password_hash
from app import create_app
from config import Config
from database.db import get_connection, init_db


@pytest.fixture
def test_db_path(tmp_path):
    return str(tmp_path / "test_greenleaf.db")


@pytest.fixture
def app(test_db_path):
    class IsolatedTestConfig(Config):
        TESTING = True
        SECRET_KEY = "pytest-secret"
        DATABASE_PATH = test_db_path

    init_db(test_db_path)
    conn = get_connection(test_db_path)
    today = date.today()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, full_name) VALUES (?, ?, ?, ?)",
            ("admin", generate_password_hash("admin123"), "admin", "Test Admin"),
        )
        conn.execute(
            "INSERT INTO users (username, password_hash, role, full_name) VALUES (?, ?, ?, ?)",
            ("cashier1", generate_password_hash("cashier123"), "cashier", "Test Cashier"),
        )
        conn.execute(
            "INSERT INTO suppliers (name, phone, email, address) VALUES (?, ?, ?, ?)",
            ("GreenValley Farms", "+1-555-0100", "orders@greenvalley.test", "123 Farm Rd"),
        )
        # Product 1: Healthy stock, far expiry
        conn.execute(
            """
            INSERT INTO products (name, barcode, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("Organic Apples", "890100000001", "Fresh Produce", 4.00, 25, 10, (today + timedelta(days=40)).isoformat(), 1),
        )
        # Product 2: Low stock AND expiring in 5 days
        conn.execute(
            """
            INSERT INTO products (name, barcode, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("Fresh Milk 1L", "890100000002", "Dairy & Eggs", 2.50, 4, 10, (today + timedelta(days=5)).isoformat(), 1),
        )
        # Product 3: Healthy stock, far expiry, slow moving
        conn.execute(
            """
            INSERT INTO products (name, barcode, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("Truffle Risotto", "890100000003", "Grains & Pantry", 10.00, 15, 5, (today + timedelta(days=120)).isoformat(), 1),
        )
        conn.commit()
    finally:
        conn.close()

    flask_app = create_app(IsolatedTestConfig)
    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_client(app):
    c = app.test_client()
    c.post("/login", data={"username": "admin", "password": "admin123"})
    return c


@pytest.fixture
def cashier_client(app):
    c = app.test_client()
    c.post("/login", data={"username": "cashier1", "password": "cashier123"})
    return c
