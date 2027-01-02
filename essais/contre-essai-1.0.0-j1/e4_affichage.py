# Contre-essai 4 : tailles d'écran, zoom du texte, mode sombre, animations réduites, clavier.
import asyncio, json, math, re
from commun import *

MESURE = """() => {
  const vw = document.documentElement.clientWidth, vh = window.innerHeight;
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !el.closest('[hidden]'); };
  const dehors = [...document.querySelectorAll('#appli *, .voile *')].filter(vis).filter(el => { const r = el.getBoundingClientRect(); return r.right > vw + 1 || r.left < -1; }).filter(el => el.tagName !== 'VIDEO' && !el.closest('svg')).slice(0, 6).map(el => el.tagName + (el.id ? '#' + el.id : '') + '.' + String(el.className).slice(0, 30) + ' [' + Math.round(el.getBoundingClientRect().left) + '..' + Math.round(el.getBoundingClientRect().right) + ']');
  const b = (sel) => { const el = document.querySelector(sel); if (!el || !vis(el)) return null; const r = el.getBoundingClientRect(); return { h: Math.round(r.height * 10) / 10, w: Math.round(r.width), top: Math.round(r.top), bottom: Math.round(r.bottom), dans: r.top >= 0 && r.bottom <= vh + 0.5 && r.left >= -0.5 && r.right <= vw + 0.5 }; };
  // texte coupé : éléments dont le contenu dépasse la boîte
  const coupes = [...document.querySelectorAll('#appli button, #appli h1, #appli h2, #appli p, #appli span, .voile button, .voile label, .voile p')].filter(vis).filter(el => el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflow !== 'visible').slice(0, 5).map(el => el.tagName + (el.id ? '#' + el.id : '') + ' « ' + el.innerText.slice(0, 30) + ' »');
  return { vw, vh, sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight, deborde: document.documentElement.scrollWidth > vw + 1, dehors, coupes,
    terminer: b('#btn-terminer'), coup: b('#btn-coup'), defaire: b('#btn-defaire'), quitter: b('#btn-quitter'), vue: b('#vue'), consigne: b('#consigne'), nombre: b('#nombre'),
    direct: b('#btn-direct'), essai: b('#btn-essai'), nouvelle: b('#btn-nouvelle'), arme: b('#btn-arme'), changer: b('#btn-changer-cible'), onglet: b('nav.onglets a'), feuille: b('.feuille'), feuilleBoutons: [...document.querySelectorAll('.feuille button')].map(x => Math.round(x.getBoundingClientRect().height)), lignes: [...document.querySelectorAll('button.ligne')].slice(0, 6).map(x => Math.round(x.getBoundingClientRect().height)) };
}"""

async def ecrans(n, etiquette, prefixe, zoom=None):
    """Passe tous les écrans, mesure les débordements. zoom : fonction appliquée après chaque affichage."""
    p = n.page
    pb = []
    async def toucher(sel, nom):
        try:
            await p.click(sel, timeout=2500)
        except Exception as ex:
            m = re.search(r"<([^>]+)>[^<]*</?\w*>? intercepts pointer events|(\S.*) intercepts pointer events", str(ex))
            pb.append(f"{nom} : le bouton {sel} ne peut pas être touché ({'recouvert par un autre élément' if 'intercepts' in str(ex) else str(ex)[:80]})")
            await n.cap(f"{prefixe}_{nom}_bouton_recouvert")
            await p.evaluate("(s) => document.querySelector(s).click()", sel)
    async def mesurer(nom, cap=False):
        if zoom: await zoom(p)
        await p.wait_for_timeout(150)
        m = await p.evaluate(MESURE)
        if m["deborde"] or m["dehors"]: pb.append(f"{nom} : débordement horizontal (page {m['sw']} px pour {m['vw']}) {m['dehors']}")
        if m["coupes"]: pb.append(f"{nom} : texte coupé {m['coupes']}")
        if cap: await n.cap(f"{prefixe}_{nom}")
        return m
    await n.ouvrir()
    m = await mesurer("choix", cap=True)
    await p.click('[data-cible="c50"]'); await p.wait_for_timeout(400)
    m = await mesurer("accueil", cap=True)
    principal = {"Tirer en direct": m["direct"], "Essayer sans caméra": m["essai"]}
    await toucher('#btn-essai', "accueil"); await attendre_compte(n)
    await p.evaluate("window.scrollTo(0, 0)")
    for i in range(3):
        await p.evaluate("document.querySelector('#btn-coup').click()"); await p.wait_for_timeout(1300)
    await p.evaluate("window.scrollTo(0, 0)")
    m = await mesurer("tir", cap=True)
    tir = m
    principal["Terminer"] = m["terminer"]; principal["Tirer un coup"] = m["coup"]
    await toucher('#btn-quitter', "tir"); await p.wait_for_timeout(300)
    m = await mesurer("feuille_quitter", cap=True)
    fq = m
    await toucher('.feuille [data-action="continuer"]', "feuille_quitter"); await p.wait_for_timeout(200)
    await toucher('#btn-terminer', "tir"); await p.wait_for_timeout(900)
    m = await mesurer("resultat", cap=True)
    principal["Nouvelle série"] = m["nouvelle"]
    await toucher('#btn-arme', "resultat"); await p.wait_for_timeout(300)
    m = await mesurer("feuille_arme", cap=True)
    fa = m
    await toucher('.feuille [data-action="garder"]', "feuille_arme"); await p.wait_for_timeout(400)
    m = await mesurer("resultat_arme")
    await n.ouvrir("#/progression"); m = await mesurer("progression")
    await n.ouvrir("#/materiel"); m = await mesurer("materiel")
    return {"pb": pb, "tir": tir, "principal": principal, "fq": fq, "fa": fa}

async def d1_tailles():
    for (w, h, mobile) in [(320, 568, True), (360, 640, True), (390, 844, True), (430, 932, True), (568, 320, True), (667, 375, True), (844, 390, True), (932, 430, True), (768, 1024, True), (1024, 768, False), (1280, 720, False), (1366, 768, False), (1280, 800, False), (1440, 900, False), (1920, 1080, False)]:
        async with Nav(largeur=w, hauteur=h, mobile=mobile) as n:
            r = await ecrans(n, f"{w}x{h}", f"e4_{w}x{h}")
            t = r["tir"]
            note(f"D1 {w}×{h} : aucun débordement horizontal sur les 9 écrans", not r["pb"], " ; ".join(r["pb"]) if r["pb"] else "choix, accueil, tir, feuille quitter, résultat, feuille arme, résultat avec arme, progression, matériel")
            note(f"D1 {w}×{h} : pendant le tir, « Terminer » visible sans défiler", bool(t["terminer"] and t["terminer"]["dans"]), f"Terminer {t['terminer']} ; Tirer un coup {t['coup']} ; Annuler {t['defaire']} ; image {t['vue']} ; consigne {t['consigne']} ; hauteur de page {t['sh']} pour {t['vh']}")
            autres = {k: v for k, v in (("image", t["vue"]), ("consigne", t["consigne"]), ("compteur", t["nombre"]), ("croix", t["quitter"]), ("Tirer un coup", t["coup"]), ("Annuler", t["defaire"])) if not (v and v["dans"])}
            note(f"D1 {w}×{h} : pendant le tir, image, consigne, compteur, croix et boutons tous visibles sans défiler", not autres, f"hors de l'écran ou absents : {autres}" if autres else f"image {t['vue']['w']}×{round(t['vue']['h'])} px")
            petits = {k: v["h"] for k, v in r["principal"].items() if v and v["h"] < 56}
            note(f"D1 {w}×{h} : boutons d'action principale d'au moins 56 px de haut", not petits, f"trop bas : {petits}" if petits else str({k: v['h'] for k, v in r['principal'].items() if v}))
            fb = r["fq"]["feuilleBoutons"] + r["fa"]["feuilleBoutons"]
            note(f"D1 {w}×{h} : feuilles (quitter, arme) entières à l'écran", bool(r["fq"]["feuille"] and r["fq"]["feuille"]["dans"] and r["fa"]["feuille"] and r["fa"]["feuille"]["dans"]), f"quitter {r['fq']['feuille']} ; arme {r['fa']['feuille']} ; hauteurs des boutons {fb}")

async def d2_zoom():
    # a) taille de texte du navigateur doublée (police de base 32 px au lieu de 16)
    async def double(p): await p.evaluate("document.documentElement.style.fontSize = '200%'")
    for (w, h) in [(390, 844), (320, 568)]:
        async with Nav(largeur=w, hauteur=h) as n:
            r = await ecrans(n, "zoom", f"e4_texte200_{w}x{h}", zoom=double)
            t = r["tir"]
            base = await n.page.evaluate("getComputedStyle(document.body).fontSize")
            note(f"D2a texte à 200 % ({w}×{h}, police de base doublée) : aucun débordement", not r["pb"], (" ; ".join(r["pb"]) if r["pb"] else "") + f" (taille du texte courant : {base})")
            note(f"D2a texte à 200 % ({w}×{h}) : « Terminer » visible sans défiler pendant le tir", bool(t["terminer"] and t["terminer"]["dans"]), f"Terminer {t['terminer']} ; image {t['vue']} ; page {t['sh']} px pour {t['vh']}")
    # b) zoom de la page à 200 % : équivaut à un écran deux fois plus petit
    async with Nav(largeur=195, hauteur=422, device_scale_factor=4) as n:
        r = await ecrans(n, "zoompage", "e4_page200_195x422")
        t = r["tir"]
        note("D2b zoom de page à 200 % sur 390×844 (écran équivalent 195×422) : aucun débordement", not r["pb"], " ; ".join(r["pb"]))
        note("D2b zoom de page à 200 % : « Terminer » visible sans défiler pendant le tir", bool(t["terminer"] and t["terminer"]["dans"]), f"Terminer {t['terminer']} ; image {t['vue']} ; page {t['sh']} px pour {t['vh']}")

CONTRASTE = """() => {
  const lum = (c) => { const v = c.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const rgba = (s) => { const m = s.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(/[ ,\\/]+/).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const fond = (el) => { let pile = []; for (let x = el; x; x = x.parentElement) { const c = rgba(getComputedStyle(x).backgroundColor); if (c && c[3] > 0) { pile.push(c); if (c[3] >= 1) break; } } let base = [255, 255, 255]; for (const c of pile.reverse()) base = base.map((b, i) => b * (1 - c[3]) + c[i] * c[3]); return base; };
  const out = [];
  for (const el of document.querySelectorAll('#appli h1, #appli h2, #appli p, #appli span, #appli button, #appli a, #appli small, .voile h2, .voile p, .voile label, .voile button, .voile select, .voile input')) {
    const r = el.getBoundingClientRect(); if (!r.width || !r.height || el.closest('[hidden]') || el.closest('svg')) continue;
    const propre = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()); if (!propre) continue;
    const s = getComputedStyle(el); const c = rgba(s.color); if (!c) continue; const f = fond(el);
    const cc = c.slice(0, 3).map((v, i) => v * c[3] + f[i] * (1 - c[3]));
    const l1 = lum(cc), l2 = lum(f); const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const px = parseFloat(s.fontSize), gras = parseInt(s.fontWeight) >= 700; const grand = px >= 24 || (gras && px >= 18.66);
    out.push({ t: el.innerText.trim().slice(0, 34), ratio: Math.round(ratio * 100) / 100, px, seuil: grand ? 3 : 4.5 });
  }
  return { fondPage: getComputedStyle(document.body).backgroundColor, fondAppli: getComputedStyle(document.querySelector('#appli main')).backgroundColor, faibles: out.filter(o => o.ratio < o.seuil), n: out.length, mini: out.length ? Math.min(...out.map(o => o.ratio)) : null };
}"""

async def d3_sombre_et_animations():
    bilan = {}
    for schema in ("light", "dark"):
        async with Nav(color_scheme=schema) as n:
            p = n.page
            await n.ouvrir(); c0 = await p.evaluate(CONTRASTE)
            await p.click('[data-cible="c50"]'); await p.wait_for_timeout(400); c1 = await p.evaluate(CONTRASTE)
            await n.cap(f"e4_{schema}_accueil")
            await p.click('#btn-essai'); await attendre_compte(n); await tirer(n, 3); c2 = await p.evaluate(CONTRASTE)
            await n.cap(f"e4_{schema}_tir")
            await p.click('#btn-terminer'); await p.wait_for_timeout(900); c3 = await p.evaluate(CONTRASTE)
            await n.cap(f"e4_{schema}_resultat")
            await p.click('#btn-arme'); await p.wait_for_timeout(300); c4 = await p.evaluate(CONTRASTE)
            await n.cap(f"e4_{schema}_feuille_arme")
            await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(400)
            await n.ouvrir("#/progression"); c5 = await p.evaluate(CONTRASTE)
            faibles = []
            for nom, c in (("choix", c0), ("accueil", c1), ("tir", c2), ("résultat", c3), ("feuille arme", c4), ("progression", c5)):
                for f in c["faibles"]: faibles.append(f"{nom} « {f['t']} » {f['ratio']}:1 (seuil {f['seuil']}, {f['px']} px)")
            bilan[schema] = {"fond": c1["fondPage"], "fondAppli": c1["fondAppli"], "faibles": faibles, "n": sum(c["n"] for c in (c0, c1, c2, c3, c4, c5))}
            nomfr = "clair" if schema == "light" else "sombre"
            note(f"D3 thème {nomfr} du système : textes lisibles (contraste 4,5:1, ou 3:1 pour les grands textes)", not faibles, f"{bilan[schema]['n']} textes mesurés ; fond de page {c1['fondPage']} ; " + (" ; ".join(faibles[:8]) if faibles else "aucun texte sous le seuil"))
    note("D3 l'appli suit-elle le mode sombre du système ?", None, f"fond en clair : {bilan['light']['fond']} ; fond en sombre : {bilan['dark']['fond']}" + (" -> l'appli reste en clair, pas de thème sombre" if bilan['light']['fond'] == bilan['dark']['fond'] else " -> thème sombre appliqué"))
    for rm in ("no-preference", "reduce"):
        async with Nav(reduced_motion=rm) as n:
            p = n.page
            await choisir(n); await essai(n); await tirer(n, 1)
            a = await p.evaluate("(() => { const s = getComputedStyle(document.querySelector('#nombre')); return { classe: document.querySelector('#nombre').className, anim: s.animationName, duree: s.animationDuration }; })()")
            await p.click('#btn-quitter'); await p.wait_for_timeout(50)
            f = await p.evaluate("(() => { const s = getComputedStyle(document.querySelector('.feuille')); const v = getComputedStyle(document.querySelector('.voile')); const b = getComputedStyle(document.querySelector('.feuille button')); return { feuille: s.animationName + ' ' + s.animationDuration + ' / ' + s.transitionDuration, voile: v.animationName + ' ' + v.animationDuration, bouton: b.transitionDuration }; })()")
            regle = await p.evaluate("[...document.styleSheets].flatMap(s => [...s.cssRules]).filter(r => r.media && /prefers-reduced-motion/.test(r.media.mediaText)).length")
            if rm == "reduce":
                durees = [a["duree"], f["feuille"], f["voile"], f["bouton"]]
                longue = any(float(x) > 0.02 for d in durees for x in re.findall(r"([\d.]+)s", d))
                note("D4 animations réduites : plus aucune animation ni transition longue", not longue, f"compteur {a} ; feuille {f} ; règles « prefers-reduced-motion » dans la feuille de style : {regle}")
            else:
                note("D4 (repère) animations en réglage normal", None, f"compteur {a} ; feuille {f}")

async def d5_clavier():
    async with Nav(largeur=1280, hauteur=800, mobile=False) as n:
        p = n.page
        FOCUS = "(() => { const el = document.activeElement; if (!el || el === document.body) return null; const s = getComputedStyle(el); return { tag: el.tagName, id: el.id, t: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 30), contour: s.outlineStyle + ' ' + s.outlineWidth + ' ' + s.outlineColor, ombre: s.boxShadow.slice(0, 50), visible: el.matches(':focus-visible') }; })()"
        await n.ouvrir()
        # choix de la cible au clavier
        vus = []
        for i in range(12):
            await p.keyboard.press('Tab'); f = await p.evaluate(FOCUS)
            if f: vus.append(f)
            if f and 'C50' in f["t"]: break
        sans = [v for v in vus if v["contour"].startswith('none') and v["ombre"] in ('none', '')]
        note("D5a choix de la cible : chaque élément atteint par Tab a un focus visible", bool(vus) and not sans, f"{len(vus)} éléments ; sans marque de focus : {sans[:3]} ; exemple : {vus[-1] if vus else None}")
        await n.cap("e4_clavier_focus_choix")
        await p.keyboard.press('Enter'); await p.wait_for_timeout(500)
        e = await n.etat()
        note("D5b Entrée sur une cible la choisit", e["route"] == "#/tir" and e["cible"] == "c50", json.dumps(e, ensure_ascii=False))
        f0 = await p.evaluate("document.activeElement && (document.activeElement.tagName + ':' + document.activeElement.innerText.slice(0, 20))")
        ordre = []
        for i in range(10):
            await p.keyboard.press('Tab'); f = await p.evaluate(FOCUS)
            if f: ordre.append(f)
            if f and f["id"] == "btn-essai": break
        sans = [v for v in ordre if v["contour"].startswith('none') and v["ombre"] in ('none', '')]
        note("D5c accueil : ordre de tabulation logique jusqu'à « Essayer sans caméra », focus visible", bool(ordre) and ordre[-1]["id"] == "btn-essai" and not sans, f"focus après changement d'écran : {f0} ; ordre : {[o['t'] or o['id'] for o in ordre]} ; sans marque : {sans[:2]}")
        await n.cap("e4_clavier_focus_accueil")
        await p.keyboard.press('Enter'); await attendre_compte(n)
        # pendant le tir
        ordre = []
        for i in range(8):
            await p.keyboard.press('Tab'); f = await p.evaluate(FOCUS)
            if f: ordre.append(f)
            if f and f["id"] == "btn-coup": break
        note("D5d tir : « Tirer un coup » atteint au clavier", bool(ordre) and ordre[-1]["id"] == "btn-coup", f"ordre : {[o['t'] or o['id'] for o in ordre]}")
        await p.keyboard.press('Space'); await p.wait_for_timeout(1500)
        await p.keyboard.press('Enter'); await p.wait_for_timeout(1500)
        note("D5e Espace puis Entrée sur « Tirer un coup » : 2 impacts", (await nb(n)) == 2, f"{await nb(n)} impacts")
        # croix -> feuille : focus piégé, Échap ferme, focus rendu
        await p.focus('#btn-quitter'); await p.keyboard.press('Enter'); await p.wait_for_timeout(300)
        dedans = []
        for i in range(7):
            f = await p.evaluate("(() => { const el = document.activeElement; return { dans: !!el.closest('.feuille'), t: el.innerText.trim().slice(0, 28) }; })()")
            dedans.append(f); await p.keyboard.press('Tab')
        role = await p.evaluate("(() => { const f = document.querySelector('.feuille'); return f.getAttribute('role') + ' modal=' + f.getAttribute('aria-modal') + ' titre=' + (document.getElementById(f.getAttribute('aria-labelledby')) || {}).innerText; })()")
        note("D5f feuille « Quitter » : le focus reste dans la feuille (7 tabulations)", all(d["dans"] for d in dedans), f"{[d['t'] for d in dedans]} ; {role}")
        note("D5f2 feuille « Quitter » : le premier bouton qui reçoit le focus", None, f"premier focus : « {dedans[0]['t']} » (Entrée tapée par réflexe = cette action)")
        await p.keyboard.press('Escape'); await p.wait_for_timeout(300)
        f = await p.evaluate(FOCUS)
        note("D5g Échap ferme la feuille et rend le focus à la croix ; le tir continue", await p.locator('.feuille').count() == 0 and f and f["id"] == "btn-quitter" and (await nb(n)) == 2, str(f))
        # terminer au clavier
        await p.focus('#btn-terminer'); await p.keyboard.press('Enter'); await p.wait_for_timeout(900)
        e = await n.etat(); f = await p.evaluate("document.activeElement.tagName + ':' + document.activeElement.innerText.slice(0, 20)")
        note("D5h « Terminer » au clavier ouvre le résultat, focus sur le titre", e["route"].startswith("#/serie/") and f.startswith("H1"), f)
        # feuille arme au clavier
        await p.focus('#btn-arme'); await p.keyboard.press('Enter'); await p.wait_for_timeout(300)
        f = await p.evaluate("document.activeElement.id")
        note("D5i feuille de l'arme : le focus va au premier champ", f == "arme-clic", f)
        lab = await p.evaluate("[...document.querySelectorAll('.feuille select, .feuille input')].map(el => el.id + ':' + ((document.querySelector('label[for=' + el.id + ']') || {}).innerText || 'SANS ÉTIQUETTE'))")
        note("D5j feuille de l'arme : chaque champ a son étiquette", all('SANS' not in x for x in lab), str(lab))
        await p.keyboard.press('Escape'); await p.wait_for_timeout(200)
        # navigation par onglets au clavier
        img = await p.evaluate("(() => { const c = document.querySelector('#trace svg'); return c.getAttribute('role') + ' / ' + c.getAttribute('aria-label'); })()")
        note("D5k le tracé du résultat a un texte de remplacement", "Tracé des 2 impacts" in img, img)
        note("D5 aucune erreur de console au clavier", not n.logs, str(n.logs)[:200])
    # aria-pressed à la première ouverture
    async with Nav() as n:
        await n.ouvrir()
        v = await n.page.evaluate("[...new Set([...document.querySelectorAll('[data-cible]')].map(b => b.getAttribute('aria-pressed')))]")
        note("D5l première ouverture : attribut aria-pressed des cibles valide (true ou false)", all(x in ("true", "false") for x in v), f"valeurs trouvées : {v}")

async def main():
    import sys
    if len(sys.argv) > 1:
        for nom in sys.argv[1:]: await globals()[nom]()
        sauver("e4_resultats_" + "_".join(sys.argv[1:]) + ".json"); return
    await d1_tailles()
    await d2_zoom()
    await d3_sombre_et_animations()
    await d5_clavier()
    sauver("e4_resultats.json")
asyncio.run(main())
