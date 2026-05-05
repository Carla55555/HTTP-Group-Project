"""
Reviews handler — in-memory CRUD for the Review resource.

A review has: id (int), bookId (int), reviewer (str), rating (int 1-5), comment (str)
Reviews are nested under books: /books/:bookId/reviews
Data is stored in memory and resets when the server restarts.
"""

import json
from handlers.books import _books

# In-memory storage: {bookId: {reviewId: review_dict}}
_reviews = {}
_next_ids = {}   # per-book auto-increment: {bookId: next_id}


# ---------------------------------------------------------------------------
# Storage helpers (same pattern as books.py)
# ---------------------------------------------------------------------------

def _parse_body(request):
    """Parse the request body as JSON. Returns dict or None."""
    if not request.body or not request.body.strip():
        return None
    try:
        return json.loads(request.body)
    except json.JSONDecodeError:
        return None


def _json_response(status, data):
    """Build a JSON response dict."""
    return {
        "status": status,
        "body": json.dumps(data, ensure_ascii=False),
        "headers": {"Content-Type": "application/json"},
    }


def _book_exists(book_id):
    """Check if the parent book exists."""
    return book_id in _books


# ---------------------------------------------------------------------------
# Handler functions
# ---------------------------------------------------------------------------

def handle_list_reviews(request):
    """GET /books/:bookId/reviews — return all reviews for a book."""
    book_id = int(request.params["bookId"])

    if not _book_exists(book_id):
        return _json_response(404, {"error": "Book not found"})

    book_reviews = _reviews.get(book_id, {})
    return _json_response(200, list(book_reviews.values()))


def handle_create_review(request):
    """POST /books/:bookId/reviews — create a review for a book."""
    book_id = int(request.params["bookId"])

    if not _book_exists(book_id):
        return _json_response(404, {"error": "Book not found"})

    data = _parse_body(request)
    if data is None:
        return _json_response(400, {"error": "Invalid or missing JSON body"})

    # Initialise storage for this book if first review
    if book_id not in _reviews:
        _reviews[book_id] = {}
        _next_ids[book_id] = 1

    review_id = _next_ids[book_id]
    review = {
        "id": review_id,
        "bookId": book_id,
        "reviewer": data.get("reviewer", ""),
        "rating": data.get("rating", 0),
        "comment": data.get("comment", ""),
    }
    _reviews[book_id][review_id] = review
    _next_ids[book_id] += 1

    return _json_response(201, review)


def handle_get_review(request):
    """GET /books/:bookId/reviews/:reviewId — return a single review."""
    book_id = int(request.params["bookId"])
    review_id = int(request.params["reviewId"])

    if not _book_exists(book_id):
        return _json_response(404, {"error": "Book not found"})

    book_reviews = _reviews.get(book_id, {})
    if review_id not in book_reviews:
        return _json_response(404, {"error": "Review not found"})

    return _json_response(200, book_reviews[review_id])


def handle_delete_review(request):
    """DELETE /books/:bookId/reviews/:reviewId — delete a review."""
    book_id = int(request.params["bookId"])
    review_id = int(request.params["reviewId"])

    if not _book_exists(book_id):
        return _json_response(404, {"error": "Book not found"})

    book_reviews = _reviews.get(book_id, {})
    if review_id not in book_reviews:
        return _json_response(404, {"error": "Review not found"})

    del _reviews[book_id][review_id]
    return {"status": 204, "body": "", "headers": {"Content-Type": "application/json"}}
