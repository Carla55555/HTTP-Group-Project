"""
Router — matches incoming HTTP requests to registered handler functions.

Supports exact paths ('/books') and parameterized paths ('/books/:id').
Routes are checked in registration order: register exact routes first.
"""


class Router:
    """Stores routes and finds the right handler for a given method + path."""

    def __init__(self):
        self.routes = []   # list of (method, path_pattern, handler)

    def register(self, method, path, handler):
        """Add a new route. method and path are strings, handler is a callable."""
        self.routes.append((method, path, handler))

    # -----------------------------------------------------------------------
    # Route matching
    # -----------------------------------------------------------------------

    def match(self, method, path):
        """
        Find a handler for the given method and path.

        Returns a tuple of three values:
            (handler, params_dict, error_code)

        Possible outcomes:
            - Match found          → (handler, {'id': '3'},  None)
            - Path matched but
              wrong method         → (None,    {},           405)
            - No path matched      → (None,    {},           404)
        """
        path_matched = False

        for route_method, pattern, handler in self.routes:
            params = _match_path(pattern, path)
            if params is not None:
                # The path pattern matches this route
                path_matched = True
                if route_method == method:
                    return (handler, params, None)

        # If we found a matching path but never the right method → 405
        if path_matched:
            return (None, {}, 405)

        # Nothing matched at all → 404
        return (None, {}, 404)


# ---------------------------------------------------------------------------
# Path matching helper (module-level, keeps the class lean)
# ---------------------------------------------------------------------------

def _match_path(pattern, path):
    """
    Check if 'path' matches 'pattern'.  Returns a dict of extracted
    parameters on success, or None on failure.

    Examples:
        _match_path('/books',      '/books')           → {}
        _match_path('/books/:id',  '/books/3')         → {'id': '3'}
        _match_path('/books/:id',  '/books/3/reviews') → None
    """
    pattern_parts = pattern.strip("/").split("/")
    path_parts = path.strip("/").split("/")

    # Different number of segments → no match
    if len(pattern_parts) != len(path_parts):
        return None

    params = {}
    for pat, val in zip(pattern_parts, path_parts):
        if pat.startswith(":"):
            # This is a parameter segment like :id
            params[pat[1:]] = val
        elif pat != val:
            # Literal segment that doesn't match
            return None

    return params
