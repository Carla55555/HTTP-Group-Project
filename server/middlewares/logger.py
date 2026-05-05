"""
Logger middleware — logs every request to server.log and stdout.

Log format:
    [2026-04-20 14:32:01] GET /books → 200 (12ms)
"""

import datetime
import time


def logger_middleware(request, next_handler):
    """Log the request method, path, status code, and response time."""

    start = time.time()
    response = next_handler(request)
    elapsed_ms = (time.time() - start) * 1000

    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = response.get("status", 200)
    line = f"[{timestamp}] {request.method} {request.path} --> {status} ({elapsed_ms:.0f}ms)"

    # Print to stdout
    print(line)

    # Append to log file
    with open("server.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")

    return response
