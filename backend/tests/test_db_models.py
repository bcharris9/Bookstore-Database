import pytest

from models import book_model, cart_model


class FakeCursor:
    """Lightweight context manager to capture SQL calls."""

    def __init__(self, fetchone_result=None, fetchall_result=None, rowcount=1):
        self.fetchone_result = fetchone_result
        self.fetchall_result = fetchall_result
        self.rowcount = rowcount
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append((sql, params))

    def fetchone(self):
        return self.fetchone_result

    def fetchall(self):
        return self.fetchall_result

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeDB:
    """Minimal DB stub that hands out the provided cursor."""

    def __init__(self, cursor):
        self._cursor = cursor
        self.commit_calls = 0

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commit_calls += 1


def test_decrement_quantity_commits_when_stock_sufficient(monkeypatch):
    cursor = FakeCursor(rowcount=1)
    fake_db = FakeDB(cursor)
    monkeypatch.setattr(book_model, "get_db", lambda: fake_db)

    book_model.BookModel.decrement_quantity(book_id=10, qty=2)

    assert "UPDATE Books" in cursor.executed[0][0]
    assert fake_db.commit_calls == 1


def test_decrement_quantity_raises_when_not_enough_stock(monkeypatch):
    cursor = FakeCursor(rowcount=0)
    fake_db = FakeDB(cursor)
    monkeypatch.setattr(book_model, "get_db", lambda: fake_db)

    with pytest.raises(ValueError):
        book_model.BookModel.decrement_quantity(book_id=7, qty=5)

    assert fake_db.commit_calls == 0


def test_expire_items_returns_deleted_rows_and_releases_inventory(monkeypatch):
    expired_rows = [
        {"cart_item_id": 1, "book_id": 3, "quantity": 2},
        {"cart_item_id": 2, "book_id": 4, "quantity": 1},
    ]
    cursor = FakeCursor(fetchall_result=expired_rows)
    fake_db = FakeDB(cursor)
    monkeypatch.setattr(cart_model, "get_db", lambda: fake_db)

    result = cart_model.CartModel.expire_items(user_id=42)

    assert result == expired_rows
    assert len(cursor.executed) == 2
    assert "WHERE reserved_until IS NOT NULL" in cursor.executed[0][0]
    assert cursor.executed[0][1] == (42,)
    assert cursor.executed[1][0].startswith("DELETE FROM Cart WHERE cart_item_id IN")
    assert fake_db.commit_calls == 1
