# Serveur d'essai du testeur pour le lot 3 (passage d'une version à l'autre).
# Sert, sous /appli-tir/, le dossier dont le chemin est écrit dans le fichier « pointeur » : on change de version
# sans changer d'adresse, comme une mise en ligne. Mêmes en-têtes de mémoire que le site réel relevé au lot 0 :
# Cache-Control: max-age=600, plus ETag et Last-Modified. Chaque requête est écrite dans le journal.
# Usage : python3 serveur.py PORT POINTEUR JOURNAL
import hashlib, json, mimetypes, os, sys, time
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT, POINTEUR, JOURNAL = int(sys.argv[1]), sys.argv[2], sys.argv[3]
PREFIXE = "/appli-tir/"
assert 8093 <= PORT <= 8099
mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("text/javascript", ".js")

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def ecrire(self, statut, racine):
        with open(JOURNAL, "a") as f:
            f.write(json.dumps({"t": round(time.time(), 3), "version": os.path.basename(racine), "chemin": self.path, "statut": statut,
                                "cache_control": self.headers.get("Cache-Control"), "pragma": self.headers.get("Pragma"),
                                "if_none_match": self.headers.get("If-None-Match"), "service_worker": self.headers.get("Service-Worker"),
                                "dest": self.headers.get("Sec-Fetch-Dest")}, ensure_ascii=False) + "\n")
    def do_GET(self):
        racine = open(POINTEUR).read().strip()
        chemin = self.path.split("?")[0].split("#")[0]
        if not chemin.startswith(PREFIXE):
            return self.fin(404, racine, b"introuvable")
        rel = chemin[len(PREFIXE):] or "index.html"
        fichier = os.path.realpath(os.path.join(racine, rel))
        if not fichier.startswith(os.path.realpath(racine) + os.sep) or not os.path.isfile(fichier):
            return self.fin(404, racine, b"introuvable")
        corps = open(fichier, "rb").read()
        etag = '"' + hashlib.sha1(corps).hexdigest() + '"'
        entetes = {"Cache-Control": "max-age=600", "ETag": etag, "Last-Modified": formatdate(os.path.getmtime(fichier), usegmt=True),
                   "Content-Type": mimetypes.guess_type(fichier)[0] or "application/octet-stream"}
        if self.headers.get("If-None-Match") == etag:
            return self.fin(304, racine, b"", entetes)
        self.fin(200, racine, corps, entetes)
    def fin(self, statut, racine, corps, entetes=None):
        self.ecrire(statut, racine)
        self.send_response(statut)
        for k, v in (entetes or {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        if statut != 304: self.wfile.write(corps)

ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
