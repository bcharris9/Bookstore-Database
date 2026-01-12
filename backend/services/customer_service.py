"""Customer-facing service helpers (order history)."""

from flask import jsonify
from flask_jwt_extended import get_jwt_identity

from models.order_model import OrderModel
from models.order_item_model import OrderItemModel


def get_customer_orders():
    """
    Return ALL orders for the logged-in customer, with items grouped.
    Format matches what the frontend expects.
    """
    user_id = get_jwt_identity()

    # 1. Fetch all order headers for this user
    orders = OrderModel.get_for_user(user_id)

    if not orders:
        return jsonify({
            "orders": []
        }), 200

    order_ids = [o["order_id"] for o in orders]

    # 2. Fetch items for all these orders
    items = OrderItemModel.get_for_orders(order_ids)

    # 3. Build grouped structure
    grouped = {}

    for order in orders:
        oid = order["order_id"]
        grouped[oid] = {
            "order_id": oid,
            "order_date": str(order["order_date"]),
            "total_amount": float(order["total_amount"]),
            "is_paid": bool(order["is_paid"]),
            "items": []
        }

    for item in items:
        oid = item["order_id"]
        grouped[oid]["items"].append({
            "book_title": item["book_title"],
            "quantity": item["quantity"],
            "is_rental": bool(item["is_rental"]),
            "price": float(item["price"])
        })

    # 4. Return list of grouped orders
    return jsonify({
        "orders": list(grouped.values())
    }), 200
