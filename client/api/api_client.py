"""Thin wrapper around backend HTTP API calls."""

import requests
import time
from state.session import Session

BASE_URL = "http://127.0.0.1:5000"

def _auth_headers():
    """Return Authorization header containing the current JWT."""
    return {"Authorization": f"Bearer {Session.get_token()}"}

def _timed_request(method, url, **kwargs):
    """Send an HTTP request with timing/logging and a default timeout."""
    # Note: Apply a default timeout so the UI can surface timeouts cleanly.
    kwargs.setdefault("timeout", 5)
    start = time.perf_counter()
    resp = None
    err = None
    try:
        resp = requests.request(method, url, **kwargs)
        # Note: Treat non-JSON 403 responses as connectivity errors.
        if resp.status_code == 403:
            ctype = resp.headers.get("Content-Type", "")
            looks_json = "json" in ctype.lower()
            if not looks_json:
                raise requests.exceptions.ConnectionError(
                    f"Backend unreachable or refused connection (HTTP 403). Body: {(resp.text or '').strip()[:200]}"
                )
        return resp
    except Exception as exc:
        err = exc
        raise
    finally:
        elapsed_ms = (time.perf_counter() - start) * 1000
        status = resp.status_code if resp is not None else "error"
        err_note = "" if err is None else f" ({err.__class__.__name__}: {err})"
        body_note = ""
        if err is None and resp is not None and resp.status_code >= 400:
            # Note: Include a trimmed response body snippet to aid debugging.
            snippet = " ".join((resp.text or "").split())[:200]
            if snippet:
                body_note = f" | body: {snippet}"
        print(f"[APIClient] {method.upper()} {url} -> {status}{err_note}{body_note} in {elapsed_ms:.1f} ms")

class APIClient:

    @staticmethod
    def login(username, password):
        """POST /auth/login with user credentials."""
        return _timed_request("post", f"{BASE_URL}/auth/login", json={
            "username": username,
            "password": password
        })

    @staticmethod
    def register(username, email, password, is_manager=False):
        """POST /auth/register to create a user (optionally manager)."""
        headers = _auth_headers() if Session.get_token() else None
        return _timed_request(
            "post",
            f"{BASE_URL}/auth/register",
            json={
                "username": username,
                "email": email,
                "password": password,
                "is_manager": is_manager
            },
            headers=headers
        )

    @staticmethod
    def place_order(items):
        """POST /orders/place to create an order from cart items."""
        return _timed_request(
            "post",
            f"{BASE_URL}/orders/place",
            json={"items": items},
            headers=_auth_headers()
        )

    @staticmethod
    def get_all_orders(page=1, unpaid_only=False):
        """GET /manager/orders to retrieve paginated orders."""
        flag = "1" if unpaid_only else "0"
        return _timed_request(
            "get",
            f"{BASE_URL}/manager/orders?page={page}&unpaid_only={flag}",
            headers=_auth_headers()
        )

    @staticmethod
    def set_order_paid(order_id, is_paid=True):
        """POST /manager/orders/{id}/paid to toggle paid status."""
        return _timed_request(
            "post",
            f"{BASE_URL}/manager/orders/{order_id}/paid",
            json={"is_paid": is_paid},
            headers=_auth_headers()
        )

    @staticmethod
    def get_books(page=1, per_page=20, keyword=None):
        """GET /books to list or search with pagination."""
        params = {"page": page, "per_page": per_page}
        if keyword:
            params["q"] = keyword

        return _timed_request(
            "get",
            f"{BASE_URL}/books",
            params=params,
            headers=_auth_headers()
        )

    @staticmethod
    def create_book(data):
        """POST /manager/books to create a book."""
        return _timed_request("post", f"{BASE_URL}/manager/books", json=data, headers=_auth_headers())

    @staticmethod
    def update_book(book_id, field, value):
        """PUT /manager/books/{id} to update a single field."""
        return _timed_request(
            "put",
            f"{BASE_URL}/manager/books/{book_id}",
            json={"field": field, "value": value},
            headers=_auth_headers()
        )

    @staticmethod
    def delete_book(book_id):
        """DELETE /manager/books/{id} to remove a book."""
        return _timed_request("delete", f"{BASE_URL}/manager/books/{book_id}", headers=_auth_headers())
    
    @staticmethod
    def cart_add(book_id, quantity, is_rental):
        """POST /cart/add to add a book to the cart."""
        return _timed_request(
            "post",
            f"{BASE_URL}/cart/add",
            json={"book_id": book_id, "quantity": quantity, "is_rental": is_rental},
            headers=_auth_headers()
        )

    @staticmethod
    def cart_view():
        """GET /cart to retrieve cart contents."""
        return _timed_request("get", f"{BASE_URL}/cart", headers=_auth_headers())

    @staticmethod
    def cart_remove(item_id):
        """DELETE /cart/{id} to remove a cart line item."""
        return _timed_request("delete", f"{BASE_URL}/cart/{item_id}", headers=_auth_headers())

    @staticmethod
    def cart_checkout():
        """POST /cart/checkout to convert the cart into an order."""
        return _timed_request("post", f"{BASE_URL}/cart/checkout", headers=_auth_headers())

    @staticmethod
    def get_my_orders():
        """GET /customer/orders to retrieve current user's orders."""
        return _timed_request(
            "get",
            f"{BASE_URL}/customer/orders",
            headers=_auth_headers()
        )
