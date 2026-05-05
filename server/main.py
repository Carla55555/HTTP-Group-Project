"""
Server entry point — registers all routes and starts the HTTP server.

Run:
    python server/main.py

    PORT=9000 python server/main.py   (custom port)
"""

import os
import sys

# Allow imports from the server/ directory regardless of where we run from
sys.path.insert(0, os.path.dirname(__file__))

from http_server import HttpServer
from handlers.static import handle_static
from handlers.books import (
    handle_list,
    handle_get,
    handle_create,
    handle_update,
    handle_delete,
)
from handlers.reviews import (
    handle_list_reviews,
    handle_get_review,
    handle_create_review,
    handle_delete_review,
)
from middlewares.logger import logger_middleware
from middlewares.auth import auth_middleware


def main():
    port = int(os.environ.get("PORT", "8080"))

    # Middleware chain — executed in order (logger first, then auth).
    # Logger wraps everything so it captures all requests, including 401s.
    # Auth runs second to gate access before reaching the route handler.
    middlewares = [logger_middleware, auth_middleware]

    server = HttpServer(port=port, middlewares=middlewares)

    # -- Static pages -------------------------------------------------------
    server.register("GET", "/", handle_static)
    server.register("GET", "/index.html", handle_static)

    # -- Books REST API -----------------------------------------------------
    server.register("GET",    "/books",      handle_list)
    server.register("POST",   "/books",      handle_create)
    server.register("GET",    "/books/:id",  handle_get)
    server.register("PUT",    "/books/:id",  handle_update)
    server.register("DELETE", "/books/:id",  handle_delete)

    # -- Reviews REST API (nested under books) ------------------------------
    server.register("GET",    "/books/:bookId/reviews",            handle_list_reviews)
    server.register("POST",   "/books/:bookId/reviews",            handle_create_review)
    server.register("GET",    "/books/:bookId/reviews/:reviewId",  handle_get_review)
    server.register("DELETE", "/books/:bookId/reviews/:reviewId",  handle_delete_review)

    server.listen()


if __name__ == "__main__":
    main()
