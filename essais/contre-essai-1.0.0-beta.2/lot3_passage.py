# Lot 3 : défaut D26. Un navigateur qui a déjà une ancienne version reçoit-il la 1.0.0-beta.2 à la deuxième ouverture ?
# Méthode du testeur (écrite sans lire essais/navigateur/test_passage.py) :
#  - mon serveur (serveur.py) sert l'ancienne version puis la nouvelle à la même adresse, avec les en-têtes du site réel (max-age=600) ;
#  - un profil de navigateur gardé sur disque ; deux façons de « rouvrir » : fermer puis relancer le navigateur, ou rester dans la même session ;
#  - à la deuxième ouverture : version chargée, titre, nom du cache, et empreinte de CHAQUE fichier du cache comparée aux fichiers de la bêta 2 ;
#  - puis sans réseau ; le journal du serveur prouve qu'aucune requête n'est partie ;
#  - contrôle inverse : mêmes gestes avec le sw.js de la bêta 1 à la place de celui de la bêta 2.
import hashlib, os, shutil, signal, subprocess, tempfile, traceback
from outils import *

L = "lot 3"
PORT = 8093
P = DOSSIER + "passage/"
URL = f"http://localhost:{PORT}/appli-tir/"
POINTEUR, JOURNAL = P + "pointeur.txt", P + "journal_serveur.jsonl"
V2 = "1.0.0-beta.2"

def empreintes(dossier):
    out = {}
    for d, _, fs in os.walk(dossier):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), dossier)
            out["/appli-tir/" + rel] = hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest()
    out["/appli-tir/"] = out["/appli-tir/index.html"]
    out.pop("/appli-tir/sw.js", None)   # le service worker ne se garde pas lui-même dans son cache
    return out

def servir(dossier):
    open(POINTEUR, "w").write(P + dossier)

def journal_depuis(n0):
    lignes = [json.loads(l) for l in open(JOURNAL)] if os.path.exists(JOURNAL) else []
    return lignes[n0:], len(lignes)

LIRE = """async () => {
  const hex = async (buf) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', buf))].map(b => b.toString(16).padStart(2, '0')).join('');
  const contenu = {};
  for (const nom of await caches.keys()) { const c = await caches.open(nom); contenu[nom] = {}; for (const req of await c.keys()) { const u = new URL(req.url); contenu[nom][u.pathname + u.search] = await hex(await (await c.match(req)).arrayBuffer()); } }
  let version = null; try { version = (await import('./js/app.js')).VERSION || null; } catch (e) { version = 'import impossible : ' + e.message; }
  const reg = await navigator.serviceWorker.getRegistration();
  return { titre: document.title, version, contenu, controle: !!navigator.serviceWorker.controller, crochet: window.tir ? window.tir.version : (window.appliTir ? 'appliTir ' + window.appliTir.version : null),
           ecran: document.body.innerText.replace(/\\s+/g, ' ').trim().slice(0, 110), feuilles: [...document.styleSheets].map(s => { try { return s.cssRules.length; } catch (e) { return -1; } }),
           stockage: Object.keys(localStorage), bases: (indexedDB.databases ? (await indexedDB.databases()).map(b => b.name) : null), enLigne: navigator.onLine };
}"""

class Session:
    """Un navigateur sur un profil gardé sur disque."""
    def __init__(self, profil): self.profil = profil
    async def __aenter__(self):
        self.pw = await async_playwright().start()
        self.ctx = await self.pw.chromium.launch_persistent_context(self.profil, headless=True, viewport={"width": 390, "height": 844}, locale="fr-FR", has_touch=True, is_mobile=True, device_scale_factor=2)
        self.logs = []
        return self
    async def page(self):
        p = await self.ctx.new_page(); p.set_default_timeout(10000)
        p.on("console", lambda m: self.logs.append((m.type, m.text[:160])) if m.type in ("error", "warning") else None)
        p.on("pageerror", lambda e: self.logs.append(("pageerror", str(e)[:160])))
        p.on("response", lambda r: self.logs.append(("http", f"{r.status} {r.url.replace(URL, '')}")) if r.status >= 400 else None)
        return p
    async def etat(self, page=None): return await (page or self.p).evaluate("window.tir ? window.tir.etat() : null")
    async def __aexit__(self, *a):
        await self.ctx.close(); await self.pw.stop()

async def ouvrir(s, attente_cache=None, maxi=10000):
    """Ouvre l'appli dans une nouvelle page ; attend, si demandé, que le seul cache soit attente_cache."""
    p = await s.page(); s.p = p; s.page_ = p
    await p.goto(URL); await p.wait_for_load_state("load"); await p.wait_for_timeout(1200)
    premier = await p.evaluate(LIRE)
    t = 0
    while attente_cache and t < maxi:
        cles = await p.evaluate("caches.keys()")
        if cles == [attente_cache] and len(await p.evaluate(f"caches.open('{attente_cache}').then(c => c.keys()).then(k => k.map(r => r.url))")) >= 14: break
        await p.wait_for_timeout(250); t += 250
    await p.wait_for_timeout(1200)
    return p, premier, await p.evaluate(LIRE)

def resume(l):
    return f"titre « {l['titre']} », version chargée {l['version']}, caches {{{', '.join(f'{k} : {len(v)} fichiers' for k, v in l['contenu'].items())}}}, écran « {l['ecran'][:60]} »"

def comparer(l, attendu):
    """Compare chaque fichier du cache aux fichiers de la bêta 2. Rend (identiques, différents, manquants)."""
    garde = {}
    for c in l["contenu"].values(): garde.update(c)
    ident = [k for k, v in attendu.items() if garde.get(k) == v]
    diff = [k.replace("/appli-tir/", "") or "./" for k, v in attendu.items() if k in garde and garde[k] != v]
    manque = [k.replace("/appli-tir/", "") for k in attendu if k not in garde]
    return ident, diff, manque

async def passage(code, ancien, nouveau, mode, attendu_defaut=False, cache_ancien=None, cache_nouveau="mouche-1.0.0-beta.2", capture=None):
    """mode : 'relance' (navigateur fermé et relancé entre deux ouvertures) ou 'session' (même navigateur, nouvelle page)."""
    profil = tempfile.mkdtemp(prefix="testeur-passage-")
    attendu = empreintes(P + "vb2")
    etiquette = f"{code} [{'navigateur relancé' if mode == 'relance' else 'même session'}]"
    preuve = ""
    try:
        servir(ancien)
        s = Session(profil); await s.__aenter__()
        # ouverture 0 : l'ancienne version s'installe
        p, _, l0 = await ouvrir(s, cache_ancien)
        temoin = None
        if ancien == "vb1":
            await p.goto(URL + "?graine=7"); await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(500)
            await p.click('[data-cible="c50"]'); await p.wait_for_timeout(500)
            h, _ = await serie(s, 2, p)
            temoin = (await lire_resultat(p))["groupement"]
            await p.goto(URL); await p.wait_for_timeout(800)
        else:
            await p.evaluate("localStorage.setItem('temoin-testeur', 'pose avant la mise en ligne')")
        if mode == "relance": await s.__aexit__();
        # mise en ligne : même adresse, nouveaux fichiers
        _, n0 = journal_depuis(0)
        servir(nouveau)
        if mode == "relance": s = Session(profil); await s.__aenter__()
        else: await p.close()
        s.logs.clear()
        # ouverture 1
        p, l1a, l1 = await ouvrir(s, cache_nouveau, maxi=8000)
        req1, n1 = journal_depuis(n0)
        if mode == "relance": await s.__aexit__(); s = Session(profil); await s.__aenter__()
        else: await p.close()
        logs1 = list(s.logs); s.logs.clear()
        # ouverture 2
        p, l2a, l2 = await ouvrir(s, None)
        req2, n2 = journal_depuis(n1)
        ident, diff, manque = comparer(l2, attendu)
        cap_ok = None
        bon = l2["version"] == V2 and l2a["version"] == V2 and "Mouche" in l2["titre"] and not diff and not manque and l2["crochet"] == V2
        rechargees = [r for r in req1 if (r["cache_control"] or "").find("no-cache") >= 0]
        detail = (f"ancienne : {resume(l0)} | ouverture 1, à l'arrivée : {resume(l1a)} ; quelques secondes après : {resume(l1)} ; requêtes reçues par le serveur : {len(req1)}, dont {len(rechargees)} avec « no-cache » (fichiers redemandés au serveur) | "
                  f"ouverture 2 : {resume(l2a)} ; fichiers du cache identiques à la bêta 2 : {len(ident)} sur {len(attendu)}" + (f" ; différents (restes de l'ancienne version) : {diff}" if diff else "") + (f" ; absents : {manque}" if manque else "") + f" ; erreurs : {s.logs or 'aucune'}")
        if capture:
            await p.screenshot(path=DOSSIER + capture + ".png"); preuve = capture + ".png"
        if attendu_defaut:
            note(L, f"{etiquette} contrôle inverse : avec ce sw.js, le défaut réapparaît à la deuxième ouverture (version ou fichiers de l'ancienne appli)", not bon, detail, preuve)
        else:
            note(L, f"{etiquette} deuxième ouverture : version {V2}, titre « … · Mouche », seul cache « {cache_nouveau} », chaque fichier du cache identique à la bêta 2", bon and list(l2["contenu"].keys()) == [cache_nouveau], detail, preuve)
            # données d'avant la mise à jour
            if ancien == "vb1":
                await p.evaluate("location.hash = '#/progression'"); await p.wait_for_timeout(700)
                lignes = await p.evaluate("[...document.querySelectorAll('#liste-series [data-serie]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())")
                note(L, f"{etiquette} la série tirée dans l'ancienne version est toujours dans Progression après la mise à jour", len(lignes) == 1, f"avant : groupement {temoin} ; après : {lignes}")
            else:
                note(L, f"{etiquette} ce que le navigateur gardait avant la mise à jour n'est pas effacé (témoin posé par moi, pas une donnée de l'ancienne appli)", "temoin-testeur" in l2["stockage"], f"clés gardées avant : {l0['stockage'] + ['temoin-testeur']} ; après : {l2['stockage']} ; bases : {l2['bases']}")
            # sans réseau
            await p.wait_for_timeout(1500)
            arreter_serveur()
            _, n3 = journal_depuis(0)
            await s.ctx.set_offline(True)
            try:
                if mode == "relance":
                    await s.__aexit__(); s = Session(profil); await s.__aenter__(); await s.ctx.set_offline(True)
                    p = await s.page(); await p.goto(URL)
                else:
                    await p.goto(URL); await p.reload()
                await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(800)
                l3 = await p.evaluate(LIRE)
                # sonde : un fichier qui n'est pas dans le cache doit échouer (503 du service worker), sinon le réseau n'est pas coupé
                sonde = await p.evaluate("fetch('sonde-' + Date.now() + '.txt').then(r => r.status, e => 'échec : ' + e.message)")
                servis = await p.evaluate("""async (noms) => { const hex = async (buf) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', buf))].map(b => b.toString(16).padStart(2, '0')).join(''); const out = {}; for (const n of noms) { try { const r = await fetch(n); out[n] = r.ok ? await hex(await r.arrayBuffer()) : 'statut ' + r.status; } catch (e) { out[n] = 'échec'; } } return out; }""", sorted(attendu))
                faux = [k.replace("/appli-tir/", "") or "./" for k in attendu if servis.get(k) != attendu[k]]
                if (await s.etat(p))["route"] == "#/cible": await p.click('[data-cible="c50"]'); await p.wait_for_timeout(500)
                h, _ = await serie(s, 2, p)
                r = await lire_resultat(p)
                req3, _ = journal_depuis(n3)
                note(L, f"{etiquette} sans réseau ensuite : l'appli s'ouvre en {V2} et une série de 2 tirs va jusqu'au résultat", l3["version"] == V2 and "Mouche" in l3["titre"] and r["impacts"] == "2" and len(req3) == 0 and sonde == 503 and not faux,
                     f"{resume(l3)} ; navigator.onLine={l3['enLigne']} ; série : {r['impacts']} impacts, groupement {r['groupement']} ; serveur arrêté (processus terminé) ; sonde d'un fichier hors cache : {sonde} ; fichiers servis sans réseau identiques à la bêta 2 : {len(attendu) - len(faux)} sur {len(attendu)}{' ; faux : ' + str(faux) if faux else ''} ; requêtes reçues par le serveur : {len(req3)} ; erreurs : {[x for x in s.logs if x[0] != 'http'] or 'aucune'}")
            finally:
                await s.ctx.set_offline(False)
                lancer_serveur()
        await s.__aexit__()
    finally:
        shutil.rmtree(profil, ignore_errors=True)

SRV = {"p": None, "pids": []}
def lancer_serveur():
    import socket, time as _t
    SRV["p"] = subprocess.Popen([sys.executable, DOSSIER + "serveur.py", str(PORT), POINTEUR, JOURNAL])
    SRV["pids"].append(SRV["p"].pid)
    for _ in range(50):
        try: socket.create_connection(("127.0.0.1", PORT), timeout=0.2).close(); break
        except OSError: _t.sleep(0.1)
    print("serveur lancé, processus", SRV["p"].pid, flush=True)
def arreter_serveur():
    p = SRV["p"]
    if p and p.poll() is None:
        p.send_signal(signal.SIGTERM); p.wait(timeout=5)
        print("serveur arrêté, processus", p.pid, "code", p.returncode, flush=True)

async def main():
    if os.path.exists(JOURNAL): os.remove(JOURNAL)
    servir("vb2")
    lancer_serveur()
    try:
        essais = [
            ("(a) depuis l'ancienne appli 0.2.2", "v022", "vb2", False, "appli-tir-0.2.2", "mouche-1.0.0-beta.2"),
            ("(b) depuis la bêta 1", "vb1", "vb2", False, "mouche-1.0.0-beta.1", "mouche-1.0.0-beta.2"),
            ("(a) depuis 0.2.2, sw.js de la bêta 1 tel quel", "v022", "vb2_sw_b1", True, "appli-tir-0.2.2", "mouche-1.0.0-beta.1"),
            ("(b) depuis la bêta 1, sw.js de la bêta 1 tel quel (donc inchangé)", "vb1", "vb2_sw_b1", True, "mouche-1.0.0-beta.1", "mouche-1.0.0-beta.1"),
            ("(b') depuis la bêta 1, sw.js de la bêta 1 où seul le nom du cache passe à beta.2 (variante du testeur)", "vb1", "vb2_sw_b1_renomme", True, "mouche-1.0.0-beta.1", "mouche-1.0.0-beta.2"),
        ]
        choisis = sys.argv[1:]
        for i, (code, ancien, nouveau, defaut, c_anc, c_nouv) in enumerate(essais):
            for mode in ("relance", "session"):
                if choisis and f"{i}{mode[0]}" not in choisis: continue
                cap = {(0, "relance"): "lot3_a_deuxieme_ouverture_beta2", (2, "relance"): "lot3_a_controle_inverse_defaut"}.get((i, mode))
                try:
                    await passage(code, ancien, nouveau, mode, defaut, c_anc, c_nouv, cap)
                except Exception as ex:
                    traceback.print_exc()
                    note(L, f"{code} [{'navigateur relancé' if mode == 'relance' else 'même session'}] : essai interrompu par une panne de mon script", None, (str(ex).splitlines() or ['?'])[0][:300])
    finally:
        arreter_serveur()
        print("processus de serveur lancés par ce script :", SRV["pids"], flush=True)
    sauver("lot3_resultats" + ("_" + "_".join(sys.argv[1:]) if len(sys.argv) > 1 else "") + ".json")

asyncio.run(main())
