# Contre-essai 5c : chemin « caméra », rafale de 10 trous à 180 ms d'écart avec secousses (vidéo de synthèse).
import asyncio, json, math
from commun import *
VIDEO = DOSSIER + "video/cible_c50_rafale.mjpeg"
FAUX = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", f"--use-file-for-fake-video-capture={VIDEO}"]
async def passe(no):
    verite = json.load(open(VIDEO.replace(".mjpeg", ".json")))
    async with Nav(args=FAUX, permissions=["camera"]) as n:
        p = n.page
        await choisir(n); await p.click('#btn-direct')
        journal, t = [], 0
        while t <= 19000:
            e = await n.etat(p); T = e.get("tir") if e else None
            if T:
                ligne = (await p.inner_text('#consigne'), T["etat"], len(T["impacts"]))
                if not journal or journal[-1][1:] != ligne: journal.append((t,) + ligne)
            await p.wait_for_timeout(200); t += 200
        for l in journal: print("   ", l)
        T = (await n.etat())["tir"]
        det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]; ver = [(v["xMm"], v["yMm"]) for v in verite["tirs"]]
        faux = [(i + 1, round(a[0], 1), round(a[1], 1), round(math.hypot(*a), 1)) for i, a in enumerate(det) if min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) > 4]
        manques = [v for v in ver if min((math.hypot(a[0]-v[0], a[1]-v[1]) for a in det), default=99) > 4]
        note(f"E5 (passe {no}) vidéo en rafale : 10 trous à 180 ms d'écart avec secousses -> 10 impacts, aucun faux", len(det) == 10 and not faux, f"comptés={len(det)} ; faux (n, x, y, distance au centre)={faux} ; trous vrais non comptés={manques} ; consignes={sorted(set(l[1] for l in journal))}")
        await n.cap(f"e5c_rafale_video_{no}")
async def main():
    for no in (1, 2, 3): await passe(no)
    sauver("e5c_resultats.json")
asyncio.run(main())
