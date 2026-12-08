#!/usr/bin/env python3
"""
Minimal HTTP server for the TRACE demo page.
Serves everything under TTS_Paper_Demo_Page/ on PORT (default 7860).
"""
import os, sys
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler

PORT = int(os.environ.get("PORT", 7860))
ROOT = Path(__file__).parent


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        print(f"[server] {self.address_string()} {fmt % args}")

    def end_headers(self):
        # Allow embedding in iframes for review tools
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


def main():
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"✓ TRACE demo server running at  http://0.0.0.0:{PORT}")
    print(f"  Local URL:  http://localhost:{PORT}")
    print(f"  Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")


if __name__ == "__main__":
    main()
