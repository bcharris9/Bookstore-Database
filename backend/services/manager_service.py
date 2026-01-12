"""Manager-facing business logic (orders view + catalog management)."""

from flask import jsonify
from models.order_model import OrderModel
from models.order_item_model import OrderItemModel
from models.book_model import BookModel

# ------------------------------
#   ORDERS
# ------------------------------

def get_all_orders(page, unpaid_only=False, per_page=20):
    """Return a page of orders with items, optionally filtering unpaid."""
    # fetch only the visible page of order headers
    paged_headers = OrderModel.get_paged(page, per_page, unpaid_only)
    if not paged_headers:
        return jsonify({
            "orders": [],
            "page": page,
            "per_page": per_page,
            "total_orders": 0,
            "total_pages": 0
        }), 200

    # extract IDs of this page’s orders
    order_ids = [row["order_id"] for row in paged_headers]

    # get items for all orders on this page
    items = OrderItemModel.get_for_orders(order_ids)

    # group items by order
    grouped = {}
    for header in paged_headers:
        oid = header["order_id"]
        grouped[oid] = {
            "order_id": oid,
            "customer": header["customer"],
            "order_date": str(header["order_date"]),
            "total_amount": float(header["total_amount"]),
            "is_paid": bool(header["is_paid"]),
            "items": []
        }

    for item in items:
        grouped[item["order_id"]]["items"].append(item)

    total_orders = OrderModel.count_all(unpaid_only)
    total_pages = (total_orders + per_page - 1) // per_page

    return jsonify({
        "orders": list(grouped.values()),
        "page": page,
        "per_page": per_page,
        "total_orders": total_orders,
        "total_pages": total_pages
    }), 200

def set_order_paid(order_id, is_paid):
    """Update an order's paid status."""
    OrderModel.update_paid(order_id, is_paid)
    return jsonify({"message": "Updated", "order_id": order_id, "is_paid": bool(is_paid)})

# ------------------------------
#   BOOKS
# ------------------------------

def create_book(data):
    """Validate and create a new book record."""
    required = ["title", "author", "price_buy", "price_rent", "quantity"]
    if not all(f in data for f in required):
        return jsonify({"error": "Missing fields"}), 400

    # Basic value validation to avoid DB constraint errors
    try:
        price_buy = float(data["price_buy"])
        price_rent = float(data["price_rent"])
        quantity = int(data["quantity"])
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid field values"}), 400

    if price_buy < 0 or price_rent < 0 or quantity < 0:
        return jsonify({"error": "Invalid field values"}), 400
    
    BookModel.create(
        data["title"], data["author"],
        price_buy, price_rent, quantity
    )
    return jsonify({"message": "Book created"}), 201

def update_book(book_id, field, value):
    """Update a single book field after validating the allowed columns."""
    if field not in ["book_title", "author", "price_buy", "price_rent", "quantity_available"]:
        return jsonify({"error": "Invalid field"}), 400
    
    BookModel.update_field(book_id, field, value)
    return jsonify({"message": "Updated"}), 200

def delete_book(book_id):
    """Delete a book by id."""
    BookModel.delete(book_id)
    return jsonify({"message": "Deleted"}), 200
