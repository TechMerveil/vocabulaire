#!/usr/bin/env python3
"""Petit serveur local du Vocabulaire (Python 3, rien à installer).

- Sert l'application (vocabulaire.html) sur http://localhost:PORT
- Enregistre les sauvegardes automatiques envoyées par la page dans le dossier « sauvegardes »
  (un fichier par jour et par appareil, les 30 plus récents sont gardés).

Utilisation : python3 serveur.py [port]      (port par défaut : 8766)
"""
import json, os, re, sys, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
ROOT = os.path.dirname(os.path.abspath(__file__))
BACKUPS = os.path.join(ROOT, "sauvegardes")
KEEP = 30
MAX_BODY = 30 * 1024 * 1024
NAME_RE = re.compile(r"^vocabulaire-\d{4}-\d{2}-\d{2}(?:-[a-z0-9]{1,12})?\.json$")


def backup_list():
    if not os.path.isdir(BACKUPS):
        return []
    files = [f for f in os.listdir(BACKUPS) if NAME_RE.match(f)]
    files.sort(key=lambda f: os.path.getmtime(os.path.join(BACKUPS, f)), reverse=True)
    return files


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):  # pas de journal à chaque requête
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _same_origin(self):
        # Seule la page servie ici peut écrire une sauvegarde (protection contre les autres sites web)
        origin = self.headers.get("Origin")
        return origin is None or origin in (f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/backups":
            out = []
            for f in backup_list():
                p = os.path.join(BACKUPS, f)
                out.append({"file": f, "at": int(os.path.getmtime(p) * 1000), "size": os.path.getsize(p)})
            return self._json(200, {"ok": True, "folder": BACKUPS, "files": out})
        if path == "/api/backup":
            q = dict(x.split("=", 1) for x in self.path.split("?", 1)[1].split("&") if "=" in x) if "?" in self.path else {}
            files = backup_list()
            name = q.get("file") or (files[0] if files else "")
            if not name or not NAME_RE.match(name) or name not in files:
                return self._json(404, {"ok": False, "error": "Aucune sauvegarde"})
            with open(os.path.join(BACKUPS, name), "rb") as fh:
                body = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/backup":
            return self._json(404, {"ok": False})
        if not self._same_origin():
            return self._json(403, {"ok": False, "error": "Origine refusée"})
        size = int(self.headers.get("Content-Length") or 0)
        if size <= 0 or size > MAX_BODY:
            return self._json(413, {"ok": False, "error": "Taille invalide"})
        raw = self.rfile.read(size)
        try:
            data = json.loads(raw.decode("utf-8"))
            assert data.get("app") == "vocabulaire" and isinstance(data.get("decks"), list)
        except Exception:
            return self._json(400, {"ok": False, "error": "Sauvegarde invalide"})
        device = re.sub(r"[^a-z0-9]", "", str(data.get("device", "")).lower())[:12] or "appareil"
        name = f"vocabulaire-{time.strftime('%Y-%m-%d')}-{device}.json"
        os.makedirs(BACKUPS, exist_ok=True)
        tmp = os.path.join(BACKUPS, name + ".tmp")
        with open(tmp, "wb") as fh:  # écriture atomique : jamais de fichier à moitié écrit
            fh.write(raw)
        os.replace(tmp, os.path.join(BACKUPS, name))
        for old in backup_list()[KEEP:]:
            try:
                os.remove(os.path.join(BACKUPS, old))
            except OSError:
                pass
        return self._json(200, {"ok": True, "file": name, "at": int(time.time() * 1000)})


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Vocabulaire : http://localhost:{PORT}/vocabulaire.html  —  sauvegardes dans {BACKUPS}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
