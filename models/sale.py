from datetime import datetime
from database.db import get_db


class SaleModel:
    """Transactional billing and sales query operations."""

    @staticmethod
    def create_sale(
        user_id: int,
        items: list[dict],
        discount_percent: float = 0.0,
        sale_dt: datetime | None = None,
    ) -> dict:
        """
        Atomically validate stock, record a sale + sale_items, and deduct stock.
        `items` is a list of dicts: [{"product_id": int, "quantity": int}, ...].
        """
        if not items:
            raise ValueError("Cannot create a bill with no items.")

        if discount_percent < 0 or discount_percent > 100:
            raise ValueError("Discount percentage must be between 0 and 100.")

        # Merge duplicate product IDs in cart safely
        merged: dict[int, int] = {}
        for entry in items:
            pid = int(entry["product_id"])
            qty = int(entry["quantity"])
            if qty <= 0:
                raise ValueError("Item quantity must be a positive integer.")
            merged[pid] = merged.get(pid, 0) + qty

        db = get_db()
        now = sale_dt or datetime.now()
        sale_date = now.strftime("%Y-%m-%d")
        sale_time = now.strftime("%H:%M:%S")

        resolved_items = []
        subtotal = 0.0

        try:
            for pid, qty in merged.items():
                product = db.execute(
                    "SELECT product_id, name, unit_price, stock_qty FROM products WHERE product_id = ?",
                    (pid,),
                ).fetchone()
                if not product:
                    raise ValueError(f"Product ID {pid} does not exist.")
                if qty > product["stock_qty"]:
                    raise ValueError(
                        f"Insufficient stock for '{product['name']}': requested {qty}, available {product['stock_qty']}."
                    )
                line_price = float(product["unit_price"])
                subtotal += line_price * qty
                resolved_items.append((pid, qty, line_price))

            subtotal = round(subtotal, 2)
            discount_amount = round(subtotal * (discount_percent / 100.0), 2)
            total_amount = round(max(subtotal - discount_amount, 0.0), 2)

            cur = db.execute(
                """
                INSERT INTO sales
                    (sale_date, sale_time, user_id, subtotal, discount_percent, discount_amount, total_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sale_date,
                    sale_time,
                    user_id,
                    subtotal,
                    round(discount_percent, 2),
                    discount_amount,
                    total_amount,
                ),
            )
            sale_id = cur.lastrowid

            for pid, qty, line_price in resolved_items:
                db.execute(
                    """
                    INSERT INTO sale_items (sale_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?)
                    """,
                    (sale_id, pid, qty, line_price),
                )
                updated = db.execute(
                    """
                    UPDATE products
                    SET stock_qty = stock_qty - ?, updated_at = datetime('now')
                    WHERE product_id = ? AND stock_qty >= ?
                    """,
                    (qty, pid, qty),
                )
                if updated.rowcount != 1:
                    raise ValueError(f"Concurrent stock update conflict for product {pid}.")

            db.commit()
            return {
                "sale_id": sale_id,
                "sale_date": sale_date,
                "sale_time": sale_time,
                "subtotal": subtotal,
                "discount_percent": round(discount_percent, 2),
                "discount_amount": discount_amount,
                "total_amount": total_amount,
            }
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_receipt(sale_id: int) -> dict | None:
        db = get_db()
        sale = db.execute(
            """
            SELECT s.*, u.username AS cashier_username, u.full_name AS cashier_name
            FROM sales s
            JOIN users u ON s.user_id = u.user_id
            WHERE s.sale_id = ?
            """,
            (sale_id,),
        ).fetchone()
        if not sale:
            return None

        items = db.execute(
            """
            SELECT si.sale_item_id, si.product_id, p.name AS product_name,
                   p.category, si.quantity, si.price,
                   ROUND(si.quantity * si.price, 2) AS line_total
            FROM sale_items si
            JOIN products p ON si.product_id = p.product_id
            WHERE si.sale_id = ?
            ORDER BY si.sale_item_id ASC
            """,
            (sale_id,),
        ).fetchall()

        return {"sale": sale, "items": items}

    @staticmethod
    def list_recent(limit: int = 50, user_id: int | None = None):
        db = get_db()
        query = """
            SELECT s.*, u.username AS cashier_username, u.full_name AS cashier_name,
                   COALESCE(SUM(si.quantity), 0) AS total_items
            FROM sales s
            JOIN users u ON s.user_id = u.user_id
            LEFT JOIN sale_items si ON s.sale_id = si.sale_id
            WHERE 1=1
        """
        params = []
        if user_id is not None:
            query += " AND s.user_id = ?"
            params.append(user_id)
        query += " GROUP BY s.sale_id ORDER BY s.sale_date DESC, s.sale_time DESC, s.sale_id DESC LIMIT ?"
        params.append(limit)
        return db.execute(query, params).fetchall()
