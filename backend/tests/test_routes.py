"""Route-level tests using the Flask test client with stubbed services."""

from routes import auth_routes, book_routes, manager_routes, cart_routes, customer_routes


def test_register_route_calls_service_as_user_when_unauthenticated(client, monkeypatch):
    called = {}

    def fake_register(data):
        called["data"] = data
        return {"message": "ok"}, 201

    monkeypatch.setattr(auth_routes, "register_user", fake_register)

    resp = client.post("/auth/register", json={"username": "u", "email": "u@x", "password": "pw"})
    assert resp.status_code == 201
    assert called["data"]["username"] == "u"
    assert called["data"]["is_manager"] is False


def test_register_route_requires_manager_token_for_manager_accounts(client):
    resp = client.post("/auth/register", json={
        "username": "u",
        "email": "u@x",
        "password": "pw",
        "is_manager": True,
    })
    assert resp.status_code == 403


def test_register_route_allows_manager_with_manager_token(client, monkeypatch, auth_header):
    captured = {}

    def fake_register(data):
        captured["data"] = data
        return {"message": "ok"}, 201

    monkeypatch.setattr(auth_routes, "register_user", fake_register)

    resp = client.post(
        "/auth/register",
        json={"username": "u", "email": "u@x", "password": "pw", "is_manager": True},
        headers=auth_header(is_manager=True),
    )

    assert resp.status_code == 201
    assert captured["data"]["is_manager"] is True


def test_login_route_calls_service(client, monkeypatch):
    def fake_login(data):
        return {"message": "ok"}, 200

    monkeypatch.setattr(auth_routes, "login_user", fake_login)
    resp = client.post("/auth/login", json={"username": "u", "password": "pw"})
    assert resp.status_code == 200


def test_books_requires_auth(client):
    resp = client.get("/books/")
    assert resp.status_code == 401


def test_books_route_passes_pagination(client, auth_header, monkeypatch):
    captured = {}

    def fake_get_books(page, per_page, keyword=None):
        captured["page"] = page
        captured["per_page"] = per_page
        captured["keyword"] = keyword
        return {"books": []}, 200

    monkeypatch.setattr(book_routes, "get_books", fake_get_books)
    resp = client.get("/books/?page=3&per_page=5", headers=auth_header())

    assert resp.status_code == 200
    assert captured["page"] == 3
    assert captured["per_page"] == 5
    assert captured["keyword"] is None


def test_cart_add_forwards_payload(client, auth_header, monkeypatch):
    captured = {}

    def fake_add(book_id, qty, is_rental):
        captured["args"] = (book_id, qty, is_rental)
        return {"message": "ok"}, 200

    monkeypatch.setattr(cart_routes, "cart_add", fake_add)
    resp = client.post(
        "/cart/add",
        json={"book_id": 5, "quantity": 2, "is_rental": True},
        headers=auth_header(),
    )

    assert resp.status_code == 200
    assert captured["args"] == (5, 2, True)


def test_cart_checkout_calls_service(client, auth_header, monkeypatch):
    monkeypatch.setattr(cart_routes, "cart_checkout", lambda: ({"message": "done"}, 200))

    resp = client.post("/cart/checkout", headers=auth_header())
    assert resp.status_code == 200


def test_customer_orders(client, auth_header, monkeypatch):
    monkeypatch.setattr(customer_routes, "get_customer_orders", lambda: ({"orders": []}, 200))

    resp = client.get("/customer/orders", headers=auth_header())
    assert resp.status_code == 200
