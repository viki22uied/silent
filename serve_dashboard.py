#!/usr/bin/env python3
"""HTTP server for the ML Model Monitoring Dashboard frontend"""

import http.server
import socketserver
import os
from pathlib import Path

PORT = 8002
FRONTEND_DIR = Path(__file__).parent / "frontend"

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def end_headers(self):
        # Disable caching for development
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        self.send_header('Expires', '0')
        # CORS headers
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

if __name__ == "__main__":
    os.chdir(FRONTEND_DIR)
    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        print(f"[START] Dashboard server running at http://localhost:{PORT}")
        print(f"[INFO] Serving from: {FRONTEND_DIR}")
        print(f"[INFO] Open: http://localhost:{PORT}/dashboard.html")
        print("Press Ctrl+C to stop")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[OK] Server stopped")

