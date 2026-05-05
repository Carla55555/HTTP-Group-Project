"""
Middleware chain runner.

A middleware is a function with signature:
    middleware(request, next_handler) → response_dict

It can inspect/modify the request, call next_handler(request) to continue
the chain, or return a response directly to short-circuit.

The run_middlewares function builds a nested chain so that:
    middleware[0] wraps middleware[1] wraps ... wraps final_handler

Approach: we iterate the middleware list in reverse order, wrapping each
middleware around the previous "next" function.  This builds the chain
from the inside out, so middleware[0] runs first and final_handler runs last.
"""


def run_middlewares(request, middlewares, final_handler):
    """
    Execute the middleware chain and return the final response dict.

    Parameters
    ----------
    request       : HttpRequest — the parsed incoming request
    middlewares   : list        — ordered list of middleware functions
    final_handler : callable    — the route handler to call at the end

    Returns
    -------
    dict — the response dictionary (status, body, headers, …)
    """

    # Start with the actual route handler as the innermost function
    next_handler = final_handler

    # Wrap each middleware around the current next_handler, from last to first.
    # After this loop, next_handler points to middleware[0], which will call
    # middleware[1], which will call ... which will call final_handler.
    for mw in reversed(middlewares):
        # Capture 'mw' and 'next_handler' in a closure via default args
        def make_handler(middleware, inner):
            def handler(req):
                return middleware(req, inner)
            return handler

        next_handler = make_handler(mw, next_handler)

    # Kick off the chain
    return next_handler(request)
