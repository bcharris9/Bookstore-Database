"""Routes restricted to manager users (orders dashboard + catalog maintenance)."""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from services.manager_service import (
    get_all_orders, 
    set_order_paid, 
    create_book, 
    update_book, 
    delete_book
)

manager_bp = Blueprint("manager", __name__)

def ensure_manager():
    """Shared guard to enforce manager claims."""
    claims = get_jwt()
    if not claims.get("is_manager"):
        return jsonify({"error": "Access denied"}), 403
    return None


# ---------------------------
#   ORDERS
# ---------------------------
@manager_bp.get("/orders")
@jwt_required()
def manager_orders():
    """Paged list of orders (optionally unpaid only)."""
    claims = get_jwt()
    if not claims.get("is_manager"):
        return jsonify({"error": "Access denied"}), 403

    page = int(request.args.get("page", 1))
    unpaid_only = request.args.get("unpaid_only", "0") == "1"
    return get_all_orders(page, unpaid_only=unpaid_only)


@manager_bp.post("/orders/<int:order_id>/paid")
@jwt_required()
def manager_toggle_paid(order_id):
    """Toggle paid flag on an order."""
    claims = get_jwt()
    if not claims.get("is_manager"):
        return jsonify({"error": "Access denied"}), 403

    is_paid = request.json.get("is_paid")
    return set_order_paid(order_id, is_paid)



# ---------------------------
#   BOOKS
# ---------------------------

@manager_bp.post("/books")
@jwt_required()
def books_create():
    """Create a new book record."""
    error = ensure_manager()
    if error: return error
    return create_book(request.json)


@manager_bp.put("/books/<int:book_id>")
@jwt_required()
def books_update(book_id):
    """Update a single book field."""
    error = ensure_manager()
    if error: return error
    data = request.json
    return update_book(book_id, data.get("field"), data.get("value"))


@manager_bp.delete("/books/<int:book_id>")
@jwt_required()
def books_delete(book_id):
    """Delete a book."""
    error = ensure_manager()
    if error: return error
    return delete_book(book_id)
