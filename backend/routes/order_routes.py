"""Order placement endpoints."""

from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from services.order_service import create_order

order_bp = Blueprint("orders", __name__)

@order_bp.post("/place")
@jwt_required()
def place_order():
    """Create an order from cart payload."""
    return create_order(request.json)
