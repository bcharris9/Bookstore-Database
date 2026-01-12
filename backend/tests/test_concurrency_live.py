"""Integration-style concurrency tests against a running backend server.

These tests hit the live API (http://127.0.0.1:5000) instead of using fakes.
They will be skipped automatically if the backend is unreachable or if no books
are available for cart operations.
"""

import os
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests
from requests import HTTPError

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:5000")
BOOTSTRAP_MANAGER_USER = os.getenv("MANAGER_BOOTSTRAP_USER", "admin")
BOOTSTRAP_MANAGER_PASSWORD = os.getenv("MANAGER_BOOTSTRAP_PASSWORD", "admin")


def _ping_backend():
    try:
        requests.get(BASE_URL, timeout=1)
        return True
    except requests.exceptions.RequestException:
        return False


pytestmark = pytest.mark.skipif(not _ping_backend(), reason="Backend not reachable on 127.0.0.1:5000")


def _register_and_login(is_manager=False):
    username = f"concurrent_{uuid.uuid4().hex[:8]}"
    email = f"{username}@test"
    password = "Pass123!"

    if is_manager:
        # Use an existing manager account to authorize manager creation.
        bootstrap_resp = requests.post(
            f"{BASE_URL}/auth/login",
            json={"username": BOOTSTRAP_MANAGER_USER, "password": BOOTSTRAP_MANAGER_PASSWORD},
            timeout=3,
        )
        if bootstrap_resp.status_code != 200:
            pytest.fail(
                "Manager bootstrap login failed; ensure MANAGER_BOOTSTRAP_USER/PASSWORD "
                "reference a valid manager account for tests."
            )
        bootstrap_headers = {"Authorization": f"Bearer {bootstrap_resp.json()['access_token']}"}
        reg_payload = {
            "username": username,
            "email": email,
            "password": password,
            "is_manager": True,
        }
        reg_resp = requests.post(
            f"{BASE_URL}/auth/register",
            json=reg_payload,
            headers=bootstrap_headers,
            timeout=3,
        )
        print(f"[register] username={username} manager=True status={reg_resp.status_code}")
        if reg_resp.status_code not in (200, 201):
            pytest.fail(f"Register failed ({reg_resp.status_code}): {reg_resp.text}")

        # Now log in as the newly created manager to obtain manager-claimed token
        resp = requests.post(
            f"{BASE_URL}/auth/login",
            json={"username": username, "password": password},
            timeout=3,
        )
        resp.raise_for_status()
        print(f"[login] username={username} status={resp.status_code}")
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    try:
        reg_resp = requests.post(
            f"{BASE_URL}/auth/register",
            json={"username": username, "email": email, "password": password, "is_manager": is_manager},
            timeout=3,
        )
        print(f"[register] username={username} manager={is_manager} status={reg_resp.status_code}")
        if reg_resp.status_code not in (200, 201):
            pytest.fail(f"Register failed ({reg_resp.status_code}): {reg_resp.text}")

        resp = requests.post(
            f"{BASE_URL}/auth/login",
            json={"username": username, "password": password},
            timeout=3,
        )
        resp.raise_for_status()
        print(f"[login] username={username} status={resp.status_code}")
    except HTTPError as exc:
        pytest.fail(f"Auth endpoints not reachable (got {exc.response.status_code}); is the backend running?")

    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _get_first_book(headers):
    """Return the first book with available stock."""
    
    resp = requests.get(f"{BASE_URL}/books?page=1&per_page=50", headers=headers, timeout=3)
    if resp.status_code != 200:
        return None
    books = resp.json().get("books") or []
    for bk in books:
        qty = int(bk.get("quantity_available", 0))
        if qty > 0:
            return bk
    return None


@pytest.fixture(scope="module")
def user_headers():
    """Create a pool of users to stress endpoints."""
    return [_register_and_login() for _ in range(50)]


@pytest.fixture(scope="module")
def book(user_headers):
    # Use the first user's token to fetch a book
    bk = _get_first_book(user_headers[0])
    if not bk or int(bk.get("quantity_available", 0)) <= 0:
        pytest.skip("No books with available stock to test cart operations.")
    return bk


def _add_to_cart(headers, book_id):
    return requests.post(
        f"{BASE_URL}/cart/add",
        json={"book_id": book_id, "quantity": 1, "is_rental": False},
        headers=headers,
        timeout=3,
    )


def _checkout(headers):
    return requests.post(f"{BASE_URL}/cart/checkout", headers=headers, timeout=5)


def _find_book_by_title(headers, title, timeout=5):
    """Look up a book quickly using the search endpoint, then fall back to manager list."""
    try:
        resp = requests.get(
            f"{BASE_URL}/books/search",
            params={"q": title, "page": 1, "per_page": 1},
            headers=headers,
            timeout=timeout,
        )
        if resp.status_code == 200:
            books = resp.json().get("books", [])
            if books:
                return books[0]
    except requests.exceptions.RequestException:
        pass

    try:
        resp = requests.get(f"{BASE_URL}/manager/books", headers=headers, timeout=timeout)
    except requests.exceptions.RequestException:
        return None
    if resp.status_code != 200:
        return None
    for bk in resp.json().get("books", []):
        if bk.get("book_title") == title:
            return bk
    return None


def test_concurrent_cart_additions_live(user_headers, book):
    """Multiple users can add to cart at the same time; some may fail if stock is low."""
    
    with ThreadPoolExecutor(max_workers=len(user_headers)) as pool:
        futures = [pool.submit(_add_to_cart, hdrs, book["book_id"]) for hdrs in user_headers]
        responses = [f.result() for f in futures]

    # If stock is exhausted, all may fail with 400s; ensure no 5xx
    if not any(r.status_code == 200 for r in responses):
        assert all(r.status_code == 400 for r in responses), "Expected stock errors, got other failures"
    assert all(r.status_code < 500 for r in responses), "Unexpected server error during concurrent adds"


def test_concurrent_checkouts_live(user_headers, book):
    """Users can checkout concurrently and receive order responses."""
    
    # Seed carts; tolerate stock exhaustion
    seeded = 0
    for hdrs in user_headers:
        resp = _add_to_cart(hdrs, book["book_id"])
        if resp.status_code == 200:
            seeded += 1

    if seeded == 0:
        pytest.skip("No carts could be seeded due to stock exhaustion")

    with ThreadPoolExecutor(max_workers=len(user_headers)) as pool:
        futures = [pool.submit(_checkout, hdrs) for hdrs in user_headers]
        responses = [f.result() for f in futures]

    # At least one checkout should succeed; none should 5xx
    assert any(r.status_code == 200 for r in responses), "Expected at least one successful checkout"
    assert all(r.status_code < 500 for r in responses), "Unexpected server error during checkout"


def test_duplicate_registration_rejected():
    """Registering the same username twice should fail with 409."""
    
    username = f"dup_{uuid.uuid4().hex[:6]}"
    email = f"{username}@test"
    password = "Pass123!"

    first = requests.post(
        f"{BASE_URL}/auth/register",
        json={"username": username, "email": email, "password": password},
        timeout=3,
    )
    assert first.status_code in (200, 201), first.text

    second = requests.post(
        f"{BASE_URL}/auth/register",
        json={"username": username, "email": email, "password": password},
        timeout=3,
    )
    assert second.status_code == 409, second.text


def test_books_pagination_shape():
    """Books endpoint returns expected keys and honors per_page."""
    
    headers = _register_and_login()
    resp = requests.get(f"{BASE_URL}/books?page=1&per_page=2", headers=headers, timeout=3)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "books" in data and isinstance(data["books"], list)
    assert len(data["books"]) <= 2
    assert "total_pages" in data


def test_cart_remove_flow(user_headers, book):
    """Add to cart then remove and verify cart is empty."""
    
    hdrs = user_headers[0]
    add_resp = _add_to_cart(hdrs, book["book_id"])
    if add_resp.status_code != 200:
        pytest.skip(f"Add failed due to stock: {add_resp.text}")

    cart_resp = requests.get(f"{BASE_URL}/cart", headers=hdrs, timeout=3)
    assert cart_resp.status_code == 200, cart_resp.text
    items = cart_resp.json().get("items", [])
    assert items, "Cart should have an item after add"
    item_id = items[0]["cart_item_id"]

    del_resp = requests.delete(f"{BASE_URL}/cart/{item_id}", headers=hdrs, timeout=3)
    assert del_resp.status_code == 200, del_resp.text

    cart_resp = requests.get(f"{BASE_URL}/cart", headers=hdrs, timeout=3)
    assert cart_resp.status_code == 200, cart_resp.text
    assert cart_resp.json().get("items") == []


def test_add_beyond_inventory_rejected(user_headers, book):
    """Adding an excessive quantity should return an error."""
    
    hdrs = user_headers[0]
    resp = requests.post(
        f"{BASE_URL}/cart/add",
        json={"book_id": book["book_id"], "quantity": 1_000_000_000_000_000, "is_rental": False},
        headers=hdrs,
        timeout=3,
    )
    assert resp.status_code >= 400, resp.text


def test_manager_book_crud_live():
    """Manager can create, update, and delete a book."""
    mgr_headers = _register_and_login(is_manager=True)

    title = f"LiveTest-{uuid.uuid4().hex[:6]}"
    print(f"[manager] creating book title={title}")
    create_resp = requests.post(
        f"{BASE_URL}/manager/books",
        json={
            "title": title,
            "author": "Tester",
            "price_buy": 12.5,
            "price_rent": 5.0,
            "quantity": 5,
        },
        headers=mgr_headers,
        timeout=3,
    )
    assert create_resp.status_code in (200, 201), create_resp.text

    print("[manager] fetching created book for verification")
    created = _find_book_by_title(mgr_headers, title, timeout=5)
    if not created:
        pytest.fail("manager/books did not return the created book within 5s; check backend responsiveness")
    book_id = created["book_id"]
    print(f"[manager] found book_id={book_id}")

    print("[manager] updating book title")
    update_resp = requests.put(
        f"{BASE_URL}/manager/books/{book_id}",
        json={"field": "book_title", "value": title + "-updated"},
        headers=mgr_headers,
        timeout=3,
    )
    assert update_resp.status_code == 200, update_resp.text

    print("[manager] deleting book")
    delete_resp = requests.delete(f"{BASE_URL}/manager/books/{book_id}", headers=mgr_headers, timeout=3)
    assert delete_resp.status_code == 200, delete_resp.text

    # Ensure book is gone
    print("[manager] verifying deletion")
    assert _find_book_by_title(mgr_headers, title + "-updated") is None


def test_customer_orders_flow_live(book):
    """User can checkout and later retrieve the order via customer endpoint."""
    user_hdrs = _register_and_login()

    add_resp = _add_to_cart(user_hdrs, book["book_id"])
    if add_resp.status_code != 200:
        pytest.skip(f"Stock exhausted: {add_resp.text}")

    checkout_resp = _checkout(user_hdrs)
    assert checkout_resp.status_code == 200, checkout_resp.text
    order_id = checkout_resp.json().get("order_id")
    assert order_id, "checkout did not return order_id"

    orders_resp = requests.get(f"{BASE_URL}/customer/orders", headers=user_hdrs, timeout=3)
    assert orders_resp.status_code == 200, orders_resp.text
    orders = orders_resp.json().get("orders", [])
    assert any(o.get("order_id") == order_id for o in orders)


def test_manager_can_mark_order_paid_live(book):
    """Manager should be able to toggle paid flag for an order."""
    mgr_headers = _register_and_login(is_manager=True)
    user_hdrs = _register_and_login()

    add_resp = _add_to_cart(user_hdrs, book["book_id"])
    if add_resp.status_code != 200:
        pytest.skip(f"Stock exhausted: {add_resp.text}")

    checkout_resp = _checkout(user_hdrs)
    assert checkout_resp.status_code == 200, checkout_resp.text
    order_id = checkout_resp.json().get("order_id")
    assert order_id

    toggle_resp = requests.post(
        f"{BASE_URL}/manager/orders/{order_id}/paid",
        json={"is_paid": True},
        headers=mgr_headers,
        timeout=3,
    )
    assert toggle_resp.status_code == 200, toggle_resp.text
    assert toggle_resp.json().get("is_paid") is True
