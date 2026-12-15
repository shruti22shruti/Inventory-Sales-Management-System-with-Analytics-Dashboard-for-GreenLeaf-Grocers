from werkzeug.security import check_password_hash, generate_password_hash
from database.db import get_db


class UserModel:
    """Data access helpers for user accounts and authentication."""

    @staticmethod
    def get_by_id(user_id: int):
        db = get_db()
        return db.execute(
            "SELECT user_id, username, role, full_name, created_at FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()

    @staticmethod
    def get_by_username(username: str):
        db = get_db()
        return db.execute(
            "SELECT * FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()

    @staticmethod
    def authenticate(username: str, password: str):
        user = UserModel.get_by_username(username)
        if user and check_password_hash(user["password_hash"], password):
            return user
        return None

    @staticmethod
    def create(username: str, password: str, role: str, full_name: str = "") -> int:
        db = get_db()
        cur = db.execute(
            """
            INSERT INTO users (username, password_hash, role, full_name)
            VALUES (?, ?, ?, ?)
            """,
            (username.strip(), generate_password_hash(password), role, full_name.strip()),
        )
        db.commit()
        return cur.lastrowid

    @staticmethod
    def list_all():
        db = get_db()
        return db.execute(
            "SELECT user_id, username, role, full_name, created_at FROM users ORDER BY user_id"
        ).fetchall()
