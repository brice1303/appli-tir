import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True)
        print("chromium", b.version)
        ctx = await b.new_context(viewport={"width":390,"height":844}, has_touch=True, is_mobile=True, device_scale_factor=2, locale="fr-FR")
        page = await ctx.new_page()
        logs=[]
        page.on("console", lambda m: logs.append(("console", m.type, m.text)))
        page.on("pageerror", lambda e: logs.append(("pageerror", str(e))))
        reqs=[]
        page.on("request", lambda r: reqs.append(r.url))
        await page.goto("http://localhost:8090/app/")
        await page.wait_for_timeout(1500)
        print("URL", page.url)
        print("TITLE", await page.title())
        print(await page.evaluate("document.body.innerText"))
        print("ETAT", json.dumps(await page.evaluate("window.tir && window.tir.etat()"), ensure_ascii=False))
        print("LOGS", logs)
        print("REQS", reqs)
        await page.screenshot(path="00_premiere_ouverture.png")
        html = await page.evaluate("document.body.innerHTML")
        print(html[:6000])
        await b.close()
asyncio.run(main())
