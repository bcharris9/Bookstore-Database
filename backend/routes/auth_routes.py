"""Auth endpoints for registration and login."""

from flask import Blueprint, request, jsonify
from services.auth_service import login_user, register_user
from flask_jwt_extended import verify_jwt_in_request, get_jwt

auth_bp = Blueprint("auth", __name__)

@auth_bp.post("/register")
def register():
    """Create a user account (manager creation requires manager token)."""
    data = request.json or {}
    is_manager_requested = bool(data.get("is_manager"))
    auth_header_present = bool(request.headers.get("Authorization"))

    try:
        # Allow anonymous registration, but validate any provided tokens.
        verify_jwt_in_request(optional=True)
        jwt_claims = get_jwt() if auth_header_present else None
    except Exception:
        return jsonify({"error": "Invalid or expired authorization token"}), 401

    can_create_manager = bool(jwt_claims.get("is_manager")) if jwt_claims else False
    if is_manager_requested and not can_create_manager:
        return jsonify({"error": "Manager authorization required"}), 403

    payload = dict(data)
    payload["is_manager"] = is_manager_requested and can_create_manager
    return register_user(payload)

@auth_bp.post("/login")
def login():
    """Authenticate and return a JWT."""
    data = request.json
    return login_user(data)
