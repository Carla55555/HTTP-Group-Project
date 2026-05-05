"""
Pytest fixtures — starts the real HTTP server in a background thread.

The server runs once per test session on port 9999 and is shared across
all tests.  The daemon thread dies automatically when pytest exits.

IMPORTANT: API_KEY is removed from the environment so the auth middleware
does not block test requests.
"""

import os
import sys
import time
import threading

import pytest

# Allow imports from the server/ directory
SERVER_DIR = os.path.join(os.path.dirname(__file__), "..", "server")
sys.path.insert(0, os.path.abspath(SERVER_DIR))

# Also allow imports from the client/ directory
CLIENT_DIR = os.path.join(os.path.dirname(__file__), "..", "client")
sys.path.insert(0, os.path.abspath(CLIENT_DIR))


@pytest.fixture(scope="session", autouse=True)
def start_server():
    """
    Start the HTTP server on port 9999 in a daemon thread.

    Registers all routes (books, reviews, static) exactly like main.py
    but without the auth middleware so tests can run freely.
    """
    # Make sure API_KEY is not set — otherwise the auth middleware blocks
    os.environ.pop("API_KEY", None)

    from http_server import HttpServer
    from handlers.static import handle_static
    from handlers.books import handle_list, handle_get, handle_create, handle_update, handle_delete
    from handlers.reviews import (
        handle_list_reviews,
        handle_get_review,
        handle_create_review,
        handle_delete_review,
    )
    from middlewares.logger import logger_middleware

    server = HttpServer(port=9999, middlewares=[logger_middleware])

    # -- Static pages -------------------------------------------------------
    server.register("GET", "/", handle_static)
    server.register("GET", "/index.html", handle_static)

    # -- Books REST API -----------------------------------------------------
    server.register("GET",    "/books",      handle_list)
    server.register("POST",   "/books",      handle_create)
    server.register("GET",    "/books/:id",  handle_get)
    server.register("PUT",    "/books/:id",  handle_update)
    server.register("DELETE", "/books/:id",  handle_delete)

    # -- Reviews REST API ---------------------------------------------------
    server.register("GET",    "/books/:bookId/reviews",            handle_list_reviews)
    server.register("POST",   "/books/:bookId/reviews",            handle_create_review)
    server.register("GET",    "/books/:bookId/reviews/:reviewId",  handle_get_review)
    server.register("DELETE", "/books/:bookId/reviews/:reviewId",  handle_delete_review)

    thread = threading.Thread(target=server.listen, daemon=True)
    thread.start()

    # Give the socket time to bind before tests start
    time.sleep(0.3)

    yield  # ← tests run here; daemon thread dies when pytest exits
