# Constat de méthode : que coupe vraiment set_offline() de Playwright quand un service worker est en place ?
# Mon serveur compte ce qu'il reçoit pendant la « coupure », et une sonde demande un fichier hors cache
# (503 = le service worker n'a plus de réseau ; 404 = mon serveur a répondu, le réseau n'est pas coupé).
#  A. même session, contexte ordinaire : set_offline puis recharger (geste de F19 dans test_appli.py)
#  C. même session, profil sur disque : set_offline puis rouvrir l'adresse (geste de test_passage.py)
#  B. navigateur relancé sur le même profil, set_offline posé avant d'ouvrir la page (mon premier geste au lot 3)
import os, shutil, signal, socket, subprocess, tempfile, time
from outils import *

PORT = 8094
P = DOSSIER + "passage/"
URL = f"http://localhost:{PORT}/appli-tir/"
POINTEUR, JOURNAL = P + "pointeur_b.txt", P + "journal_coupure_outil.jsonl"
SONDE = "fetch('sonde-' + Date.now() + '.txt').then(r => r.status, e => 'échec : ' + e.message)"
PRET = "window.tir && document.querySelector('#appli').children.length > 0"

def recu(depuis):
    L = [json.loads(l) for l in open(JOURNAL)][depuis:]
    return [l["chemin"].replace("/appli-tir/", "") or "./" for l in L if "sonde-" not in l["chemin"]]
def compte(): return sum(1 for _ in open(JOURNAL))

async def installer(p):
    await p.goto(URL); await p.wait_for_function(PRET)
    await p.evaluate("navigator.serviceWorker.ready.then(() => 1)")
    await p.wait_for_function("navigator.serviceWorker.controller !== null")
    await p.wait_for_timeout(2500)

def dire(nom, r, sonde, en_ligne):
    fichiers = [x for x in r if x != "sw.js"]
    note("lot 3", f"Constat de méthode {nom}", "info", f"requêtes reçues par mon serveur pendant la coupure : {len(r)}, dont {len(fichiers)} fichiers de l'appli et {len(r) - len(fichiers)} vérification(s) de sw.js ; sonde : {sonde} ; navigator.onLine : {en_ligne}")

async def main():
    if os.path.exists(JOURNAL): os.remove(JOURNAL)
    open(POINTEUR, "w").write(P + "vb2")
    srv = subprocess.Popen([sys.executable, DOSSIER + "serveur.py", str(PORT), POINTEUR, JOURNAL])
    print("serveur lancé, processus", srv.pid, flush=True)
    kw = dict(headless=True, viewport={"width": 390, "height": 844}, locale="fr-FR")
    try:
        for _ in range(50):
            try: socket.create_connection(("127.0.0.1", PORT), timeout=0.2).close(); break
            except OSError: time.sleep(0.1)
        # A
        async with Nav(base=URL, graine=None) as n:
            p = n.page; await installer(p)
            n0 = compte(); await n.ctx.set_offline(True)
            await p.reload(); await p.wait_for_function(PRET); await p.wait_for_timeout(2500)
            dire("A, même session, contexte ordinaire, recharger (geste de F19)", recu(n0), await p.evaluate(SONDE), await p.evaluate("navigator.onLine"))
        async with async_playwright() as pw:
            # C
            profil = tempfile.mkdtemp(prefix="testeur-coupure-")
            try:
                ctx = await pw.chromium.launch_persistent_context(profil, **kw)
                p = await ctx.new_page(); await installer(p)
                n0 = compte(); await ctx.set_offline(True)
                await p.goto(URL); await p.wait_for_function(PRET); await p.wait_for_timeout(2500)
                dire("C, même session, profil sur disque, rouvrir l'adresse (geste de test_passage.py)", recu(n0), await p.evaluate(SONDE), await p.evaluate("navigator.onLine"))
                await ctx.set_offline(False); await ctx.close()
                # B : même profil, navigateur relancé
                ctx = await pw.chromium.launch_persistent_context(profil, **kw)
                n0 = compte(); await ctx.set_offline(True)
                p = await ctx.new_page(); await p.goto(URL); await p.wait_for_function(PRET); await p.wait_for_timeout(2500)
                dire("B, navigateur relancé sur le même profil, coupure posée avant d'ouvrir la page (mon premier geste au lot 3)", recu(n0), await p.evaluate(SONDE), await p.evaluate("navigator.onLine"))
                await ctx.close()
            finally:
                shutil.rmtree(profil, ignore_errors=True)
    finally:
        srv.send_signal(signal.SIGTERM); srv.wait(timeout=5)
        print("serveur arrêté, processus", srv.pid, flush=True)
    sauver("lot3b_resultats.json")

asyncio.run(main())
