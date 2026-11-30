"""Local-only South Bank panorama review using the project's bundled Pannellum."""

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from urllib.parse import urlsplit


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MEDIA = ROOT / "proofs/v3/river_ward/panoramas"
VENDOR = ROOT / "web/vendor/pannellum"
ROUTES = {
    "/": HERE / "index.html",
    "/manifest.json": MEDIA / "manifest.json",
    "/pannellum.js": VENDOR / "pannellum.js",
    "/pannellum.css": VENDOR / "pannellum.css",
}


class ReviewHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        route = urlsplit(self.path).path
        path = ROUTES.get(route)
        if re.fullmatch(r"/[0-9]{2}\.jpg", route):
            path = MEDIA / route[1:]
        if path is None or not path.is_file():
            self.send_error(404)
            return None
        self.review_file = path
        return super().send_head()

    def translate_path(self, path):
        return str(self.review_file)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=13791)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), ReviewHandler) as server:
        print(f"South Bank panorama review: http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()
