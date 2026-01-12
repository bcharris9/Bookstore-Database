"""Data access helpers for the Users table."""

from models.db import get_db

class UserModel:
    @staticmethod
    def get_by_username(username):
        """Fetch a user record by username or return None."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT * FROM Users WHERE username=%s", (username,))
            return cur.fetchone()
        
    @staticmethod
    def get_by_email(email):
        """Fetch a user record by email or return None."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT * FROM Users WHERE email=%s", (email,))
            return cur.fetchone()

    @staticmethod
    def get_by_id(user_id):
        """Fetch a user record by primary key."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT * FROM Users WHERE user_id=%s", (user_id,))
            return cur.fetchone()

    @staticmethod
    def create(username, email, pw_hash, is_manager=False):
        """Insert a new user and persist immediately."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                INSERT INTO Users (username, email, password_hash, is_manager)
                VALUES (%s, %s, %s, %s)
            """, (username, email, pw_hash, is_manager))
            db.commit()
