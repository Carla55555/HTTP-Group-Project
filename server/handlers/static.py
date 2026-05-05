"""
Static file handler — serves files from the /static directory.
"""

import os

# Path to the static folder, relative to the project root
STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "static")
STATIC_DIR = os.path.abspath(STATIC_DIR)

def handle_static(request):
    """
    Serve a static file based on the request path.

    GET /           → serves static/index.html
    GET /index.html → serves static/index.html
    """
    print(f"Looking for files in: {STATIC_DIR}")  # debug temporal
    # Determine which file to serve
    path = request.path.strip("/")
    if path == "" or path == "index.html":
        filename = "index.html"
    else:
        filename = path

    filepath = os.path.join(STATIC_DIR, filename)
    filepath = os.path.normpath(filepath)  # prevent path traversal

    # Make sure the resolved path is still inside STATIC_DIR
    if not filepath.startswith(os.path.normpath(STATIC_DIR)):
        return {"status": 403, "body": "403 Forbidden"}

    if not os.path.isfile(filepath):
        return {"status": 404, "body": "404 Not Found"}

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    return {
        "status": 200,
        "body": content,
        "headers": {"Content-Type": "text/html; charset=utf-8"},
    }
