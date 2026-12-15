# GreenLeaf Grocers — Project Technical Report

## 1. Executive Summary
Small and mid-sized grocery retailers frequently rely on paper registers or disconnected spreadsheets, resulting in unexpected stock-outs of fast-moving staples, spoilage losses on perishable inventory, manual billing mistakes, and zero visibility into daily or category-level revenue.

The **GreenLeaf Grocers Inventory & Sales Management System** solves these issues with a centralized Flask + SQLite web application featuring role-based access control, atomic Point-of-Sale (POS) billing, proactive low-stock and 15-day expiry alerting, and a `pandas` + `Plotly` analytics dashboard with 7-day sales forecasting.

---

## 2. Database Design & Normalization

### Entity-Relationship (ER) Diagram
```mermaid
erDiagram
    USERS ||--o{ SALES : "processes"
    SUPPLIERS ||--o{ PRODUCTS : "supplies"
    SALES ||--|{ SALE_ITEMS : "contains"
    PRODUCTS ||--o{ SALE_ITEMS : "sold_in"

    USERS {
        int user_id PK
        string username UK
        string password_hash
        string role
        string full_name
        string created_at
    }

    SUPPLIERS {
        int supplier_id PK
        string name
        string phone
        string email UK
        string address
    }

    PRODUCTS {
        int product_id PK
        string name
        string barcode UK
        string category
        float unit_price
        int stock_qty
        int reorder_level
        string expiry_date
        int supplier_id FK
    }

    SALES {
        int sale_id PK
        string sale_date
        string sale_time
        int user_id FK
        float subtotal
        float discount_percent
        float discount_amount
        float total_amount
    }

    SALE_ITEMS {
        int sale_item_id PK
        int sale_id FK
        int product_id FK
        int quantity
        float price
    }
```

### Normalization (3rd Normal Form — 3NF)
1. **1NF (Atomic Values & Primary Keys):** Every table defines a surrogate integer primary key (`user_id`, `supplier_id`, `product_id`, `sale_id`, `sale_item_id`) and atomic columns without repeating groups.
2. **2NF (No Partial Dependencies):** Line-item details (`quantity`, `price`) are factored into `sale_items` with a single-column surrogate key and foreign keys to `sales` and `products`. Notice `sale_items.price` captures the historical unit price at the moment of sale so later catalog price changes do not corrupt historical financial reports.
3. **3NF (No Transitive Dependencies):** Supplier contact information (`name`, `phone`, `email`, `address`) resides in `suppliers` rather than repeating inside `products`. Cashier details (`username`, `role`) reside in `users` rather than repeating in `sales`.
4. **Integrity Constraints:** `PRAGMA foreign_keys = ON`, `CHECK (unit_price >= 0)`, `CHECK (stock_qty >= 0)`, `CHECK (quantity > 0)`, `CHECK (discount_percent BETWEEN 0 AND 100)`, and `UNIQUE` constraints on `users.username`, `suppliers.email`, and `products.barcode`.

---

## 3. System Architecture
The codebase follows a clean modular separation of concerns:
- **`database/`**: SQLite connection pooling per Flask request (`g.db`), DDL schema (`schema.sql`), and synthetic data generator (`seed_data.py`).
- **`models/`**: Data access objects (`UserModel`, `SupplierModel`, `ProductModel`, `SaleModel`) encapsulating parameterized SQL queries and atomic transactions.
- **`routes/`**: Flask Blueprints (`auth`, `dashboard`, `products`, `billing`, `reports`) with decorator-based RBAC (`@login_required`, `@admin_required`).
- **`reports/`**: `pandas` analytical pipelines (`analytics.py`) and CSV/PDF serializers (`exporters.py`).
- **`utils/`**: Defensive input/CSV validators (`validators.py`) and alert engines (`alerts.py`).

---

## 4. Analytical Methodology & KPIs
Using `pandas` DataFrames loaded from SQLite:
- **KPIs:** Total Revenue, Average Bill Value ($\text{Revenue} \div \text{Bills}$), Stock Turnover ($\text{Units Sold} \div \text{Current Stock}$), Low-Stock Items Count, and Top Category Revenue Share (%).
- **Trend Reports:** Daily and monthly revenue/unit aggregations with custom date-range filtering.
- **Slow-Moving Inventory Detection:** Left-joins `products` against the trailing 30 days of `sale_items` to flag products with $\le 2$ units sold.
- **7-Day Sales Forecast:** Fits a linear trend (`numpy.polyfit`) over the trailing 30 days of daily totals blended with the 30-day average and weekday/weekend seasonality factor.

---

## 5. Challenges & Key Learnings
1. **Preventing Overselling Under Concurrent Billing:** Simply checking `stock_qty` in Python before updating is vulnerable to race conditions. Wrapping header insertion, line-item insertion, and a guarded `UPDATE products SET stock_qty = stock_qty - ? WHERE product_id = ? AND stock_qty >= ?` inside a single SQLite transaction ensures strict consistency and automatic rollback on failure.
2. **Referential Integrity vs. Product Deletion:** Hard-deleting a product that already appears in `sale_items` would either fail due to `ON DELETE RESTRICT` or destroy historical audit trails. The UI and model layer explicitly guard against this and guide the user to zero out stock instead.
3. **Date-Relative Seeding:** Hardcoding calendar dates in `seed_data.py` would cause "15-day expiry" and "30-day slow-moving" reports to break over time. Anchoring generated dates dynamically to `date.today()` guarantees the test dataset always exhibits realistic near-expiry, expired, and slow-moving alerts.
4. **Test Isolation:** Using `tmp_path` SQLite files per `pytest` fixture ensures all 20 unit and integration tests exercise real SQLite foreign keys and transactions without touching development data.
