import asyncio, json
from outils import *
async def attendre_compte(n, page=None, maxi=10000):
    page = page or n.page
    for _ in range(maxi // 200):
        e = await n.etat(page)
        if e and e.get("tir") and e["tir"].get("etat") == "compte": return e
        await page.wait_for_timeout(200)
    return await n.etat(page)
async def main():
    async with Nav() as n:
        p = n.page
        await n.ouvrir()
        await p.click('[data-cible="c50"]')
        await p.wait_for_timeout(400)
        await p.click('#btn-essai')
        await attendre_compte(n)
        for i in range(5):
            await p.click('#btn-coup')
            # attendre que l'impact soit compté
            for _ in range(40):
                await p.wait_for_timeout(150)
                e = await n.etat()
                if len(e["tir"]["impacts"]) >= i + 1: break
            e = await n.etat()
            print("coup", i + 1, "impacts", len(e["tir"]["impacts"]), "verite", len(e["tir"]["verite"]), "| compteur:", await p.inner_text('#nombre'), await p.inner_text('#mot'), "| consigne:", await p.inner_text('#consigne'))
        e = await n.etat()
        print(json.dumps(e, ensure_ascii=False))
        await n.cap("03_cinq_impacts")
        print(json.dumps([{k:b[k] for k in ("t","id","aria","dis","r")} for b in await n.boutons()], ensure_ascii=False))
        # annuler
        await p.click('#btn-defaire')
        await p.wait_for_timeout(500)
        e2 = await n.etat()
        print("après annuler: impacts", len(e2["tir"]["impacts"]), "verite", len(e2["tir"]["verite"]), await p.inner_text('#nombre'), await p.inner_text('#mot'), "|", await p.inner_text('#consigne'))
        await n.cap("04_apres_annuler")
        print(json.dumps(e2["tir"]["impacts"], ensure_ascii=False)); print(json.dumps(e2["tir"]["verite"], ensure_ascii=False))
        await p.click('#btn-terminer')
        await p.wait_for_timeout(1000)
        print("URL", p.url)
        print(await n.texte())
        print(json.dumps(await n.etat(), ensure_ascii=False))
        await n.cap("05_resultat", full=True)
        print("=====HTML"); print((await n.html())[:9000])
        print("LOGS", n.logs)
asyncio.run(main())
