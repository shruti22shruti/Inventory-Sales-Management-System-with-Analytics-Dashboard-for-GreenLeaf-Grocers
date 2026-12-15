import os
import random
import sys
from datetime import date, datetime, timedelta
from faker import Faker
from werkzeug.security import generate_password_hash

# Allow running directly as `python database/seed_data.py`
if __name__ == "__main__":
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import Config
from database.db import get_connection, init_db


CATEGORIES = [
    "Fresh Produce",
    "Dairy & Eggs",
    "Bakery",
    "Grains & Pantry",
    "Beverages",
    "Snacks & Confectionery",
    "Household & Care",
]

# 60 curated grocery products: (name, category, unit_price, stock_qty, reorder_level, expiry_offset_days, velocity)
# velocity: 'fast', 'normal', 'slow'
PRODUCT_CATALOG = [
    # Fresh Produce (12)
    ("Organic Honeycrisp Apples (1kg)", "Fresh Produce", 4.50, 48, 15, 22, "fast"),
    ("Cavendish Bananas (Bunch)", "Fresh Produce", 1.80, 62, 20, 6, "fast"),
    ("Hass Avocados (3-Pack)", "Fresh Produce", 5.20, 12, 15, 8, "fast"),
    ("Baby Spinach Leaves (250g)", "Fresh Produce", 3.10, 9, 12, 4, "fast"),
    ("Roma Vine Tomatoes (1kg)", "Fresh Produce", 3.40, 40, 15, 10, "fast"),
    ("Organic Carrots (1kg)", "Fresh Produce", 2.60, 55, 15, 25, "normal"),
    ("English Cucumbers (Each)", "Fresh Produce", 1.40, 38, 12, 12, "normal"),
    ("Red Bell Peppers (500g)", "Fresh Produce", 3.80, 26, 10, 14, "normal"),
    ("Fresh Strawberries (400g)", "Fresh Produce", 4.90, 7, 12, 3, "fast"),
    ("Russet Potatoes (2.5kg)", "Fresh Produce", 4.20, 65, 15, 45, "normal"),
    ("Yellow Onions (2kg)", "Fresh Produce", 2.90, 58, 15, 50, "normal"),
    ("Heirloom Purple Radish (300g)", "Fresh Produce", 4.60, 28, 8, 9, "slow"),

    # Dairy & Eggs (10)
    ("Whole Farm Milk (1L)", "Dairy & Eggs", 2.40, 52, 20, 9, "fast"),
    ("Free-Range Brown Eggs (12s)", "Dairy & Eggs", 4.75, 14, 18, 18, "fast"),
    ("Greek Plain Yogurt (500g)", "Dairy & Eggs", 4.20, 32, 12, 11, "fast"),
    ("Grass-Fed Salted Butter (250g)", "Dairy & Eggs", 4.50, 44, 12, 60, "normal"),
    ("Aged Cheddar Block (300g)", "Dairy & Eggs", 5.80, 29, 10, 75, "normal"),
    ("Fresh Mozzarella Ball (200g)", "Dairy & Eggs", 3.95, 8, 10, 5, "normal"),
    ("Almond Unsweetened Milk (1L)", "Dairy & Eggs", 3.60, 35, 10, 90, "normal"),
    ("Organic Cottage Cheese (400g)", "Dairy & Eggs", 4.10, 18, 8, -2, "slow"),
    ("Kefir Probiotic Drink (750ml)", "Dairy & Eggs", 4.85, 22, 8, 13, "slow"),
    ("Heavy Whipping Cream (500ml)", "Dairy & Eggs", 3.70, 24, 10, 19, "normal"),

    # Bakery (8)
    ("Artisan Sourdough Loaf", "Bakery", 5.50, 18, 10, 4, "fast"),
    ("Whole Wheat Sandwich Bread", "Bakery", 3.20, 30, 12, 6, "fast"),
    ("Butter Croissants (4-Pack)", "Bakery", 4.90, 6, 10, 3, "fast"),
    ("Multigrain Bagels (6-Pack)", "Bakery", 4.40, 22, 8, 7, "normal"),
    ("Cinnamon Raisin Brioche", "Bakery", 5.25, 15, 6, 5, "normal"),
    ("Gluten-Free Millet Muffins (4s)", "Bakery", 6.40, 19, 6, 12, "slow"),
    ("Garlic Herb Flatbread", "Bakery", 3.80, 25, 8, 10, "normal"),
    ("Pumpernickel Rye Loaf", "Bakery", 4.60, 16, 6, -1, "slow"),

    # Grains & Pantry (10)
    ("Aged Basmati Rice (5kg)", "Grains & Pantry", 14.90, 42, 10, 360, "fast"),
    ("Extra Virgin Olive Oil (750ml)", "Grains & Pantry", 12.50, 28, 8, 240, "normal"),
    ("Organic Rolled Oats (1kg)", "Grains & Pantry", 4.30, 50, 12, 180, "fast"),
    ("Italian Durum Spaghetti (500g)", "Grains & Pantry", 2.20, 72, 20, 320, "fast"),
    ("Wildflower Raw Honey (500g)", "Grains & Pantry", 9.80, 25, 8, 400, "normal"),
    ("Quinoa Tri-Color (1kg)", "Grains & Pantry", 7.90, 30, 8, 270, "normal"),
    ("Canned Chickpeas (400g)", "Grains & Pantry", 1.65, 84, 20, 380, "normal"),
    ("Crushed San Marzano Tomatoes", "Grains & Pantry", 3.40, 46, 12, 300, "normal"),
    ("Truffle Infused Risotto Mix", "Grains & Pantry", 8.90, 21, 5, 160, "slow"),
    ("Cold-Milled Flaxseed Meal (450g)", "Grains & Pantry", 5.40, 11, 12, 95, "normal"),

    # Beverages (8)
    ("Cold-Pressed Orange Juice (1L)", "Beverages", 4.95, 24, 12, 10, "fast"),
    ("Colombian Roast Coffee (340g)", "Beverages", 11.20, 34, 10, 210, "fast"),
    ("Sparkling Mineral Water (6x500ml)", "Beverages", 5.60, 45, 15, 280, "fast"),
    ("Organic Matcha Green Tea (100g)", "Beverages", 13.50, 19, 6, 190, "normal"),
    ("Ginger Peach Kombucha (475ml)", "Beverages", 3.85, 9, 12, 24, "normal"),
    ("Oat Barista Blend (1L)", "Beverages", 4.10, 36, 10, 110, "normal"),
    ("Chamomile Herbal Tea (20 Bags)", "Beverages", 4.40, 27, 8, 260, "normal"),
    ("Tart Cherry Concentrate (500ml)", "Beverages", 11.80, 14, 5, 120, "slow"),

    # Snacks & Confectionery (6)
    ("Roasted Sea Salt Almonds (250g)", "Snacks & Confectionery", 6.20, 38, 10, 150, "fast"),
    ("70% Dark Chocolate Bar (100g)", "Snacks & Confectionery", 3.75, 54, 15, 180, "fast"),
    ("Kettle Sea Salt Chips (150g)", "Snacks & Confectionery", 2.95, 42, 14, 90, "normal"),
    ("Organic Trail Mix (300g)", "Snacks & Confectionery", 5.90, 8, 10, 115, "normal"),
    ("Baked Lentil Crisps (120g)", "Snacks & Confectionery", 3.40, 31, 10, 80, "normal"),
    ("Matcha White Chocolate Truffles", "Snacks & Confectionery", 7.60, 17, 5, 45, "slow"),

    # Household & Care (6)
    ("Eco Dishwashing Liquid (750ml)", "Household & Care", 4.30, 40, 10, 500, "normal"),
    ("Recycled Paper Towels (4-Roll)", "Household & Care", 6.50, 29, 10, 700, "fast"),
    ("Plant-Based Laundry Pods (30s)", "Household & Care", 11.90, 22, 8, 450, "normal"),
    ("Bamboo Compostable Trash Bags", "Household & Care", 5.80, 7, 10, 600, "normal"),
    ("Lavender Castile Hand Soap", "Household & Care", 4.95, 33, 10, 365, "normal"),
    ("Beeswax Reusable Food Wraps", "Household & Care", 9.50, 18, 5, 720, "slow"),
]


def seed_database(db_path: str | None = None, force: bool = False) -> dict:
    """
    Initialize schema and populate realistic GreenLeaf Grocers sample data:
    - 3 users (1 admin, 2 cashiers)
    - 8 suppliers
    - 60 products across 7 categories
    - 600+ sales records spanning the past 180 days
    """
    target_path = db_path or Config.DATABASE_PATH
    init_db(target_path)
    conn = get_connection(target_path)
    fake = Faker()
    Faker.seed(42)
    rng = random.Random(42)

    try:
        existing_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if existing_products > 0 and not force:
            return {
                "seeded": False,
                "message": "Database already contains data. Pass force=True to re-seed.",
            }

        if force:
            conn.executescript(
                """
                DELETE FROM sale_items;
                DELETE FROM sales;
                DELETE FROM products;
                DELETE FROM suppliers;
                DELETE FROM users;
                DELETE FROM sqlite_sequence;
                """
            )

        # 1. Users
        users = [
            ("admin", generate_password_hash("admin123"), "admin", "Shruti"),
            ("cashier1", generate_password_hash("cashier123"), "cashier", "Vikram"),
        ]
        conn.executemany(
            "INSERT INTO users (username, password_hash, role, full_name) VALUES (?, ?, ?, ?)",
            users,
        )
        cashier_ids = [
            row[0]
            for row in conn.execute("SELECT user_id FROM users").fetchall()
        ]

        # 2. Suppliers
        supplier_names = [
            "GreenValley Organic Farms",
            "Sunrise Dairy Co-op",
            "Artisan Hearth Bakery",
            "Harvest Gold Grains Ltd.",
            "PurePress Beverages",
            "NatureSnack Wholesalers",
            "EcoHome Essentials",
            "Metro Fresh Distributors",
        ]
        suppliers_data = []
        for s_name in supplier_names:
            domain = s_name.lower().replace(" ", "").replace(".", "").replace("-", "")[:14]
            suppliers_data.append(
                (
                    s_name,
                    fake.numerify("+1-555-###-####"),
                    f"orders@{domain}.com",
                    fake.address().replace("\n", ", "),
                )
            )
        conn.executemany(
            "INSERT INTO suppliers (name, phone, email, address) VALUES (?, ?, ?, ?)",
            suppliers_data,
        )
        supplier_ids = [
            row[0] for row in conn.execute("SELECT supplier_id FROM suppliers").fetchall()
        ]

        # 3. Products (60 products)
        today = date.today()
        product_rows = []
        product_meta = []  # keep track of price & velocity for realistic sales generation

        for idx, (name, category, price, stock_qty, reorder, exp_offset, velocity) in enumerate(
            PRODUCT_CATALOG, start=1
        ):
            barcode = f"8901000{idx:05d}"
            expiry_date = (today + timedelta(days=exp_offset)).isoformat()
            supplier_id = supplier_ids[(idx - 1) % len(supplier_ids)]
            product_rows.append(
                (name, barcode, category, price, stock_qty, reorder, expiry_date, supplier_id)
            )
            product_meta.append(
                {"idx": idx, "price": price, "velocity": velocity}
            )

        conn.executemany(
            """
            INSERT INTO products
                (name, barcode, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            product_rows,
        )
        db_products = conn.execute(
            "SELECT product_id, unit_price FROM products ORDER BY product_id"
        ).fetchall()

        fast_products = [
            (db_products[m["idx"] - 1][0], db_products[m["idx"] - 1][1])
            for m in product_meta
            if m["velocity"] == "fast"
        ]
        normal_products = [
            (db_products[m["idx"] - 1][0], db_products[m["idx"] - 1][1])
            for m in product_meta
            if m["velocity"] == "normal"
        ]
        slow_products = [
            (db_products[m["idx"] - 1][0], db_products[m["idx"] - 1][1])
            for m in product_meta
            if m["velocity"] == "slow"
        ]

        # 4. Sales & Sale Items (600+ sales over last 180 days)
        sales_count = 0
        items_count = 0
        start_date = today - timedelta(days=179)

        for day_offset in range(180):
            current_day = start_date + timedelta(days=day_offset)
            days_ago = 179 - day_offset
            is_weekend = current_day.weekday() >= 5
            # Slight upward growth trend + weekend bump (3-6 bills/day => ~650 bills total)
            base_bills = 4 if is_weekend else 3
            if days_ago < 30:
                base_bills += 1
            num_bills = rng.randint(base_bills, base_bills + 2)

            for _ in range(num_bills):
                hour = rng.choices(
                    list(range(8, 22)),
                    weights=[3, 5, 7, 8, 9, 7, 6, 6, 8, 10, 11, 9, 6, 4],
                )[0]
                minute = rng.randint(0, 59)
                second = rng.randint(0, 59)
                sale_time = f"{hour:02d}:{minute:02d}:{second:02d}"
                user_id = rng.choice(cashier_ids)

                # Choose 1 to 5 distinct products for this bill
                num_items = rng.choices([1, 2, 3, 4, 5], weights=[15, 30, 30, 15, 10])[0]
                chosen_products = []
                used_ids = set()

                for _ in range(num_items):
                    # Slow-moving items should have 0 sales in last 30 days
                    if days_ago > 30:
                        pool = rng.choices(
                            [fast_products, normal_products, slow_products],
                            weights=[55, 40, 5],
                        )[0]
                    else:
                        pool = rng.choices(
                            [fast_products, normal_products],
                            weights=[60, 40],
                        )[0]

                    pid, unit_price = rng.choice(pool)
                    if pid in used_ids:
                        continue
                    used_ids.add(pid)
                    qty = rng.choices([1, 2, 3, 4], weights=[55, 28, 12, 5])[0]
                    chosen_products.append((pid, qty, unit_price))

                if not chosen_products:
                    continue

                subtotal = round(sum(qty * price for _, qty, price in chosen_products), 2)
                discount_pct = rng.choices([0.0, 5.0, 10.0], weights=[78, 15, 7])[0]
                discount_amt = round(subtotal * (discount_pct / 100.0), 2)
                total_amt = round(subtotal - discount_amt, 2)

                cur = conn.execute(
                    """
                    INSERT INTO sales
                        (sale_date, sale_time, user_id, subtotal, discount_percent, discount_amount, total_amount)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        current_day.isoformat(),
                        sale_time,
                        user_id,
                        subtotal,
                        discount_pct,
                        discount_amt,
                        total_amt,
                    ),
                )
                sale_id = cur.lastrowid
                sales_count += 1

                for pid, qty, price in chosen_products:
                    conn.execute(
                        """
                        INSERT INTO sale_items (sale_id, product_id, quantity, price)
                        VALUES (?, ?, ?, ?)
                        """,
                        (sale_id, pid, qty, price),
                    )
                    items_count += 1

        conn.commit()
        return {
            "seeded": True,
            "users": len(users),
            "suppliers": len(suppliers_data),
            "products": len(product_rows),
            "sales": sales_count,
            "sale_items": items_count,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    summary = seed_database(force=True)
    print("GreenLeaf Grocers database seeded successfully:", summary)
