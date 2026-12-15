from database.db import get_db


class SupplierModel:
    """Data access helpers for product suppliers."""

    @staticmethod
    def list_all():
        db = get_db()
        return db.execute(
            """
            SELECT s.*, COUNT(p.product_id) AS product_count
            FROM suppliers s
            LEFT JOIN products p ON s.supplier_id = p.supplier_id
            GROUP BY s.supplier_id
            ORDER BY s.name ASC
            """
        ).fetchall()

    @staticmethod
    def get_by_id(supplier_id: int):
        db = get_db()
        return db.execute(
            "SELECT * FROM suppliers WHERE supplier_id = ?", (supplier_id,)
        ).fetchone()

    @staticmethod
    def create(name: str, phone: str, email: str, address: str = "") -> int:
        db = get_db()
        cur = db.execute(
            "INSERT INTO suppliers (name, phone, email, address) VALUES (?, ?, ?, ?)",
            (name.strip(), phone.strip(), email.strip(), address.strip()),
        )
        db.commit()
        return cur.lastrowid

    @staticmethod
    def delete(supplier_id: int) -> None:
        db = get_db()
        db.execute("DELETE FROM suppliers WHERE supplier_id = ?", (supplier_id,))
        db.commit()
