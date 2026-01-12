"""Cart-related business logic including checkout and email receipt."""

from flask import jsonify
from models.cart_model import CartModel
from models.book_model import BookModel
from models.order_model import OrderModel
from models.order_item_model import OrderItemModel
from models.user_model import UserModel
from flask_jwt_extended import get_jwt_identity
from utils.emailer import send_receipt_email
import time
import threading

def cart_add(book_id, quantity, is_rental):
    """Add an item to the authenticated user's cart with stock checks."""
    user_id = get_jwt_identity()

    cleanup_expired_reservations(user_id=user_id)

    # Basic validation to avoid negative or non-numeric quantities sneaking through
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return jsonify({"error": "Quantity must be a whole number."}), 400

    if quantity <= 0:
        return jsonify({"error": "Quantity must be at least 1."}), 400

    # 1. Fetch book info
    book = BookModel.get_by_id(book_id)
    if not book:
        return jsonify({"error": "Book not found"}), 404

    available = int(book["quantity_available"])

    # 2. Check current quantity already in cart (both rent/buy modes)
    existing_items = CartModel.get_items(user_id)
    existing_qty_same_mode = 0
    existing_qty_total = 0
    for item in existing_items:
        if item["book_id"] != book_id:
            continue
        existing_qty_total += item["quantity"]
        if item["is_rental"] == is_rental:
            existing_qty_same_mode = item["quantity"]

    # 3. Enforce inventory limit across both rental and purchase quantities
    if existing_qty_total + quantity > available:
        return jsonify({
            "error": (
                f"Only {available} copies available in total. "
                f"You already have {existing_qty_total} in your cart "
                f"({existing_qty_same_mode} of this type)."
            )
        }), 400

    # 4. Reserve inventory for this addition
    try:
        BookModel.decrement_quantity(book_id, quantity)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Could not reserve stock: {exc}"}), 500

    # 5. Add to cart
    CartModel.add_item(user_id, book_id, quantity, is_rental)

    return jsonify({"message": "Added to cart"}), 200


def cart_view():
    """Return cart contents for the current user."""
    user_id = get_jwt_identity()
    cleanup_expired_reservations(user_id=user_id)
    items = CartModel.get_items(user_id)
    return jsonify({"items": items}), 200


def cart_remove(cart_item_id):
    """Delete a specific cart line item and release its reservation."""
    item = CartModel.get_item(cart_item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404

    # Return reserved quantity to inventory
    BookModel.increment_quantity(item["book_id"], item["quantity"])

    CartModel.remove_item(cart_item_id)
    return jsonify({"message": "Removed"}), 200


def cart_checkout():
    """Convert a cart into an order, adjust inventory, and email a receipt."""
    user_id = get_jwt_identity()
    cleanup_expired_reservations(user_id=user_id)

    items = CartModel.get_items(user_id)

    if not items:
        return jsonify({"error": "Cart is empty"}), 400

    # Compute total
    total = 0
    receipt_items = []
    for item in items:
        price = item["price_rent"] if item["is_rental"] else item["price_buy"]
        total += price * item["quantity"]
        receipt_items.append({
            "book_title": item["book_title"],
            "quantity": item["quantity"],
            "price": price,
            "is_rental": item["is_rental"]
        })

    # Create order
    order_id = OrderModel.create(user_id, total)

    # Create order items
    for item in items:
        OrderItemModel.add_item(
            order_id,
            item["book_id"],
            item["quantity"],
            item["is_rental"]
        )

    # Clear cart
    CartModel.clear_cart(user_id)

    # Send receipt email (best-effort)
    email_status = None
    user = UserModel.get_by_id(user_id)
    if user and user.get("email"):
        def _send_receipt():
            success, error = send_receipt_email(
                user["email"],
                user.get("username", "Customer"),
                order_id,
                receipt_items,
                total
            )
            if not success:
                print(f"[emailer] Failed to send receipt for order {order_id}: {error}")

        threading.Thread(target=_send_receipt, daemon=True).start()
        email_status = "queued"

    return jsonify({
        "message": "Order placed",
        "order_id": order_id,
        "receipt_email": email_status
    }), 200


# ============================
# Reservation Cleanup Helpers
# ============================
LAST_GLOBAL_EXPIRE_CHECK = 0
GLOBAL_EXPIRE_INTERVAL_SECONDS = 300  # run a global sweep at most every 5 minutes

def cleanup_expired_reservations(user_id=None, force=False):
    """
    Remove expired cart items, returning their reserved quantity to inventory.
    Runs for a specific user (always) and occasionally for all users to catch stale carts.
    """
    global LAST_GLOBAL_EXPIRE_CHECK

    def release(expired_rows):
        for row in expired_rows:
            BookModel.increment_quantity(row["book_id"], row["quantity"])

    # User-scoped cleanup (always)
    release(CartModel.expire_items(user_id))

    # Global sweep (throttled)
    now = time.time()
    if force or (now - LAST_GLOBAL_EXPIRE_CHECK > GLOBAL_EXPIRE_INTERVAL_SECONDS):
        release(CartModel.expire_items())
        LAST_GLOBAL_EXPIRE_CHECK = now
