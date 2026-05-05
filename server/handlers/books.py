"""
Books handler — in-memory CRUD for the Book resource.

A book has: id (int), title (str), author (str), year (int)
Data is stored in memory and resets when the server restarts.
"""

import json

# In-memory storage: {id: book_dict}
_books = {}
_next_id = 1  # auto-increment counter


# ---------------------------------------------------------------------------
# Storage helpers
# ---------------------------------------------------------------------------

def _parse_body(request):
    """
    Parse the request body as JSON.
    Returns the parsed dict, or None if body is missing or invalid.
    """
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


# ---------------------------------------------------------------------------
# Handler functions — one per endpoint
# ---------------------------------------------------------------------------

def handle_list(request):
    """GET /books — return all books as a JSON array."""
    return _json_response(200, list(_books.values()))


def handle_get(request):
    """GET /books/:id — return a single book or 404."""
    book_id = int(request.params["id"])
    if book_id not in _books:
        return _json_response(404, {"error": "Book not found"})
    return _json_response(200, _books[book_id])


def handle_create(request):
    """POST /books — create a new book from JSON body, return 201."""
    global _next_id

    data = _parse_body(request)
    if data is None:
        return _json_response(400, {"error": "Invalid or missing JSON body"})

    book = {
        "id": _next_id,
        "title": data.get("title", ""),
        "author": data.get("author", ""),
        "year": data.get("year", None),
    }
    _books[_next_id] = book
    _next_id += 1

    return _json_response(201, book)


def handle_update(request):
    """PUT /books/:id — update an existing book or 404."""
    book_id = int(request.params["id"])
    if book_id not in _books:
        return _json_response(404, {"error": "Book not found"})

    data = _parse_body(request)
    if data is None:
        return _json_response(400, {"error": "Invalid or missing JSON body"})

    book = _books[book_id]
    book["title"] = data.get("title", book["title"])
    book["author"] = data.get("author", book["author"])
    book["year"] = data.get("year", book["year"])

    return _json_response(200, book)


def handle_delete(request):
    """DELETE /books/:id — delete a book or 404."""
    book_id = int(request.params["id"])
    if book_id not in _books:
        return _json_response(404, {"error": "Book not found"})

    del _books[book_id]
    # 204 No Content — body must be empty
    return {"status": 204, "body": "", "headers": {"Content-Type": "application/json"}}
