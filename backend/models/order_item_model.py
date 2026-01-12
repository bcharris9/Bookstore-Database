"""Access patterns for the Order_Items table."""

from models.db import get_db


class OrderItemModel:
    _has_price_column = None  # lazy cache: True if Order_Items.price still exists

    @staticmethod
    def _order_items_has_price():
        """Detect once whether the legacy price column still exists."""
        if OrderItemModel._has_price_column is not None:
            return OrderItemModel._has_price_column

        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT 1
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = DATABASE()
                  AND TABLE_NAME = 'Order_Items'
                  AND COLUMN_NAME = 'price'
            """)
            OrderItemModel._has_price_column = cur.fetchone() is not None
            return OrderItemModel._has_price_column

    @staticmethod
    def _compute_price(book_id, is_rental):
        """Get the current book price for rental/purchase."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT price_rent, price_buy
                FROM Books
                WHERE book_id=%s
            """, (book_id,))
            row = cur.fetchone()
            if not row:
                raise ValueError(f"Book {book_id} not found for pricing")
            return row["price_rent"] if is_rental else row["price_buy"]

    @staticmethod
    def add_item(order_id, book_id, qty, is_rental):
        """Insert a single order line item and commit immediately."""
        db = get_db()
        with db.cursor() as cur:
            if OrderItemModel._order_items_has_price():
                price = OrderItemModel._compute_price(book_id, is_rental)
                cur.execute("""
                    INSERT INTO Order_Items (order_id, book_id, quantity, is_rental, price)
                    VALUES (%s, %s, %s, %s, %s)
                """, (order_id, book_id, qty, is_rental, price))
            else:
                cur.execute("""
                    INSERT INTO Order_Items (order_id, book_id, quantity, is_rental)
                    VALUES (%s, %s, %s, %s)
                """, (order_id, book_id, qty, is_rental))
            db.commit()

    @staticmethod
    def get_items(order_id):
        """Fetch items for a given order, joined with book metadata."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT 
                    b.book_id,
                    b.book_title,
                    b.author,
                    oi.quantity,
                    CASE WHEN oi.is_rental THEN b.price_rent ELSE b.price_buy END AS price,
                    oi.is_rental
                FROM Order_Items oi
                JOIN Books b ON oi.book_id = b.book_id
                WHERE oi.order_id=%s
            """, (order_id,))
            return cur.fetchall()

    @staticmethod
    def get_for_orders(order_ids):
        """
        Fetch items for multiple orders; order_ids is a list of ints.
        Uses a dynamic placeholder list because IN clauses need one per id.
        """
        if not order_ids:
            return []

        placeholders = ",".join(["%s"] * len(order_ids))
        db = get_db()
        with db.cursor() as cur:
            cur.execute(f"""
                SELECT 
                    oi.order_id,
                    b.book_title,
                    oi.quantity,
                    oi.is_rental,
                    CASE WHEN oi.is_rental THEN b.price_rent ELSE b.price_buy END AS price
                FROM Order_Items oi
                JOIN Books b ON oi.book_id = b.book_id
                WHERE oi.order_id IN ({placeholders})
                ORDER BY oi.order_id ASC
            """, tuple(order_ids))
            rows = cur.fetchall()
            return rows
