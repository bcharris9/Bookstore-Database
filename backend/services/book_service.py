"""Business logic for retrieving books and search results."""

from flask import jsonify
from models.book_model import BookModel

def get_books(page, per_page=20, keyword=None):
    """Return paginated books (optionally filtered by keyword) with metadata."""

    if keyword:
        books = BookModel.search_paged(keyword, page, per_page)
        total = BookModel.count_search(keyword)
    else:
        books = BookModel.get_paged(page, per_page)
        total = BookModel.count_all()

    if not books:
        return jsonify({
            "books": [],
            "page": page,
            "per_page": per_page,
            "total_books": 0,
            "total_pages": 0
        }), 200

    total_pages = (total + per_page - 1) // per_page

    return jsonify({
        "books": books,
        "page": page,
        "per_page": per_page,
        "total_books": total,
        "total_pages": total_pages
    }), 200
