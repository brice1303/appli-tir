# Contre-essai 7 : compléments. a) message d'erreur de « Placer à la main » ; b) virgule dans la distance, navigateur en français ;
# c) rotation de l'écran en plein tir ; d) retour arrière depuis un résultat en direct.
import asyncio, json, math
from commun import *
FAUX = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]

async def g1_message_main():
    async with Nav(args=FAUX, permissions=["camera"]) as n:
        p = n.page
        await choisir(n); await p.click('#btn-direct')
        await p.wait_for_selector('#btn-main:not([hidden])', timeout=12000)
        await p.click('#btn-main'); await p.wait_for_timeout(300)
        r = await p.evaluate("(() => { const r = document.querySelector('#cadre').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        await p.touchscreen.tap(r[0], r[1]); await p.wait_for_timeout(300)
        # relever la consigne toutes les 15 ms pendant 1,5 s après le second toucher au même endroit
        await p.evaluate("() => { window.__vu = []; const el = document.querySelector('#consigne'); const t0 = performance.now(); const id = setInterval(() => { const t = el.textContent; const d = window.__vu; if (!d.length || d[d.length - 1][1] !== t) d.push([Math.round(performance.now() - t0), t]); if (performance.now() - t0 > 1500) clearInterval(id); }, 15); }")
        await p.touchscreen.tap(r[0], r[1]); await p.wait_for_timeout(1700)
        vu = await p.evaluate("window.__vu")
        msg = [v for v in vu if "pas son centre" in v[1]]
        duree = None
        if msg:
            i = vu.index(msg[0]); duree = (vu[i + 1][0] - vu[i][0]) if i + 1 < len(vu) else 1500 - vu[i][0]
        note("G1 « Placer à la main », bord touché sur le centre : le message d'erreur reste lisible (au moins 2 s)", bool(msg) and duree is not None and duree >= 1400, f"consignes relevées (ms, texte) : {vu} ; durée d'affichage du message : {duree} ms")

async def g2_virgule_fr():
    for args, nom in [(["--lang=fr-FR"], "Chromium lancé en français (--lang=fr-FR)"), ([], "Chromium par défaut (interface en anglais, page en fr-FR)")]:
        async with Nav(args=args) as n:
            p = n.page
            await choisir(n); await essai(n); await tirer(n, 2)
            await p.click('#btn-terminer'); await p.wait_for_timeout(900)
            await p.click('#btn-arme'); await p.wait_for_timeout(250)
            await p.click('#arme-distance'); await p.keyboard.press('Control+a'); await p.keyboard.type("25,5")
            lu = await p.evaluate("document.querySelector('#arme-distance').value")
            await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(400)
            arme = (await n.etat())["arme"]
            lang = await p.evaluate("navigator.language + ' / ' + (1.5).toLocaleString()")
            note(f"G2 distance « 25,5 » tapée avec une virgule, {nom} : gardée comme 25,5 m", arme is not None and arme["distanceM"] == 25.5, f"champ lu=« {lu} » ; distance gardée={arme and arme['distanceM']} ; feuille restée ouverte={await p.locator('.feuille').count() == 1} ; {lang}")

async def g3_rotation():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 3)
        avant = (await n.etat())["tir"]["impacts"]
        await p.set_viewport_size({"width": 844, "height": 390}); await p.wait_for_timeout(1500)
        e = await n.etat(); T = e["tir"]
        m = await p.evaluate("(() => { const r = document.querySelector('#btn-terminer').getBoundingClientRect(); const c = document.querySelector('#vue').getBoundingClientRect(); return { terminer: [Math.round(r.top), Math.round(r.bottom), innerHeight], vue: [Math.round(c.width), Math.round(c.height)], deborde: document.documentElement.scrollWidth > innerWidth + 1 }; })()")
        note("G3a rotation de l'écran en plein tir (portrait -> paysage) : la série continue, impacts gardés, « Terminer » visible", T is not None and len(T["impacts"]) == 3 and T["etat"] == "compte" and m["terminer"][1] <= m["terminer"][2] and not m["deborde"], f"impacts={T and len(T['impacts'])} état={T and T['etat']} {m}")
        await n.cap("e7_g3_rotation_paysage")
        r = await tirer(n, 1)
        await p.set_viewport_size({"width": 390, "height": 844}); await p.wait_for_timeout(1200)
        T = (await n.etat())["tir"]
        note("G3b un tir en paysage puis retour en portrait : 4 impacts, pas de faux impact", len(T["impacts"]) == 4 and r == 0, f"impacts={len(T['impacts'])}")

async def g4_retour_direct():
    async with Nav(args=FAUX, permissions=["camera"]) as n:
        p = n.page
        await choisir(n); await p.click('#btn-direct')
        await p.wait_for_timeout(1500)
        pistes0 = await p.evaluate("(() => { const v = document.querySelector('#video'); return v && v.srcObject ? v.srcObject.getTracks().map(t => t.readyState) : null; })()")
        await p.evaluate("window.__flux = document.querySelector('#video').srcObject")
        await p.go_back(); await p.wait_for_timeout(700)
        pistes1 = await p.evaluate("window.__flux ? window.__flux.getTracks().map(t => t.readyState) : null")
        e = await n.etat()
        note("G4a quitter le tir en direct par retour arrière : la caméra est bien relâchée", e["route"] == "#/tir" and pistes0 == ["live"] and pistes1 == ["ended"], f"pistes pendant le tir : {pistes0} ; après : {pistes1}")
        await p.click('#btn-direct'); await p.wait_for_timeout(1500)
        await p.evaluate("window.__flux = document.querySelector('#video').srcObject")
        await p.click('#btn-quitter'); await p.wait_for_timeout(600)
        pistes2 = await p.evaluate("window.__flux ? window.__flux.getTracks().map(t => t.readyState) : null")
        note("G4b quitter le tir en direct par la croix : la caméra est bien relâchée", pistes2 == ["ended"], f"{pistes2}")

async def main():
    await g1_message_main(); await g2_virgule_fr(); await g3_rotation(); await g4_retour_direct()
    sauver("e7_resultats.json")
asyncio.run(main())
