"""Data access helpers for order headers (Orders table)."""

from models.db import get_db

class OrderModel:

    # -------------------------
    # Create order
    # -------------------------
    @staticmethod
    def create(user_id, total):
        """Insert a new order and return its primary key."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                INSERT INTO Orders (user_id, total_amount)
                VALUES (%s, %s)
            """, (user_id, total))
            db.commit()
            return cur.lastrowid

    # -------------------------
    # Get paged order headers
    # -------------------------
    @staticmethod
    def get_paged(page, per_page, unpaid_only):
        """Return a page of orders with user names; optionally unpaid only."""
        offset = (page - 1) * per_page
        db = get_db()
        with db.cursor() as cur:
            if unpaid_only:
                cur.execute("""
                    SELECT 
                        o.order_id,
                        u.username AS customer,
                        o.order_date,
                        o.total_amount,
                        o.is_paid
                    FROM Orders o
                    JOIN Users u ON o.user_id = u.user_id
                    WHERE o.is_paid = 0
                    ORDER BY o.order_id ASC
                    LIMIT %s OFFSET %s
                """, (per_page, offset))
            else:
                cur.execute("""
                    SELECT 
                        o.order_id,
                        u.username AS customer,
                        o.order_date,
                        o.total_amount,
                        o.is_paid
                    FROM Orders o
                    JOIN Users u ON o.user_id = u.user_id
                    ORDER BY o.order_id ASC
                    LIMIT %s OFFSET %s
                """, (per_page, offset))

            return cur.fetchall()

    # -------------------------
    # Count all orders
    # -------------------------
    @staticmethod
    def count_all(unpaid_only):
        """Count orders, optionally filtering by unpaid status."""
        db = get_db()
        with db.cursor() as cur:
            if unpaid_only:
                cur.execute("SELECT COUNT(*) AS total FROM Orders WHERE is_paid = 0")
            else:
                cur.execute("SELECT COUNT(*) AS total FROM Orders")
            row = cur.fetchone()
            return row["total"]

    # -------------------------
    # Update paid flag
    # -------------------------
    @staticmethod
    def update_paid(order_id, is_paid):
        """Mark an order as paid/unpaid."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute(
                "UPDATE Orders SET is_paid=%s WHERE order_id=%s",
                (1 if is_paid else 0, order_id)
            )
            db.commit()

    @staticmethod
    def get_for_user(user_id):
        """List a user's orders, newest first."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT
                    order_id,
                    order_date,
                    total_amount,
                    is_paid
                FROM Orders
                WHERE user_id = %s
                ORDER BY order_id DESC
            """, (user_id,))
            return cur.fetchall()
