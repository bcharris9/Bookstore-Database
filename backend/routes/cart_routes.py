"""Cart endpoints for adding/removing items and checkout."""

from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from services.cart_service import cart_add, cart_remove, cart_view, cart_checkout

cart_bp = Blueprint("cart", __name__)

@cart_bp.post("/add")
@jwt_required()
def add_to_cart():
    """Add or increment a cart item for the authenticated user."""
    data = request.get_json()
    book_id = data["book_id"]
    try:
        qty = int(data["quantity"])
    except (KeyError, TypeError, ValueError):
        return {"error": "Quantity must be a whole number."}, 400

    if qty <= 0:
        return {"error": "Quantity must be at least 1."}, 400

    is_rental = data["is_rental"]
    return cart_add(book_id, qty, is_rental)

@cart_bp.get("/")
@jwt_required()
def view_cart():
    """Return the current user's cart."""
    return cart_view()

@cart_bp.delete("/<int:cart_item_id>")
@jwt_required()
def delete_cart_item(cart_item_id):
    """Remove a single cart item by id."""
    return cart_remove(cart_item_id)

@cart_bp.post("/checkout")
@jwt_required()
def checkout():
    """Convert the cart to an order."""
    return cart_checkout()
