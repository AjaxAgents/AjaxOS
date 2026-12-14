"""`python -m ajaxos` starts the website.

ELI5: this is the "on" switch. It starts a web server (uvicorn) on your computer
and, unless told not to, opens your browser to the right address.
"""
from __future__ import annotations

import argparse
import threading
import webbrowser

import uvicorn

from .config import settings


def main() -> None:
    """Start AjaxOS from the command line (`python -m ajaxos`): read --host/--port/--reload, open a browser tab unless
    told not to, and run the web server."""
    parser = argparse.ArgumentParser(description="Run the AjaxOS web server.")
    parser.add_argument("--host", default=settings.host)
    parser.add_argument("--port", type=int, default=settings.port)
    parser.add_argument("--reload", action="store_true", help="restart automatically when code changes (development)")
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser window")
    args = parser.parse_args()

    url = f"http://{'127.0.0.1' if args.host in ('0.0.0.0', '::') else args.host}:{args.port}"
    print(f"\n  AjaxOS is starting at {url}\n  Press Ctrl+C to stop.\n")
    if not args.no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run("ajaxos.main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
