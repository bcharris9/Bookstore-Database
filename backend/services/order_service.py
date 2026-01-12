"""Service for placing orders directly from provided items payload."""

from flask import jsonify
from flask_jwt_extended import get_jwt_identity
from models.order_model import OrderModel
from models.order_item_model import OrderItemModel
from models.book_model import BookModel
from models.user_model import UserModel
from utils.emailer import send_receipt_email

def create_order(data):
    """Persist an order from the request payload and email a receipt."""
    user_id = get_jwt_identity()
    items = data.get("items", [])

    if not items:
        return jsonify({"error": "Cart is empty"}), 400

    # Calculate total
    total = 0
    receipt_items = []
    for item in items:
        book = BookModel.get_by_id(item["book_id"])
        price = book["price_rent"] if item["is_rental"] else book["price_buy"]
        total += price * item["quantity"]
        receipt_items.append({
            "book_title": book["book_title"],
            "quantity": item["quantity"],
            "price": price,
            "is_rental": item["is_rental"]
        })

    # Create order
    order_id = OrderModel.create(user_id, total)

    # Create items
    for item in items:
        OrderItemModel.add_item(
            order_id,
            item["book_id"],
            item["quantity"],
            item["is_rental"]
        )

    # Send receipt email (best-effort)
    email_status = None
    user = UserModel.get_by_id(user_id)
    if user and user.get("email"):
        success, error = send_receipt_email(
            user["email"],
            user.get("username", "Customer"),
            order_id,
            receipt_items,
            total
        )
        email_status = "sent" if success else f"failed: {error}"

    return jsonify({"order_id": order_id, "receipt_email": email_status}), 201
