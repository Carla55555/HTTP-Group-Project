"""
HTTP/1.1 Server Library — built on raw TCP sockets + threading.

Usage:
    from http_server import HttpServer

    server = HttpServer(port=8080)
    server.register('GET', '/ping', lambda req: {'status': 200, 'body': 'pong'})
    server.listen()
"""

import socket
import threading
from router import Router
from middleware import run_middlewares

CRLF = "\r\n"

# Standard HTTP reason phrases
REASON = {
    200: "OK",
    201: "Created",
    204: "No Content",
    400: "Bad Request",
    401: "Unauthorized",
    404: "Not Found",
    405: "Method Not Allowed",
}


# ---------------------------------------------------------------------------
# Request container — passed to every handler function
# ---------------------------------------------------------------------------

class HttpRequest:
    """Holds the parsed parts of an incoming HTTP request."""

    def __init__(self, method, path, headers, body, params):
        self.method = method     # e.g. 'GET'
        self.path = path         # e.g. '/books/3'
        self.headers = headers   # dict, lowercase keys
        self.body = body         # str (decoded UTF-8), '' if empty
        self.params = params     # dict from route params, e.g. {'id': '3'}

    def __repr__(self):
        return f"HttpRequest({self.method} {self.path})"


# ---------------------------------------------------------------------------
# HttpServer
# ---------------------------------------------------------------------------

class HttpServer:
    """A simple threaded HTTP/1.1 server."""

    def __init__(self, port=8080, middlewares=None):
        self.port = port
        self.router = Router()
        self.middlewares = middlewares or []

    # -- Public API ---------------------------------------------------------

    def register(self, method, path, handler):
        """Register a handler function for a given HTTP method and path."""
        self.router.register(method, path, handler)

    def listen(self):
        """Start listening for TCP connections (blocking, runs forever)."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("0.0.0.0", self.port))
        server_sock.listen()

        print(f"Server listening on port {self.port}")

        while True:
            conn, addr = server_sock.accept()
            thread = threading.Thread(
                target=self._handle_connection,
                args=(conn, addr),
                daemon=True,
            )
            thread.start()

    # -- Connection handling ------------------------------------------------

    def _handle_connection(self, conn, addr):
        """Read one request, dispatch it, send the response, close the socket."""
        try:
            # ── 1. Read the raw request ───────────────────────────────────
            raw_request = _read_request(conn)
            if not raw_request:
                return   # client closed before sending anything

            # ── 2. Parse the request ──────────────────────────────────────
            method, path, headers, body = _parse_request(raw_request)

            # ── 3. Find the handler via the router ────────────────────────
            handler, params, error_code = self.router.match(method, path)

            request = HttpRequest(method, path, headers, body, params)

            if handler is not None:
                # Run the middleware chain with the matched handler
                response = run_middlewares(request, self.middlewares, handler)
            else:
                # No handler found — wrap the error in the chain so
                # middlewares (e.g. logger) still see the response
                error_handler = lambda req: _error_response(error_code)
                response = run_middlewares(request, self.middlewares, error_handler)

            # ── 4. Build and send the HTTP response ───────────────────────
            raw_response = _build_response(response)
            conn.sendall(raw_response)

        except Exception as e:
            # If anything goes wrong, try to send a 500 error
            try:
                err = _build_response({"status": 500, "body": f"Internal Server Error: {e}"})
                conn.sendall(err)
            except Exception:
                pass   # socket may already be broken

        finally:
            # CRITICAL: always close so the client stops waiting
            conn.close()


# ---------------------------------------------------------------------------
# Reading and parsing helpers
# ---------------------------------------------------------------------------

def _read_request(conn):
    """
    Read the full HTTP request from the socket.

    Strategy:
    1. Read in a loop until we find the blank line (\\r\\n\\r\\n) that
       marks the end of the headers.
    2. If Content-Length is present, read exactly that many more bytes
       for the body.
    3. If no Content-Length, the body is empty (typical for GET/DELETE).
    """
    data = b""

    # Step 1: read until we have the full headers
    while CRLF.encode() * 2 not in data:          # looking for \r\n\r\n
        chunk = conn.recv(4096)
        if not chunk:
            return data            # client disconnected early
        data += chunk

    # Step 2: figure out if there is a body
    header_end = data.index((CRLF * 2).encode()) + len((CRLF * 2).encode())
    header_section = data[:header_end].decode("utf-8")

    # Look for Content-Length in the headers
    content_length = 0
    for line in header_section.split(CRLF):
        if line.lower().startswith("content-length:"):
            content_length = int(line.split(":", 1)[1].strip())
            break

    # Step 3: read the remaining body bytes if needed
    total_expected = header_end + content_length
    while len(data) < total_expected:
        chunk = conn.recv(4096)
        if not chunk:
            break
        data += chunk

    return data


def _parse_request(raw):
    """
    Parse a raw HTTP request (bytes) into its components.

    Returns (method, path, headers_dict, body_str).
    """
    # Split headers from body
    header_bytes, _, body_bytes = raw.partition((CRLF * 2).encode())
    header_text = header_bytes.decode("utf-8")
    lines = header_text.split(CRLF)

    # Request line:  GET /path HTTP/1.1
    request_line = lines[0]
    parts = request_line.split(" ")
    method = parts[0]                       # e.g. 'GET'
    path = parts[1] if len(parts) > 1 else "/"

    # Parse headers into a dict with lowercase keys
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()

    body = body_bytes.decode("utf-8", errors="replace")

    return method, path, headers, body


# ---------------------------------------------------------------------------
# Response building helpers
# ---------------------------------------------------------------------------

def _build_response(response):
    """
    Turn a handler response dict into a raw HTTP/1.1 response (bytes).

    Expected dict format:
        {'status': 200, 'body': '...', 'headers': {...}}
    """
    status = response.get("status", 200)
    body = response.get("body", "")
    extra_headers = response.get("headers", {})

    reason = REASON.get(status, "Unknown")
    body_bytes = body.encode("utf-8")

    # Status line
    status_line = f"HTTP/1.1 {status} {reason}{CRLF}"

    # Default headers
    header_lines = f"Content-Length: {len(body_bytes)}{CRLF}"

    # Use Content-Type from handler if provided, otherwise default
    if "Content-Type" not in extra_headers:
        header_lines += f"Content-Type: text/plain{CRLF}"

    # Append any extra headers from the handler
    for key, value in extra_headers.items():
        header_lines += f"{key}: {value}{CRLF}"

    # Assemble:  status-line + headers + blank line + body
    raw = (status_line + header_lines + CRLF).encode("utf-8") + body_bytes
    return raw


def _error_response(error_code):
    """Build a simple error response dict for 404 or 405."""
    reason = REASON.get(error_code, "Error")
    return {"status": error_code, "body": f"{error_code} {reason}"}
