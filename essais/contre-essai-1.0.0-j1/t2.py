import asyncio, json
from outils import *
async def main():
    async with Nav() as n:
        p = n.page
        await n.ouvrir()
        await p.click('[data-cible="c50"]')
        await p.wait_for_timeout(400)
        await p.click('#btn-essai')
        for i in range(8):
            await p.wait_for_timeout(500)
            e = await n.etat()
            t = e.get("tir") or {}
            print(i, p.url, t.get("etat"), "geo" , t.get("geometrie"), "| consigne:", (await n.texte()).replace("\n"," | ")[:200])
        print(json.dumps(await n.etat(), ensure_ascii=False))
        print(json.dumps([{k:b[k] for k in ("t","id","aria","dis","r")} for b in await n.boutons()], ensure_ascii=False))
        await n.cap("02_essai_pret")
        print("=====HTML essai"); print((await n.html())[:4000])
asyncio.run(main())
