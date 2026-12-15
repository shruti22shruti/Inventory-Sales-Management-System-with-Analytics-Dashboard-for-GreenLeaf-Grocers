from database.db import get_db


class ProductModel:
    """Data access helpers for grocery products and stock management."""

    @staticmethod
    def list_all(search: str = "", category: str = "", status: str = ""):
        db = get_db()
        query = """
            SELECT p.*, COALESCE(s.name, 'Unassigned') AS supplier_name
            FROM products p
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            WHERE 1=1
        """
        params = []

        if search:
            like = f"%{search.strip()}%"
            query += " AND (p.name LIKE ? OR p.barcode LIKE ? OR p.category LIKE ?)"
            params.extend([like, like, like])

        if category:
            query += " AND p.category = ?"
            params.append(category)

        if status == "low_stock":
            query += " AND p.stock_qty <= p.reorder_level"
        elif status == "out_of_stock":
            query += " AND p.stock_qty = 0"
        elif status == "expiring":
            query += " AND date(p.expiry_date) <= date('now', '+15 days')"

        query += " ORDER BY p.product_id DESC"
        return db.execute(query, params).fetchall()

    @staticmethod
    def list_categories() -> list[str]:
        db = get_db()
        rows = db.execute(
            "SELECT DISTINCT category FROM products ORDER BY category ASC"
        ).fetchall()
        return [r["category"] for r in rows]

    @staticmethod
    def get_by_id(product_id: int):
        db = get_db()
        return db.execute(
            """
            SELECT p.*, COALESCE(s.name, 'Unassigned') AS supplier_name
            FROM products p
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            WHERE p.product_id = ?
            """,
            (product_id,),
        ).fetchone()

    @staticmethod
    def get_by_barcode(barcode: str):
        db = get_db()
        return db.execute(
            "SELECT * FROM products WHERE barcode = ?", (barcode.strip(),)
        ).fetchone()

    @staticmethod
    def create(
        name: str,
        category: str,
        unit_price: float,
        stock_qty: int,
        reorder_level: int,
        expiry_date: str,
        barcode: str | None = None,
        supplier_id: int | None = None,
    ) -> int:
        db = get_db()
        clean_barcode = barcode.strip() if barcode and barcode.strip() else None
        cur = db.execute(
            """
            INSERT INTO products
                (name, barcode, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name.strip(),
                clean_barcode,
                category.strip(),
                round(float(unit_price), 2),
                int(stock_qty),
                int(reorder_level),
                expiry_date.strip(),
                supplier_id or None,
            ),
        )
        db.commit()
        return cur.lastrowid

    @staticmethod
    def update(
        product_id: int,
        name: str,
        category: str,
        unit_price: float,
        stock_qty: int,
        reorder_level: int,
        expiry_date: str,
        barcode: str | None = None,
        supplier_id: int | None = None,
    ) -> None:
        db = get_db()
        clean_barcode = barcode.strip() if barcode and barcode.strip() else None
        db.execute(
            """
            UPDATE products
            SET name = ?, barcode = ?, category = ?, unit_price = ?,
                stock_qty = ?, reorder_level = ?, expiry_date = ?,
                supplier_id = ?, updated_at = datetime('now')
            WHERE product_id = ?
            """,
            (
                name.strip(),
                clean_barcode,
                category.strip(),
                round(float(unit_price), 2),
                int(stock_qty),
                int(reorder_level),
                expiry_date.strip(),
                supplier_id or None,
                product_id,
            ),
        )
        db.commit()

    @staticmethod
    def delete(product_id: int) -> tuple[bool, str]:
        db = get_db()
        referenced = db.execute(
            "SELECT 1 FROM sale_items WHERE product_id = ? LIMIT 1", (product_id,)
        ).fetchone()
        if referenced:
            return (
                False,
                "Cannot delete product with existing sales history. Adjust stock to 0 instead.",
            )
        db.execute("DELETE FROM products WHERE product_id = ?", (product_id,))
        db.commit()
        return True, "Product deleted successfully."

    @staticmethod
    def search_for_pos(query: str = ""):
        db = get_db()
        if query.strip():
            like = f"%{query.strip()}%"
            return db.execute(
                """
                SELECT product_id, name, barcode, category, unit_price, stock_qty, reorder_level, expiry_date
                FROM products
                WHERE (name LIKE ? OR barcode = ? OR category LIKE ?)
                ORDER BY stock_qty DESC, name ASC
                LIMIT 40
                """,
                (like, query.strip(), like),
            ).fetchall()
        return db.execute(
            """
            SELECT product_id, name, barcode, category, unit_price, stock_qty, reorder_level, expiry_date
            FROM products
            ORDER BY stock_qty DESC, name ASC
            LIMIT 40
            """
        ).fetchall()
