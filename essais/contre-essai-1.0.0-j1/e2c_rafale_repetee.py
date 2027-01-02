# Répétition du cas « tirs très rapprochés » pour mesurer la fréquence des faux impacts, avec capture.
import asyncio, json, math
from commun import *

async def une(graine, intervalle, essai_no, n_tirs=10):
    async with Nav(graine=graine) as n:
        p = n.page
        await choisir(n); await essai(n)
        vu = []
        for i in range(n_tirs):
            await p.click('#btn-coup'); await p.wait_for_timeout(intervalle)
            vu.append(await p.inner_text('#consigne'))
        await p.wait_for_timeout(4000)
        T = (await n.etat())["tir"]
        ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]
        det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        d = [min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) for a in det]
        faux = [(i + 1, round(det[i][0], 1), round(det[i][1], 1), round(math.hypot(*det[i]), 1)) for i in range(len(det)) if d[i] > 6]
        r = {"graine": graine, "intervalle_ms": intervalle, "essai": essai_no, "tires": len(ver), "comptes": len(det), "faux(n,x,y,distance_au_centre)": faux, "consignes_vues": sorted(set(vu))}
        if faux:
            nom = f"e2c_faux_impacts_g{graine}_{intervalle}ms_{essai_no}"
            await n.cap(nom)
            await p.click('#btn-terminer'); await p.wait_for_timeout(900)
            res = await lire_resultat(p)
            r["resultat"] = {k: res[k] for k in ("groupement", "impacts", "score", "ecart")}
            r["groupement_vrai_mm"] = round(groupement(ver), 1)
            await n.cap(nom + "_resultat")
        return r

async def main():
    bilan = []
    for g, iv, rep in [(7, 180, 4), (7, 150, 2), (7, 220, 2), (7, 250, 2), (5, 180, 2), (42, 180, 2)]:
        for k in range(rep):
            r = await une(g, iv, k + 1)
            bilan.append(r); print(json.dumps(r, ensure_ascii=False))
    json.dump(bilan, open(DOSSIER + "e2c_rafale_repetee.json", "w"), ensure_ascii=False, indent=1)
    print("essais :", len(bilan), "| avec faux impacts :", sum(1 for b in bilan if b["faux(n,x,y,distance_au_centre)"]), "| avec impacts manquants :", sum(1 for b in bilan if b["comptes"] < b["tires"]))
asyncio.run(main())
