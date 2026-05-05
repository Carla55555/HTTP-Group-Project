"""
Tests for error cases — 404, 405, and 400.

These tests are independent of each other and of the books CRUD tests.
"""

import json
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "client")))

from http_client import request

BASE = "http://localhost:9999"


def test_404_unknown_path():
    """GET /nonexistent returns 404 Not Found."""
    r = request("GET", f"{BASE}/nonexistent")

    assert r.status_code == 404


def test_405_wrong_method():
    """PATCH /books returns 405 Method Not Allowed (no PATCH route registered)."""
    r = request("PATCH", f"{BASE}/books")

    assert r.status_code == 405


def test_400_invalid_json():
    """POST /books with a non-JSON body returns 400 Bad Request."""
    r = request("POST", f"{BASE}/books", body="not json")

    assert r.status_code == 400
    data = json.loads(r.body)
    assert "error" in data
