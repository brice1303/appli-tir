# Diagnostic du faux impact vu en B2b : tirs rapprochés dans le temps.
import asyncio, json, math, sys
from commun import *

async def essai_rafale(graine, n_tirs, intervalle, cible="c50"):
    async with Nav(graine=graine) as n:
        p = n.page
        await choisir(n, cible); await essai(n)
        for i in range(n_tirs):
            await p.click('#btn-coup'); await p.wait_for_timeout(intervalle)
        await p.wait_for_timeout(4000)
        T = (await n.etat())["tir"]
        ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]
        det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        # pour chaque impact compté : distance au tir vrai le plus proche
        d = [min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) for a in det]
        # doublons : deux impacts comptés rattachés au même tir vrai
        plus_proche = [min(range(len(ver)), key=lambda k: math.hypot(a[0]-ver[k][0], a[1]-ver[k][1])) for a in det]
        doubles = sorted(set(k for k in plus_proche if plus_proche.count(k) > 1))
        faux = [(i + 1, round(det[i][0], 1), round(det[i][1], 1), round(d[i], 1)) for i in range(len(det)) if d[i] > 3]
        return {"graine": graine, "tirs": len(ver), "comptes": len(det), "intervalle": intervalle, "loin_de_tout_tir_vrai(n,x,y,dist)": faux, "tirs_vrais_comptes_deux_fois": [(k + 1, [round(c, 1) for c in ver[k]], [(i + 1, round(det[i][0], 1), round(det[i][1], 1)) for i in range(len(det)) if plus_proche[i] == k]) for k in doubles]}, n, p

async def main():
    bilan = []
    for cible in ["c50"]:
        for intervalle in [100, 180, 300, 500, 800, 1500]:
            for g in [7, 3, 11, 23]:
                r, n, p = await essai_rafale(g, 10, intervalle, cible)
                bilan.append(r)
                print(json.dumps(r, ensure_ascii=False))
    json.dump(bilan, open(DOSSIER + "e2b_rafale.json", "w"), ensure_ascii=False, indent=1)
    print("\nRésumé (intervalle : écarts de comptage par graine)")
    for iv in [100, 180, 300, 500, 800, 1500]:
        print(iv, "ms :", [(b["graine"], b["comptes"] - b["tirs"]) for b in bilan if b["intervalle"] == iv])
asyncio.run(main())
