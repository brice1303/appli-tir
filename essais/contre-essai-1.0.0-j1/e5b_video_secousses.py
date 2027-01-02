# Contre-essai 5b : chemin « caméra » avec une vidéo de synthèse secouée. Attendu : 2 impacts, aucun de plus.
import asyncio, json, math
from commun import *
VIDEO = DOSSIER + "video/cible_c50_secousses.mjpeg"
FAUX = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", f"--use-file-for-fake-video-capture={VIDEO}"]

async def passe(no):
    verite = json.load(open(VIDEO.replace(".mjpeg", ".json")))
    async with Nav(args=FAUX, permissions=["camera"]) as n:
        p = n.page
        await choisir(n)
        await p.click('#btn-direct')
        journal, t = [], 0
        while t <= 37000:
            e = await n.etat(p); T = e.get("tir") if e else None
            if T:
                c = await p.inner_text('#consigne')
                rec = await p.evaluate("!document.querySelector('#btn-recadrer').hidden")
                ligne = (c, T["etat"], len(T["impacts"]), T["horsCible"], rec)
                if not journal or journal[-1][1:] != ligne: journal.append((t,) + ligne)
                if t in (21000,): await n.cap(f"e5b_apres_secousse_{no}")
            await p.wait_for_timeout(250); t += 250
        for l in journal: print("   ", l)
        e = await n.etat(); T = e["tir"]
        det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        ver = [(v["xMm"], v["yMm"]) for v in verite["tirs"]]
        faux = [(i + 1, round(a[0], 1), round(a[1], 1), round(math.hypot(*a), 1)) for i, a in enumerate(det) if min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) > 4]
        # nombre d'impacts juste avant la secousse entretenue, juste après, et à la fin
        def n_a(ms): 
            v = [l for l in journal if l[0] <= ms]
            return v[-1][3] if v else None
        note(f"E4a (passe {no}) vidéo secouée : 2 trous vrais -> 2 impacts, aucun faux impact", len(det) == 2 and not faux, f"comptés={len(det)} ; faux (n, x, y, distance au centre en mm)={faux} ; consignes vues={sorted(set(l[1] for l in journal))}")
        note(f"E4b (passe {no}) après le déplacement définitif de la cible (6 px) : l'appli propose de recadrer", any(l[5] for l in journal), f"bouton « La cible a bougé ? Recadrer » vu : {any(l[5] for l in journal)} ; dernière consigne : « {journal[-1][1]} »")
        await n.cap(f"e5b_fin_{no}")
        return journal

async def main():
    for no in (1, 2): await passe(no)
    sauver("e5b_resultats.json")
asyncio.run(main())
