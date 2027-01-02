# Fréquence des faux impacts en tir simulé, 10 touchers à 180 ms d'écart, sur 12 graines prises au hasard (tirage fixé).
import asyncio, json, math, random
from commun import *
async def une(graine, intervalle=180, n_tirs=10):
    async with Nav(graine=graine) as n:
        p = n.page
        await choisir(n); await essai(n)
        for i in range(n_tirs):
            await p.click('#btn-coup'); await p.wait_for_timeout(intervalle)
        await p.wait_for_timeout(3500)
        T = (await n.etat())["tir"]
        ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]; det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        faux = [(i + 1, round(a[0], 1), round(a[1], 1)) for i, a in enumerate(det) if min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) > 6]
        return {"graine": graine, "tires": len(ver), "comptes": len(det), "faux": faux}
async def main():
    random.seed(20261227)
    graines = random.sample(range(1, 9974), 12)
    bilan = []
    for g in graines:
        r = await une(g); bilan.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
    json.dump(bilan, open(DOSSIER + "e2d_rafale_graines.json", "w"), ensure_ascii=False, indent=1)
    print("graines :", len(bilan), "| avec faux impacts :", sum(1 for b in bilan if b["faux"]), "| avec trop d'impacts :", sum(1 for b in bilan if b["comptes"] > b["tires"]), "| avec impacts manquants :", sum(1 for b in bilan if b["comptes"] < b["tires"]), "| compte juste :", sum(1 for b in bilan if b["comptes"] == b["tires"] and not b["faux"]))
asyncio.run(main())
