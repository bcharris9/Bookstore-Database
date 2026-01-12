"""Persistence helpers for shopping cart items."""

from models.db import get_db

class CartModel:

    @staticmethod
    def add_item(user_id, book_id, quantity, is_rental):
        """
        Insert or increment a cart line item depending on whether the same
        book/rental-mode already exists for the user.
        """
        db = get_db()
        with db.cursor() as cur:
            # If same book/type exists, increase quantity
            cur.execute("""
                SELECT cart_item_id, quantity
                FROM Cart
                WHERE user_id=%s AND book_id=%s AND is_rental=%s
            """, (user_id, book_id, is_rental))
            row = cur.fetchone()

            if row:
                new_qty = row["quantity"] + quantity
                cur.execute("""
                    UPDATE Cart
                    SET quantity=%s, reserved_until = NOW() + INTERVAL 30 MINUTE
                    WHERE cart_item_id=%s
                """, (new_qty, row["cart_item_id"]))
            else:
                cur.execute("""
                    INSERT INTO Cart (user_id, book_id, quantity, is_rental, reserved_until)
                    VALUES (%s, %s, %s, %s, NOW() + INTERVAL 30 MINUTE)
                """, (user_id, book_id, quantity, is_rental))

            db.commit()

    @staticmethod
    def get_items(user_id):
        """Return all cart items for a user, joined with book details."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT 
                    c.cart_item_id,
                    c.book_id,
                    b.book_title,
                    b.author,
                    b.price_buy,
                    b.price_rent,
                    c.quantity,
                    c.is_rental
                FROM Cart c
                JOIN Books b ON c.book_id = b.book_id
                WHERE c.user_id=%s AND (c.reserved_until IS NULL OR c.reserved_until > NOW())
            """, (user_id,))
            return cur.fetchall()

    @staticmethod
    def remove_item(cart_item_id):
        """Remove a single cart row."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("DELETE FROM Cart WHERE cart_item_id=%s", (cart_item_id,))
            db.commit()

    @staticmethod
    def get_item(cart_item_id):
        """Fetch a single cart item by id."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT cart_item_id, book_id, quantity, is_rental
                FROM Cart
                WHERE cart_item_id=%s AND (reserved_until IS NULL OR reserved_until > NOW())
            """, (cart_item_id,))
            return cur.fetchone()

    @staticmethod
    def expire_items(user_id=None):
        """
        Delete expired reservations (reserved_until <= now).
        Returns list of expired rows so caller can restock inventory.
        """
        db = get_db()
        with db.cursor() as cur:
            if user_id:
                cur.execute("""
                    SELECT cart_item_id, book_id, quantity
                    FROM Cart
                    WHERE reserved_until IS NOT NULL AND reserved_until <= NOW() AND user_id=%s
                """, (user_id,))
            else:
                cur.execute("""
                    SELECT cart_item_id, book_id, quantity
                    FROM Cart
                    WHERE reserved_until IS NOT NULL AND reserved_until <= NOW()
                """)
            expired = cur.fetchall()
            if not expired:
                return []

            ids = tuple(row["cart_item_id"] for row in expired)
            placeholders = ",".join(["%s"] * len(ids))
            cur.execute(f"DELETE FROM Cart WHERE cart_item_id IN ({placeholders})", ids)
            db.commit()
            return expired

    @staticmethod
    def clear_cart(user_id):
        """Remove every cart item for the given user."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("DELETE FROM Cart WHERE user_id=%s", (user_id,))
            db.commit()
