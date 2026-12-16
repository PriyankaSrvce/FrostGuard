"""Serve frontend/ on http://127.0.0.1:3000 (same as the README's inline command; /assets/* is mapped to /* as on Vercel)."""
import http.server, os, sys
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1] / 'frontend')
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path.startswith('/assets/'):
            path = '/' + path[len('/assets/'):]
        return super().translate_path(path)
    def log_message(self, *a):
        pass
port = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
http.server.ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
