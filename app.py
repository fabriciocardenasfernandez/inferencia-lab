"""Servidor local de LogicLab. Ejecutar: python app.py"""
import argparse
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from motor_inferencia import analyze

PUBLIC = Path(__file__).resolve().parent / "dist"
ASSETS = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
          "/style.css": ("style.css", "text/css"), "/app.js": ("app.js", "text/javascript"),
          "/motor_inferencia.py": ("motor_inferencia.py", "text/plain"),
          "/inferencia-python.zip": ("inferencia-python.zip", "application/zip"),
          "/favicon.svg": ("favicon.svg", "image/svg+xml"),
          "/logo-logiclab.webp": ("logo-logiclab.webp", "image/webp")}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, content, mime="application/json"):
        body = json.dumps(content, ensure_ascii=False).encode() if mime == "application/json" else content
        self.send_response(code)
        self.send_header("Content-Type", mime + ("; charset=utf-8" if not mime.startswith("image/") and mime != "application/zip" else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/runtime.json":
            return self.reply(200, {"engine": "server"})
        asset = ASSETS.get(path)
        if not asset or not (PUBLIC / asset[0]).is_file():
            return self.reply(404, {"error": "Página no encontrada."})
        return self.reply(200, (PUBLIC / asset[0]).read_bytes(), asset[1])

    def do_POST(self):
        if urlsplit(self.path).path != "/api/analyze":
            return self.reply(404, {"error": "Ruta no encontrada."})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 32768:
                return self.reply(413, {"error": "El contenido está vacío o es demasiado grande."})
            result = analyze(json.loads(self.rfile.read(length).decode()))
        except (ValueError, UnicodeDecodeError):
            return self.reply(400, {"error": "Solicitud JSON inválida."})
        self.reply(400 if "error" in result else 200, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        parser.exit(1, f"No se pudo abrir el puerto: {exc}. Prueba python app.py --port 8001\n")
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"LogicLab: {url}\nCierra con Ctrl+C.", flush=True)
    if not args.no_browser:
        threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
