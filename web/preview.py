"""Preview only the local atlas on loopback. Support seeking in all thirteen movies."""
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
from pathlib import Path
import re
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / "tour.js").exists() else HERE.parent / "docs"
FILES = {"index.html", "atlas.css", "atlas.js", "tour.js", "NOTICE.txt", "web-licenses.txt",
         "zero.mp4", "zero.jpg", "screen/zero.webp", "screen/zero-loop.mp4", "zero.vtt", "zero.en.vtt", "zero.th.vtt",
         "mx.mp4", "mx.jpg", "screen/mx.webp", "screen/mx-loop.mp4", "mx.vtt", "mx.en.vtt", "mx.es.vtt",
         "satara.mp4", "satara.jpg", "screen/satara.webp", "screen/satara-loop.mp4", "satara.vtt", "satara.en.vtt",
         "boracay.mp4", "boracay.jpg", "screen/boracay.webp",
         "cover.jpg", "one-way-feast-tickets.pdf", "terrain/iceland.webp", "icon.svg", "film.mp4", "film.vtt", "film.en.vtt", "vertical.mp4",
         "rail.mp4", "rail.jpg", "rail.vtt", "rail.en.vtt", "screen/depart.mp4",
         "moon.mp4", "moon.jpg", "moon-en.jpg", "moon.vtt", "moon.en.vtt", "screen/moon-loop.mp4",
         "ice.mp4", "ice.jpg", "ice.vtt", "ice.en.vtt", "screen/aurora.mp4",
         "brazil.mp4", "brazil.jpg", "brazil.vtt", "brazil.en.vtt",
         "vertical.jpg", "plates/mcd.jpg", "plates/kfc.jpg", "plates/both.jpg"}
FILES.update(f"screen/{key}.webp" for key in ("moon", "film", "rail", "ice", "brazil", "vertical", "kfc", "mcd", "both"))
FILES.update(f"flights/{key}.{ext}" for key in ("mcd", "kfc", "both") for ext in ("jpg", "mp4"))
FILES.update(f"terrain/{key}.js" for key in ("yushu", "sonla", "dahab", "roads"))


def byte_range(header, length):
    if not header:
        return 0, length - 1
    parts = re.fullmatch(r"bytes=(\d{0,18})-(\d{0,18})", header)
    if parts and (parts[1] or parts[2]):
        if not parts[1]:
            lo, hi = max(0, length - int(parts[2])), length - 1
        else:
            lo = int(parts[1])
            hi = min(length - 1, int(parts[2])) if parts[2] else length - 1
        if 0 <= lo <= hi:
            return lo, hi
    raise ValueError("Not a satisfiable byte range")


class Atlas(BaseHTTPRequestHandler):
    def do_GET(self):
        self.deliver(True)

    def do_HEAD(self):
        self.deliver(False)

    def deliver(self, body):
        key = urlsplit(self.path).path.removeprefix("/") or "index.html"
        file = (ROOT / key).resolve()
        if key not in FILES or not file.is_relative_to(ROOT) or not file.is_file():
            return self.send_error(404)
        size = file.stat().st_size
        requested = self.headers.get("Range")
        try:
            start, end = byte_range(requested, size)
        except ValueError:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        self.send_response(206 if requested else 200)
        if requested:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        count = end - start + 1
        self.send_header("Content-Length", str(count))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        media = mimetypes.guess_type(key)[0] or "application/octet-stream"
        if media.startswith("text/") or media == "application/javascript":
            media += "; charset=utf-8"
        self.send_header("Content-Type", media)
        self.end_headers()
        if body:
            try:
                with file.open("rb") as source:
                    source.seek(start)
                    while count:
                        buf = source.read(min(count, 256 * 1024))
                        if not buf:
                            break
                        self.wfile.write(buf)
                        count -= len(buf)
            except (BrokenPipeError, ConnectionResetError):
                pass  # A seek cancels an in-flight range.


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=8764)
    args = cli.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Atlas) as httpd:
        print(f"Open http://127.0.0.1:{args.port}/  (Ctrl+C to close)", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
