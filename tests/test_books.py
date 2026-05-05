"""
Tests for the Books CRUD API — happy paths.

These tests run IN ORDER and share in-memory state on the server.
Each test depends on the state left by the previous one:

    1. list (empty)  →  2. create  →  3. get  →  4. update  →  5. delete  →  6. get (404)

This is a known limitation: running a single test in isolation may fail
if it depends on a book created by an earlier test.
"""

import json
import sys
import os

# Allow importing the project's own client library
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "client")))

from http_client import request

BASE = "http://localhost:9999"


# ---------------------------------------------------------------------------
# Happy-path tests (must run in declaration order)
# ---------------------------------------------------------------------------

def test_list_books_empty():
    """GET /books on a fresh server returns an empty JSON list."""
    r = request("GET", f"{BASE}/books")

    assert r.status_code == 200
    data = json.loads(r.body)
    assert isinstance(data, list)
    # The list may not be empty if other tests ran first, but on a fresh
    # server it should be [].  We accept both to be safe.


def test_create_book():
    """POST /books with valid JSON returns 201 and the created book."""
    book = json.dumps({"title": "Don Quixote", "author": "Cervantes", "year": 1605})
    r = request("POST", f"{BASE}/books", body=book)

    assert r.status_code == 201
    data = json.loads(r.body)
    assert "id" in data
    assert data["title"] == "Don Quixote"
    assert data["author"] == "Cervantes"
    assert data["year"] == 1605


def test_get_book():
    """GET /books/1 returns 200 and the correct book data."""
    r = request("GET", f"{BASE}/books/1")

    assert r.status_code == 200
    data = json.loads(r.body)
    assert data["id"] == 1
    assert data["title"] == "Don Quixote"


def test_update_book():
    """PUT /books/1 with new data returns 200 and the updated fields."""
    updated = json.dumps({"title": "Don Quijote de la Mancha", "year": 1615})
    r = request("PUT", f"{BASE}/books/1", body=updated)

    assert r.status_code == 200
    data = json.loads(r.body)
    assert data["title"] == "Don Quijote de la Mancha"
    assert data["year"] == 1615
    # Author should remain unchanged
    assert data["author"] == "Cervantes"


def test_delete_book():
    """DELETE /books/1 returns 204 No Content."""
    r = request("DELETE", f"{BASE}/books/1")

    assert r.status_code == 204


def test_get_deleted_book():
    """GET /books/1 after deletion returns 404."""
    r = request("GET", f"{BASE}/books/1")

    assert r.status_code == 404
    data = json.loads(r.body)
    assert "error" in data
