# Local dev server that never lets the browser cache (so edits show on refresh).
# Usage: python3 tools/serve.py [port]   (serves the project folder)
import http.server, os, sys
from functools import partial

class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("Expires", "0")
        super().end_headers()

port = int(sys.argv[1]) if len(sys.argv) > 1 else 5180
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
http.server.ThreadingHTTPServer(("", port), partial(NoCache, directory=root)).serve_forever()
