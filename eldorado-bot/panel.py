"""Editor local de precios: python3 bot.py panel"""
import json
import shutil
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import bot


def make_server(path, client, port):
    if not path.exists():
        shutil.copyfile(bot.HERE / "config.rocketleague.json", path)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, body, kind="application/json"):
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def allowed(self):
            # Evita que otra web abierta en tu navegador lea o cambie los precios.
            port = self.server.server_port
            if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}"):
                return True
            self.reply(403, {"error": "origen no permitido"})

        def guarded(self, action):
            try:
                self.reply(200, action())
            except (bot.ConfigError, bot.ApiError, bot.NetworkError) as e:
                self.reply(400, {"error": str(e)})
            except (KeyError, ValueError, TypeError, AttributeError) as e:
                self.reply(400, {"error": f"datos no válidos: {e}"})

        def do_GET(self):
            if not self.allowed():
                return
            url = urlsplit(self.path)
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            if url.path == "/":
                self.reply(200, (bot.HERE / "panel.html").read_bytes(), "text/html")
            elif url.path == "/api/config":
                self.guarded(lambda: {"config": json.loads(path.read_text(encoding="utf-8")),
                                      "delivery": bot.DELIVERY})
            elif url.path == "/api/games":
                self.guarded(lambda: [[g["gameId"], g["gameName"]] for g in client.public("library")
                                      if g["category"] == "RequestedBoosting"])
            elif url.path == "/api/categories":
                self.guarded(lambda: [[c["id"], c["name"]] for c in client.public(
                    f"library/{int(query['game'])}/RequestedBoosting")["boostingCategories"]])
            elif url.path == "/api/rule":
                self.guarded(lambda: bot.new_rule(client, str(int(query["game"])), str(int(query["category"]))))
            else:
                self.reply(404, {"error": "no existe"})

        def do_POST(self):
            if not self.allowed():
                return
            if self.path != "/api/config" or self.headers.get("Content-Type") != "application/json":
                return self.reply(400, {"error": "petición no válida"})
            raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))

            def save():
                cfg = bot.validate_config(json.loads(raw))
                tmp = path.with_suffix(".json.tmp")
                tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
                tmp.replace(path)
                return {"ok": True}
            self.guarded(save)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(path, client, port):
    server = make_server(path, client, port)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Panel en {url} (Ctrl+C para cerrar)")
    webbrowser.open(url)
    server.serve_forever()
