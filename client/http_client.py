"""
HTTP/1.1 Client Library — built on raw TCP sockets.

Usage:
    from http_client import request

    response = request('GET', 'http://example.com/')
    print(response.status_code)   # 200
    print(response.body[:200])    # first 200 chars of the HTML
"""

import os
import socket
from urllib.parse import urlparse


# ---------------------------------------------------------------------------
# Response container — a simple object to hold the parsed HTTP response
# ---------------------------------------------------------------------------

class HTTPResponse:
    """Stores the parsed parts of an HTTP response."""

    def __init__(self, status_code, status_text, headers, body):
        self.status_code = status_code   # e.g. 200
        self.status_text = status_text   # e.g. "OK"
        self.headers = headers           # dict with lowercase keys
        self.body = body                 # response body as a string

    def __repr__(self):
        return f"HTTPResponse(status={self.status_code} {self.status_text})"


# ---------------------------------------------------------------------------
# URL parsing helper
# ---------------------------------------------------------------------------

def parse_url(url):
    """
    Break a URL like 'http://example.com:8080/path' into its parts.

    Returns (host, port, path).
    - port defaults to 80 when not specified.
    - path defaults to '/' when empty.
    """
    parsed = urlparse(url)
    host = parsed.hostname                       # e.g. "example.com"
    port = parsed.port if parsed.port else 80    # default HTTP port
    path = parsed.path if parsed.path else "/"   # at least the root
    if parsed.query:
        path += "?" + parsed.query               # preserve ?key=val&...
    return host, port, path


# ---------------------------------------------------------------------------
# Chunked transfer encoding decoder
# ---------------------------------------------------------------------------

def decode_chunked(data):
    """
    Decode a body that uses HTTP chunked transfer encoding.

    Format of chunked data:
        <chunk-size-in-hex>\r\n
        <chunk-data>\r\n
        ...
        0\r\n
        \r\n
    """
    decoded = b""
    while data:
        # Find the end of the chunk-size line
        crlf_pos = data.find(b"\r\n")
        if crlf_pos == -1:
            break

        # The chunk size is a hex number (e.g. "1a3f")
        size_hex = data[:crlf_pos].decode("utf-8").strip()
        chunk_size = int(size_hex, 16)

        # A chunk size of 0 signals the end of the body
        if chunk_size == 0:
            break

        # Extract exactly chunk_size bytes after the \r\n
        chunk_start = crlf_pos + 2              # skip past \r\n
        chunk_end = chunk_start + chunk_size
        decoded += data[chunk_start:chunk_end]

        # Move past the chunk data and its trailing \r\n
        data = data[chunk_end + 2:]

    return decoded


# ---------------------------------------------------------------------------
# Core request function
# ---------------------------------------------------------------------------

def request(method, url, headers=None, body=None):
    """
    Send an HTTP/1.1 request and return the parsed response.

    Parameters
    ----------
    method  : str   — HTTP method (GET, POST, PUT, DELETE, HEAD …)
    url     : str   — full URL, e.g. "http://example.com/path"
    headers : dict  — extra headers to include (optional)
    body    : str   — request body (optional, typically for POST/PUT)

    Returns
    -------
    HTTPResponse with status_code, status_text, headers, body.
    """

    # ── 1. Parse the URL ─────────────────────────────────────────────────
    host, port, path = parse_url(url)

    # ── 2. Build the request line ─────────────────────────────────────────
    #    Format:  METHOD /path HTTP/1.1\r\n
    request_line = f"{method} {path} HTTP/1.1\r\n"

    # ── 3. Build the mandatory headers ────────────────────────────────────
    #    Host is required by HTTP/1.1.
    #    Connection: close tells the server to shut down the socket after
    #    responding, which makes reading the full response straightforward.
    header_lines = f"Host: {host}\r\n"
    header_lines += "Connection: close\r\n"

    # Include content headers only when there is a body.
    # We encode the body to bytes first so Content-Length reflects the
    # actual byte count, not the Python string length (important for UTF-8).
    body_bytes = None
    if body is not None:
        body_bytes = body.encode("utf-8")
        header_lines += f"Content-Length: {len(body_bytes)}\r\n"
        header_lines += "Content-Type: application/json\r\n"

    # ── 4. Append any extra headers supplied by the caller ────────────────
    if headers:
        for key, value in headers.items():
            header_lines += f"{key}: {value}\r\n"

    # ── 4b. Auto-inject API key from environment if set ───────────────────
    api_key = os.environ.get("API_KEY")
    if api_key and not (headers and "X-API-Key" in headers):
        header_lines += f"X-API-Key: {api_key}\r\n"

    # ── 5. Assemble the full raw request ──────────────────────────────────
    #    An HTTP message is:  request-line + headers + blank line + [body]
    raw_request = (request_line + header_lines + "\r\n").encode("utf-8")
    if body_bytes is not None:
        raw_request += body_bytes

    # ── 6. Open a TCP socket and send the request ─────────────────────────
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(10)                           # avoid hanging forever
    sock.connect((host, port))
    sock.sendall(raw_request)

    # ── 7. Read the full response ─────────────────────────────────────────
    #    Because we sent "Connection: close", the server will close the
    #    socket once it has finished sending.  We read in 4 KiB chunks
    #    until recv() returns an empty bytes object (= connection closed).
    raw_response = b""
    while True:
        chunk = sock.recv(4096)
        if not chunk:
            break
        raw_response += chunk

    sock.close()

    # ── 8. Split response into head and body ──────────────────────────────
    #    The blank line  \r\n\r\n  separates headers from body.
    header_part, _, body_part = raw_response.partition(b"\r\n\r\n")

    # ── 9. Parse the status line ──────────────────────────────────────────
    #    First line looks like:  HTTP/1.1 200 OK
    header_lines_list = header_part.decode("utf-8").split("\r\n")
    status_line = header_lines_list[0]

    # Split into at most 3 pieces: version, code, and the rest (reason text)
    parts = status_line.split(" ", 2)
    status_code = int(parts[1])
    status_text = parts[2] if len(parts) > 2 else ""

    # ── 10. Parse the response headers ────────────────────────────────────
    #     Each header is "Key: Value".  We store keys in lowercase so
    #     look-ups are case-insensitive (HTTP headers are case-insensitive).
    response_headers = {}
    for line in header_lines_list[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            response_headers[key.strip().lower()] = value.strip()

    # ── 11. Decode the body ───────────────────────────────────────────────
    #    If the server used chunked transfer encoding, decode the chunks
    #    first so the body contains only the actual content.
    if response_headers.get("transfer-encoding", "").lower() == "chunked":
        body_part = decode_chunked(body_part)

    response_body = body_part.decode("utf-8", errors="replace")

    return HTTPResponse(status_code, status_text, response_headers, response_body)


# ---------------------------------------------------------------------------
# Quick manual tests — run this file directly: python http_client.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("TEST 1: GET http://example.com")
    print("=" * 60)
    r1 = request("GET", "http://example.com")
    print(f"Status : {r1.status_code} {r1.status_text}")
    print(f"Body   : {r1.body[:200]}…\n")

    print("=" * 60)
    print("TEST 2: GET http://httpbin.org/get")
    print("=" * 60)
    r2 = request("GET", "http://httpbin.org/get")
    print(f"Status : {r2.status_code} {r2.status_text}")
    print(f"Body   : {r2.body[:300]}…\n")

    print("=" * 60)
    print("TEST 3: POST http://httpbin.org/post")
    print("=" * 60)
    r3 = request("POST", "http://httpbin.org/post", {}, '{"name": "test"}')
    print(f"Status : {r3.status_code} {r3.status_text}")
    print(f"Body   : {r3.body[:300]}…\n")
