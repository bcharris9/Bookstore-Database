"""Book catalog routes (list/search)."""

from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from services.book_service import get_books

book_bp = Blueprint("books", __name__)

# -------------------------------------
# GET /books   -> paginated list (optional search via q)
# -------------------------------------
@book_bp.get("/")
@jwt_required()
def list_paginated_books():
    """Return a page of books; requires authentication."""
    try:
        keyword = request.args.get("q") or None
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 20))
        return get_books(page, per_page, keyword)
    except Exception as e:
        return {"error": str(e)}, 400


# -------------------------------------
# GET /books/search -> paginated search (delegates to list)
# -------------------------------------
@book_bp.get("/search")
@jwt_required()
def search_paginated_books():
    """Search the catalog with pagination."""
    try:
        keyword = request.args.get("q", "")
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 20))
        return get_books(page, per_page, keyword)
    except Exception as e:
        return {"error": str(e)}, 400
