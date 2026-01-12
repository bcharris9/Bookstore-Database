"""Data access layer for Books, including search, paging, and CRUD."""

from models.db import get_db

class BookModel:
    @staticmethod
    def search(keyword):
        """Search for books whose title or author matches a keyword."""
        db = get_db()
        with db.cursor() as cur:
            like = f"%{keyword}%"
            cur.execute("""
                SELECT *
                FROM Books
                WHERE book_title LIKE %s OR author LIKE %s
            """, (like, like))
            return cur.fetchall()

    @staticmethod
    def get_by_id(book_id):
        """Retrieve a single book by primary key."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT * FROM Books WHERE book_id=%s", (book_id,))
            return cur.fetchone()

    @staticmethod
    def decrement_quantity(book_id, qty):
        """Decrease available quantity; raise if insufficient stock."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                UPDATE Books
                SET quantity_available = quantity_available - %s
                WHERE book_id=%s AND quantity_available >= %s
            """, (qty, book_id, qty))
            if cur.rowcount == 0:
                raise ValueError(f"Not enough quantity for book_id={book_id}")
            db.commit()

    @staticmethod
    def increment_quantity(book_id, qty):
        """Increase available quantity (used when releasing reservations)."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                UPDATE Books
                SET quantity_available = quantity_available + %s
                WHERE book_id=%s
            """, (qty, book_id))
            db.commit()

    @staticmethod
    def get_all():
        """Return all book rows ordered by id (manager usage)."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT * FROM Books ORDER BY book_id ASC")
            return cur.fetchall()

    @staticmethod
    def get_paged(page, per_page):
        """Return a single page of books."""
        offset = (page - 1) * per_page
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT 
                    book_id,
                    book_title,
                    author,
                    price_buy,
                    price_rent,
                    quantity_available
                FROM Books
                ORDER BY book_id ASC
                LIMIT %s OFFSET %s
            """, (per_page, offset))
            return cur.fetchall()

    @staticmethod
    def count_all():
        """Count total books (for pagination)."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM Books")
            return cur.fetchone()["total"]

    @staticmethod
    def search_paged(keyword, page, per_page):
        """Search with pagination support."""
        offset = (page - 1) * per_page
        like = f"%{keyword}%"
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT 
                    book_id,
                    book_title,
                    author,
                    price_buy,
                    price_rent,
                    quantity_available
                FROM Books
                WHERE book_title LIKE %s OR author LIKE %s
                ORDER BY book_id ASC
                LIMIT %s OFFSET %s
            """, (like, like, per_page, offset))
            return cur.fetchall()

    @staticmethod
    def count_search(keyword):
        """Count search results for pagination metadata."""
        like = f"%{keyword}%"
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS total
                FROM Books
                WHERE book_title LIKE %s OR author LIKE %s
            """, (like, like))
            return cur.fetchone()["total"]

    @staticmethod
    def create(title, author, price_buy, price_rent, qty):
        """Insert a new book record."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("""
                INSERT INTO Books (book_title, author, price_buy, price_rent, quantity_available)
                VALUES (%s, %s, %s, %s, %s)
            """, (title, author, price_buy, price_rent, qty))
            db.commit()

    @staticmethod
    def update_field(book_id, field, value):
        """Update a single column; caller must validate `field` is safe."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute(f"UPDATE Books SET {field}=%s WHERE book_id=%s", (value, book_id))
            db.commit()

    @staticmethod
    def delete(book_id):
        """Delete a book by id."""
        db = get_db()
        with db.cursor() as cur:
            cur.execute("DELETE FROM Books WHERE book_id=%s", (book_id,))
            db.commit()
