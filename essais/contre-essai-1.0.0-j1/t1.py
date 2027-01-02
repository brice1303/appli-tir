import asyncio, json
from outils import *
async def main():
    async with Nav() as n:
        p = n.page
        await n.ouvrir()
        # choisir C50
        await p.click('[data-cible="c50"]')
        await p.wait_for_timeout(600)
        print("URL", p.url); print(await n.texte()); print(json.dumps(await n.etat(), ensure_ascii=False))
        print(json.dumps(await n.boutons(), ensure_ascii=False, indent=0))
        await n.cap("01_accueil")
        print("=====HTML accueil"); print((await n.html())[:5000])
asyncio.run(main())
