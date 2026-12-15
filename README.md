# GreenLeaf Grocers — Inventory & Sales Management System

A full-stack Python & Flask web application for retail grocery inventory control, Point-of-Sale (POS) billing, automated stock deduction, loss-prevention alerts, and `pandas`-powered sales analytics.

---

## Key Features

- **Role-Based Authentication (`werkzeug.security`)**:
  - **Admin**: Executive dashboard, product catalog CRUD, supplier directory, CSV bulk import/export, POS billing, and full analytics reports.
  - **Cashier**: Focused POS billing register, barcode scanning, receipt printing/downloading, and personal bill history.
- **Inventory & Product Catalog**:
  - Add, edit, delete (protected against deleting items with historical sales), search by name/barcode, and filter by category or alert status.
  - Bulk CSV product import with row-level validation and CSV catalog export.
- **POS Billing Engine**:
  - Barcode scanner input (`Enter` auto-adds item to cart) + instant search & category quick-filters.
  - Multi-item cart, percentage discount calculation, atomic SQLite transaction committing `sales` + `sale_items` and deducting `products.stock_qty`.
  - Rejects negative/zero quantities and prevents overselling beyond available stock.
  - Print-ready HTML receipts plus **PDF** (`fpdf2`) and **CSV** bill downloads.
- **Analytics & Reports (`pandas` + `Plotly`)**:
  - **KPIs**: Total Revenue, Average Bill Value, Stock Turnover, Low-Stock Items Count, Top Category Share (%).
  - **Interactive Charts** with **Revenue (₹) / Quantity (Units)** switcher and **Date Range Selector**:
    - Daily Sales Trend + **7-Day Sales Forecast**
    - Monthly Sales Performance
    - Top 10 Best-Selling Products
    - Category-Wise Sales Share
  - **Actionable Reports & CSV Exports**: Daily Sales, Monthly Sales, Top Products, Low-Stock Reorder Report, **15-Day Expiry Report**, and **30-Day Slow-Moving Products**.
  - **Low-Stock Email Alert Digest**: Configurable SMTP email sender with built-in dry-run preview when SMTP is not configured.

---

## Project Structure

```text
├── app.py                  # Flask application factory & blueprint registration
├── config.py               # App & database configuration
├── requirements.txt        # Python dependencies
├── Dockerfile              # Container build configuration
├── docker-compose.yml      # Turnkey Docker service with persistent volume
├── database/
│   ├── db.py               # SQLite connection lifecycle & schema initialization
│   ├── schema.sql          # Normalized 3NF DDL with PKs, FKs, CHECK constraints
│   └── seed_data.py        # Synthetic data generator (60 products, 800+ sales)
├── models/
│   ├── user.py             # User authentication & account queries
│   ├── product.py          # Product CRUD & POS search queries
│   ├── supplier.py         # Supplier management queries
│   └── sale.py             # Transactional billing & receipt retrieval
├── routes/
│   ├── auth.py             # Login, logout, RBAC decorators
│   ├── dashboard.py        # Admin dashboard & role home redirect
│   ├── products.py         # Product CRUD, CSV import/export, suppliers
│   ├── billing.py          # POS UI, barcode API, checkout, PDF/CSV receipts
│   └── reports.py          # Analytics page, date-filtered JSON API, CSV exports
├── reports/
│   ├── analytics.py        # Pandas aggregations, KPIs, slow-movers, 7-day forecast
│   └── exporters.py        # CSV report serializers & fpdf2 PDF receipt generator
├── utils/
│   ├── validators.py       # Payload, CSV, billing, and date-range validation
│   └── alerts.py           # Low-stock, 15-day expiry detection & SMTP email digest
├── templates/              # Jinja2 HTML templates
├── static/                 # CSS & JavaScript (POS + Plotly charts)
└── tests/                  # Pytest unit & integration test suite (20 tests)
```

---

## Setup & Running Locally

### 1. Create and Activate Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Seed the Sample Dataset (60 Products, 8 Suppliers, 800+ Sales)
```powershell
python database/seed_data.py
```

### 4. Start the Web Application
```powershell
python app.py
```
Open **http://127.0.0.1:5000** in your browser.

### Demo Accounts
| Role | Username | Password | Access |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Full Dashboard, Products, Suppliers, POS, Reports |
| **Cashier** | `cashier1` | `cashier123` | POS Billing & Bill History only |

---

## Running Automated Tests

Tests use an isolated temporary SQLite database per test (`tmp_path`) so your main `greenleaf.db` is never modified:
```powershell
pytest -v
```

---

## Docker Deployment (Bonus)

```bash
docker compose up --build
```
The app will be available at **http://localhost:5000** with persistent SQLite storage in a Docker volume.
