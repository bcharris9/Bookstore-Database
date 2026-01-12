"""Auth service functions for registration and login logic."""

from flask import jsonify
from models.user_model import UserModel
from utils.security import hash_password, verify_password
from flask_jwt_extended import create_access_token
from email_validator import validate_email, EmailNotValidError
from pymysql.err import IntegrityError


def register_user(data):
    """Validate input, create a user, and return an API response tuple."""
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    is_manager = bool(data.get("is_manager", False))

    # -------------------------------
    # Validate required fields
    # -------------------------------
    if not username or not email or not password:
        return jsonify({"error": "Missing fields"}), 400

    # -------------------------------
    # Validate email format
    # -------------------------------
    try:
        # Allow special-use domains in non-production/test scenarios.
        email = validate_email(email, test_environment=True).email
    except EmailNotValidError:
        return jsonify({"error": "Invalid email format"}), 400

    # -------------------------------
    # Create user
    # -------------------------------
    pw_hash = hash_password(password)
    try:
        # Rely on DB unique indexes for fast duplicate detection
        UserModel.create(username, email, pw_hash, is_manager)
    except IntegrityError as exc:
        # Map duplicate key errors back to user-friendly 409s
        msg = str(exc).lower()
        if "username" in msg:
            return jsonify({"error": "Username already exists"}), 409
        if "email" in msg:
            return jsonify({"error": "Email already registered"}), 409
        raise

    return jsonify({"message": "User registered"}), 201


def login_user(data):
    """Authenticate a user and issue a JWT with manager claims."""
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Missing username or password"}), 400

    # -------------------------------
    # Fetch user
    # -------------------------------
    user = UserModel.get_by_username(username)
    if not user:
        return jsonify({"error": "User not found"}), 404

    # -------------------------------
    # Verify password using bcrypt
    # -------------------------------
    if not verify_password(password, user["password_hash"]):
        return jsonify({"error": "Invalid password"}), 401

    # -------------------------------
    # Create JWT token
    # Identity must ALWAYS be a string
    # -------------------------------
    access_token = create_access_token(
        identity=str(user["user_id"]),
        additional_claims={"is_manager": bool(user["is_manager"])}
    )

    # -------------------------------
    # Successful Response
    # -------------------------------
    return jsonify({
        "message": "Login successful",
        "access_token": access_token,
        "user": {
            "user_id": user["user_id"],
            "username": user["username"],
            "email": user["email"],
            "is_manager": bool(user["is_manager"])
        }
    }), 200
