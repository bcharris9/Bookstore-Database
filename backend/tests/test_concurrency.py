"""Concurrency-focused tests for cart flows using in-memory fakes."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor
import pathlib
import sys

import pytest
from flask import Flask

# Ensure backend package is on sys.path when running directly
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from services import cart_service


class FakeBookModel:
    """Thread-safe in-memory inventory for books."""

    def __init__(self):
        self._lock = threading.Lock()
        self._books = {
            1: {
                "book_id": 1,
                "book_title": "Concurrency 101",
                "price_buy": 15.0,
                "price_rent": 5.0,
                "quantity_available": 20,
            }
        }

    def get_by_id(self, book_id):
        with self._lock:
            book = self._books.get(book_id)
            return dict(book) if book else None

    def decrement_quantity(self, book_id, qty):
        with self._lock:
            book = self._books[book_id]
            if book["quantity_available"] < qty:
                raise ValueError("Not enough stock")
            book["quantity_available"] -= qty

    def increment_quantity(self, book_id, qty):
        with self._lock:
            book = self._books[book_id]
            book["quantity_available"] += qty


class FakeCartModel:
    """Thread-safe cart storage keyed by user_id."""

    def __init__(self, book_model: FakeBookModel):
        self._lock = threading.Lock()
        self._store = {}
        self._book_model = book_model
        self._next_id = 1

    def add_item(self, user_id, book_id, quantity, is_rental):
        with self._lock:
            user_cart = self._store.setdefault(user_id, [])
            user_cart.append({
                "cart_item_id": self._next_id,
                "book_id": book_id,
                "book_title": self._book_model.get_by_id(book_id)["book_title"],
                "price_buy": self._book_model.get_by_id(book_id)["price_buy"],
                "price_rent": self._book_model.get_by_id(book_id)["price_rent"],
                "quantity": quantity,
                "is_rental": is_rental,
                "reserved_until": time.time() + 999,  # far future by default
            })
            self._next_id += 1

    def get_items(self, user_id):
        with self._lock:
            return list(self._store.get(user_id, []))

    def remove_item(self, cart_item_id):
        with self._lock:
            for user_id, items in self._store.items():
                self._store[user_id] = [i for i in items if i["cart_item_id"] != cart_item_id]

    def get_item(self, cart_item_id):
        with self._lock:
            for items in self._store.values():
                for item in items:
                    if item["cart_item_id"] == cart_item_id:
                        return dict(item)
            return None

    def expire_items(self, user_id=None):
        """Remove expired items and return them for restocking."""
        now = time.time()
        expired = []
        with self._lock:
            users = [user_id] if user_id is not None else list(self._store.keys())
            for uid in users:
                items = self._store.get(uid, [])
                keep = []
                for item in items:
                    if item.get("reserved_until") is not None and item["reserved_until"] <= now:
                        expired.append({
                            "cart_item_id": item["cart_item_id"],
                            "book_id": item["book_id"],
                            "quantity": item["quantity"],
                        })
                    else:
                        keep.append(item)
                self._store[uid] = keep
        return expired

    def clear_cart(self, user_id):
        with self._lock:
            self._store[user_id] = []


class FakeOrderModel:
    """Track created orders."""

    def __init__(self):
        self._lock = threading.Lock()
        self.orders = []
        self._next_id = 1

    def create(self, user_id, total):
        with self._lock:
            order_id = self._next_id
            self._next_id += 1
            self.orders.append({"order_id": order_id, "user_id": user_id, "total": total})
            return order_id


class FakeOrderItemModel:
    def __init__(self):
        self.items = []

    def add_item(self, order_id, book_id, quantity, is_rental):
        self.items.append({
            "order_id": order_id,
            "book_id": book_id,
            "quantity": quantity,
            "is_rental": is_rental,
        })


class FakeUserModel:
    def get_by_id(self, user_id):
        return {"user_id": user_id, "email": f"user{user_id}@example.com", "username": f"user{user_id}"}


@pytest.fixture
def app(monkeypatch) -> Flask:
    """Create a Flask app with cart dependencies replaced by thread-safe fakes."""
    app = create_app()
    app.config["TESTING"] = True

    book_model = FakeBookModel()
    cart_model = FakeCartModel(book_model)
    order_model = FakeOrderModel()
    order_item_model = FakeOrderItemModel()
    user_model = FakeUserModel()

    # Patch models in cart_service
    monkeypatch.setattr(cart_service, "BookModel", book_model)
    monkeypatch.setattr(cart_service, "CartModel", cart_model)
    monkeypatch.setattr(cart_service, "OrderModel", order_model)
    monkeypatch.setattr(cart_service, "OrderItemModel", order_item_model)
    monkeypatch.setattr(cart_service, "UserModel", user_model)
    monkeypatch.setattr(cart_service, "send_receipt_email", lambda *args, **kwargs: (True, None))

    # Context-local identity to vary per thread
    user_ctx = threading.local()
    user_ctx.user_id = None

    def fake_identity():
        return user_ctx.user_id

    monkeypatch.setattr(cart_service, "get_jwt_identity", fake_identity)

    app.testing_context = user_ctx  # store for tests
    return app


def _run_as_user(app: Flask, user_id: int, func, *args, **kwargs):
    """Run a cart_service function with a specific user identity."""
    app.testing_context.user_id = user_id
    with app.app_context():
        return func(*args, **kwargs)


def test_concurrent_cart_additions_do_not_error(app):
    """Multiple users should be able to add items concurrently without crashes."""
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [
            pool.submit(_run_as_user, app, user_id, cart_service.cart_add, 1, 1, False)
            for user_id in range(1, 6)
        ]
        results = [f.result() for f in futures]

    # All responses should be 200 OK equivalents
    for resp, status in results:
        assert status == 200
        assert resp.get_json()["message"] == "Added to cart"


def test_concurrent_checkout_consumes_inventory(app):
    """Simulate two users checking out concurrently and ensure inventory tracks."""
    # Seed carts
    _run_as_user(app, 1, cart_service.cart_add, 1, 2, False)
    _run_as_user(app, 2, cart_service.cart_add, 1, 3, False)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [
            pool.submit(_run_as_user, app, uid, cart_service.cart_checkout)
            for uid in (1, 2)
        ]
        outcomes = [f.result() for f in results]

    # Both checkouts should succeed
    for resp, status in outcomes:
        assert status == 200
        body = resp.get_json()
        assert body["message"] == "Order placed"
        assert body["order_id"] > 0

    # Remaining inventory should reflect total quantity (20 - 2 - 3 = 15)
    remaining = cart_service.BookModel.get_by_id(1)["quantity_available"]
    assert remaining == 15


def test_concurrent_adds_respect_inventory(app):
    """Many concurrent adds should not drive inventory negative."""
    # Reset stock for this scenario
    cart_service.BookModel._books[1]["quantity_available"] = 10

    def add_one(user_id):
        return _run_as_user(app, user_id, cart_service.cart_add, 1, 3, False)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = [pool.submit(add_one, uid).result() for uid in range(1, 5)]

    # At least one request should fail when stock is insufficient
    failures = [r for r in results if r[1] != 200]
    assert failures, "Expected some add attempts to fail when exceeding inventory"

    remaining = cart_service.BookModel.get_by_id(1)["quantity_available"]
    assert remaining >= 0


def test_add_remove_same_user_stays_consistent(app):
    """Rapid add/remove loops should leave cart in a consistent state."""
    user_id = 42

    def add_and_remove():
        resp, status = _run_as_user(app, user_id, cart_service.cart_add, 1, 1, False)
        if status == 200:
            # remove first item id from fake cart
            items = cart_service.CartModel.get_items(user_id)
            if items:
                _run_as_user(app, user_id, cart_service.cart_remove, items[0]["cart_item_id"])

    with ThreadPoolExecutor(max_workers=5) as pool:
        [pool.submit(add_and_remove).result() for _ in range(10)]

    # Cart should be empty or contain at most one item (no duplicates/leaks)
    final_items = cart_service.CartModel.get_items(user_id)
    assert len(final_items) <= 1


def test_cleanup_expired_reservations_returns_inventory(app):
    """Expired items should be removed and inventory restored."""
    # Seed with an item then force expire
    _run_as_user(app, 1, cart_service.cart_add, 1, 2, False)

    # Mark the fake cart entries as expired and run cleanup
    cart_service.CartModel._store[1][0]["reserved_until"] = 0  # pretend expired
    cart_service.cleanup_expired_reservations(user_id=1, force=True)

    # Inventory should return to original (20) after releasing 2
    remaining = cart_service.BookModel.get_by_id(1)["quantity_available"]
    assert remaining == 20
