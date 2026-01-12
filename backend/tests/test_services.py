from flask import jsonify

from services import book_service, manager_service, customer_service


def test_book_service_pagination(flask_app, monkeypatch):
    """get_books returns pagination metadata and books."""

    class FakeBookModel:
        @staticmethod
        def get_paged(page, per_page):
            assert page == 2 and per_page == 2
            return [{"book_id": 1}]

        @staticmethod
        def count_all():
            return 5

    monkeypatch.setattr(book_service, "BookModel", FakeBookModel)

    with flask_app.app_context():
        resp, status = book_service.get_books(page=2, per_page=2)

    data = resp.get_json()
    assert status == 200
    assert data["books"] == [{"book_id": 1}]
    assert data["total_pages"] == 3


def test_manager_orders_groups_items(flask_app, monkeypatch):
    """Orders for manager should be grouped with items and totals."""

    class FakeOrderModel:
        @staticmethod
        def get_paged(page, per_page, unpaid_only):
            assert page == 1
            return [
                {"order_id": 11, "customer": "alice", "order_date": "2024-01-01", "total_amount": 30, "is_paid": 0},
                {"order_id": 12, "customer": "bob", "order_date": "2024-01-02", "total_amount": 10, "is_paid": 1},
            ]

        @staticmethod
        def count_all(unpaid_only):
            return 2

    class FakeOrderItemModel:
        @staticmethod
        def get_for_orders(order_ids):
            assert order_ids == [11, 12]
            return [
                {"order_id": 11, "book_title": "Book A", "quantity": 1, "is_rental": 0, "price": 10},
                {"order_id": 11, "book_title": "Book B", "quantity": 2, "is_rental": 1, "price": 10},
                {"order_id": 12, "book_title": "Book C", "quantity": 1, "is_rental": 0, "price": 10},
            ]

    monkeypatch.setattr(manager_service, "OrderModel", FakeOrderModel)
    monkeypatch.setattr(manager_service, "OrderItemModel", FakeOrderItemModel)

    with flask_app.app_context():
        resp, status = manager_service.get_all_orders(page=1, unpaid_only=False, per_page=10)

    payload = resp.get_json()
    assert status == 200
    assert len(payload["orders"]) == 2
    assert payload["orders"][0]["items"][0]["book_title"] == "Book A"
    assert payload["total_pages"] == 1


def test_manager_book_validation(flask_app):
    """Missing fields and invalid update targets should be rejected."""
    with flask_app.app_context():
        resp, status = manager_service.create_book({"title": "x"})
        assert status == 400
        assert resp.get_json()["error"] == "Missing fields"

        resp, status = manager_service.update_book(book_id=1, field="bad", value="v")
        assert status == 400
        assert resp.get_json()["error"] == "Invalid field"


def test_manager_create_book_rejects_negative_values(flask_app):
    """Create book should fail on negative prices/quantity."""
    with flask_app.app_context():
        resp, status = manager_service.create_book({
            "title": "Bad Book",
            "author": "Author",
            "price_buy": -1,
            "price_rent": -1,
            "quantity_available": -1,
        })
        assert status == 400
        assert resp.get_json()["error"] == "Missing fields" or resp.get_json()["error"] == "Invalid field"


def test_book_service_search_pagination(flask_app, monkeypatch):
    """get_books with keyword should compute total_pages correctly."""

    class FakeBookModel:
        @staticmethod
        def search_paged(keyword, page, per_page):
            assert keyword == "foo"
            assert page == 2 and per_page == 3
            return [{"book_id": 1}, {"book_id": 2}]

        @staticmethod
        def count_search(keyword):
            assert keyword == "foo"
            return 5

    monkeypatch.setattr(book_service, "BookModel", FakeBookModel)

    with flask_app.app_context():
        resp, status = book_service.get_books(keyword="foo", page=2, per_page=3)

    data = resp.get_json()
    assert status == 200
    assert data["books"] == [{"book_id": 1}, {"book_id": 2}]
    assert data["total_pages"] == 2


def test_customer_orders_grouping(flask_app, monkeypatch):
    """Customer orders should combine headers and items for that user."""

    class FakeOrderModel:
        @staticmethod
        def get_for_user(user_id):
            assert user_id == "7"
            return [
                {"order_id": 21, "order_date": "2024-01-01", "total_amount": 5, "is_paid": 0},
                {"order_id": 22, "order_date": "2024-01-02", "total_amount": 15, "is_paid": 1},
            ]

    class FakeOrderItemModel:
        @staticmethod
        def get_for_orders(order_ids):
            assert order_ids == [21, 22]
            return [
                {"order_id": 21, "book_title": "A", "quantity": 1, "is_rental": 0, "price": 5},
                {"order_id": 22, "book_title": "B", "quantity": 3, "is_rental": 1, "price": 5},
            ]

    monkeypatch.setattr(customer_service, "OrderModel", FakeOrderModel)
    monkeypatch.setattr(customer_service, "OrderItemModel", FakeOrderItemModel)
    monkeypatch.setattr(customer_service, "get_jwt_identity", lambda: "7")

    with flask_app.app_context():
        resp, status = customer_service.get_customer_orders()

    data = resp.get_json()
    assert status == 200
    assert len(data["orders"]) == 2
    assert data["orders"][0]["items"][0]["book_title"] == "A"
