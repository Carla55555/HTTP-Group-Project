"""
API key authentication middleware.

Reads the expected key from the API_KEY environment variable.
- If API_KEY is not set → middleware is disabled, all requests pass through.
- If API_KEY is set → the request must include header X-API-Key with
  the matching value, otherwise a 401 Unauthorized response is returned.
"""

import os


def auth_middleware(request, next_handler):
    """Check the X-API-Key header against the API_KEY env var."""

    api_key = os.environ.get("API_KEY")

    # If no API_KEY configured, skip authentication entirely
    if api_key is None:
        return next_handler(request)

    # Check the request header (headers are stored with lowercase keys)
    client_key = request.headers.get("x-api-key")

    if client_key != api_key:
        return {
            "status": 401,
            "body": '{"error":"Unauthorized"}',
            "headers": {"Content-Type": "application/json"},
        }

    return next_handler(request)
