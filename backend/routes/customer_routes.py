"""Customer-specific endpoints."""

from flask import Blueprint
from flask_jwt_extended import jwt_required
from services.customer_service import get_customer_orders

customer_bp = Blueprint("customer", __name__)

# GET /customer/orders
@customer_bp.get("/orders")
@jwt_required()
def customer_orders():
    """List orders for the logged-in customer."""
    return get_customer_orders()
