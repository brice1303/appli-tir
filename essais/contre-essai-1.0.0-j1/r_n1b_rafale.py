# I1, repris : la première version passait par page.click, que Playwright retarde tant que le bouton est annoncé occupé (aria-disabled).
# Ici, de vrais touchers aux coordonnées du bouton, sans attente : 10 touchers à 180 ms d'écart.
import asyncio, json, math
from r_commun import *

async def passe(graine, intervalle, moyen):
    async with Nav(graine=graine) as n:
        p = n.page
        await choisir(n); await essai(n)
        r = await p.evaluate("(() => { const r = document.querySelector('#btn-coup').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        t0 = await p.evaluate("performance.now()")
        for i in range(10):
            if moyen == "toucher": await p.touchscreen.tap(r[0], r[1])
            else: await p.evaluate("document.querySelector('#btn-coup').click()")
            await p.wait_for_timeout(intervalle)
        duree = (await p.evaluate("performance.now()")) - t0
        await p.wait_for_timeout(4000)
        T = (await n.etat())["tir"]
        ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]; det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        faux = [(i + 1, round(a[0], 1), round(a[1], 1)) for i, a in enumerate(det) if min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) > 6]
        ecarts = [round(b["t"] - a["t"]) for a, b in zip(T["verite"], T["verite"][1:])]
        attendu_max = int(duree // 700) + 1
        note(f"R-I1 rafale ({moyen}, graine {graine}, {intervalle} ms) : un tir au plus toutes les 0,7 s, tous comptés, aucun faux impact", len(det) == len(ver) and not faux and len(ver) <= attendu_max and all(e >= 690 for e in ecarts), f"10 appuis en {duree:.0f} ms ; tirs acceptés={len(ver)} (au plus {attendu_max} attendus) ; écarts entre tirs acceptés={ecarts} ms ; impacts comptés={len(det)} ; faux={faux}")
        if graine == 7 and intervalle == 180 and moyen == "toucher": await n.cap("n1b_rafale_g7_180ms")

async def main():
    async def tout():
        for g, iv, m in [(7, 180, "toucher"), (7, 180, "toucher"), (7, 180, "toucher"), (7, 150, "toucher"), (7, 180, "clic direct"), (3, 180, "toucher"), (11, 180, "toucher"), (2040, 180, "toucher"), (7, 100, "toucher"), (7, 60, "clic direct")]:
            await passe(g, iv, m)
    await derouler([tout], "n1b_rafale.json")
asyncio.run(main())
