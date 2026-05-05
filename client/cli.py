"""
Interactive HTTP Client CLI — send requests without restarting.

Run from project root:   python -m client.cli
Run from client/:        python cli.py
Type 'exit' or 'quit' to stop.
"""

import json
import socket

try:
    from client.http_client import request
except ImportError:
    from http_client import request

VALID_METHODS = {"GET", "HEAD", "POST", "PUT", "DELETE"}
SEPARATOR = "-" * 50


# ---------------------------------------------------------------------------
# Display helper
# ---------------------------------------------------------------------------

def print_response(response):
    """Pretty-print an HTTPResponse object."""
    print(SEPARATOR)
    print(f"> {response.status_code} {response.status_text}")

    # Show all response headers
    for key, value in response.headers.items():
        print(f"  {key}: {value}")

    # Pretty-print body as JSON if possible, otherwise raw
    if response.body:
        try:
            parsed = json.loads(response.body)
            print(json.dumps(parsed, indent=2, ensure_ascii=False))
        except (json.JSONDecodeError, ValueError):
            print(response.body)

    print(SEPARATOR)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main():
    print("HTTP/1.1 Client CLI  (type 'exit' to quit)\n")

    while True:
        # ── 1. Method ─────────────────────────────────────────────────
        method = input("Method [GET]: ").strip().upper()
        if method in ("EXIT", "QUIT"):
            break
        if method == "":
            method = "GET"
        if method not in VALID_METHODS:
            print(f"  Invalid method '{method}'. Use: {', '.join(VALID_METHODS)}")
            continue

        # ── 2. URL ────────────────────────────────────────────────────
        url = input("URL: ").strip()
        if url.lower() in ("exit", "quit"):
            break
        while not url:
            url = input("URL (required): ").strip()
            if url.lower() in ("exit", "quit"):
                break
        if url.lower() in ("exit", "quit"):
            break

        # ── 3. Extra headers ──────────────────────────────────────────
        headers = {}
        print("Headers (Key: Value, one per line, empty to finish):")
        while True:
            line = input("  ").strip()
            if not line:
                break
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip()] = value.strip()

        # ── 4. Body ───────────────────────────────────────────────────
        body = input("Body (JSON, empty to skip): ").strip() or None

        # ── 5. Send request ───────────────────────────────────────────
        try:
            response = request(method, url, headers if headers else None, body)
            print_response(response)
        except socket.timeout:
            print(f"{SEPARATOR}\n  [!] Timeout - server did not respond in time\n{SEPARATOR}")
        except OSError as e:
            print(f"{SEPARATOR}\n  [!] Connection error: {e}\n{SEPARATOR}")
        except Exception as e:
            print(f"{SEPARATOR}\n  [!] Unexpected error: {e}\n{SEPARATOR}")

        print()   # blank line before next prompt

    print("\nGoodbye!")


if __name__ == "__main__":
    main()
