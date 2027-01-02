# Lot F : petit écran, très gros texte, clavier seul, noms et rôles, contrastes.
import sys; sys.path.insert(0, '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5')
from outils import *

L = 'F'
MESURE = """() => { const v = document.querySelector('#minuteur-cours') || document.querySelector('.feuille') || document.querySelector('main');
  const cl = (el) => { const r = el.getBoundingClientRect(); return { haut: Math.round(r.top), bas: Math.round(r.bottom), gauche: Math.round(r.left), droite: Math.round(r.right), l: Math.round(r.width), h: Math.round(r.height) }; };
  const coupes = [...v.querySelectorAll('h1, h2, p, button, span, label, li')].filter(el => el.offsetParent && !el.classList.contains('hors-vue') && (el.scrollWidth > el.clientWidth + 1) && getComputedStyle(el).overflow !== 'visible').map(el => (el.id || el.className || el.tagName) + ' ' + el.scrollWidth + '/' + el.clientWidth);
  const dehors = [...v.querySelectorAll('h1, p, button')].filter(el => el.offsetParent && !el.classList.contains('hors-vue')).map(el => ({ q: el.id || el.textContent.slice(0, 14), ...cl(el) })).filter(x => x.droite > innerWidth + 1 || x.gauche < -1);
  const petits = [...v.querySelectorAll('button, a, select, input:not(.hors-vue)')].filter(el => el.offsetParent).map(el => ({ q: el.id || el.textContent.slice(0, 14), ...cl(el) })).filter(x => x.h < 44 || x.l < 44).map(x => x.q + ' ' + x.l + '×' + x.h);
  const dernier = [...v.querySelectorAll('button')].filter(el => el.offsetParent).pop();
  return { page: document.documentElement.scrollWidth, fenetre: innerWidth, hauteurPage: document.documentElement.scrollHeight, hauteurFenetre: innerHeight, defilable: getComputedStyle(document.documentElement).overflowY + '/' + getComputedStyle(document.body).overflowY + '/' + (v.id === 'minuteur-cours' ? getComputedStyle(v).overflowY + ' ' + v.scrollHeight + '/' + v.clientHeight + ' ' + getComputedStyle(v).position : ''),
    coupes, dehors, petits, dernierBouton: dernier ? { q: dernier.textContent, ...cl(dernier) } : null }; }"""


def atteignable(p):
    """Le dernier bouton de l'écran peut-il être amené dans la fenêtre (en faisant défiler) ?"""
    return p.evaluate("""() => { const v = document.querySelector('#minuteur-cours') || document.querySelector('.feuille') || document.querySelector('main'); const b = [...v.querySelectorAll('button')].filter(el => el.offsetParent).pop(); if (!b) return null;
      b.scrollIntoView({ block: 'end' }); const r = b.getBoundingClientRect(); const el = document.elementFromPoint(r.left + r.width / 2, Math.min(innerHeight - 2, r.top + r.height / 2));
      return { bas: Math.round(r.bottom), fenetre: innerHeight, touche: !!el && (el === b || b.contains(el)) }; }""")


def passer_a(s, cond):
    p = s.page
    for _ in range(200):
        m = s.m()
        if cond(m): return m
        if m['attente'] is None:
            if p.query_selector('#btn-min-passer'): p.evaluate("document.querySelector('#btn-min-passer').click()")
            else: s.avancer(int(m['reste_ms']) + 60)
        else:
            if m['attente'] == 'gongs' and not m['valide']: p.evaluate("document.querySelector('#btn-gongs-valider').click()")
            p.evaluate("document.querySelector('#btn-min-suite').click()")
        p.wait_for_timeout(25)


with sync_playwright() as pw:
    for (w, h, gros) in [(320, 568, False), (320, 568, True), (390, 844, True)]:
        nom = f"{w} × {h}{', texte à 200 %' if gros else ''}"; suf = f"{w}{'_200' if gros else ''}"
        s = S(pw, w=w, h=h); p = s.ouvrir()
        if gros: p.add_style_tag(content=GROS); p.wait_for_timeout(100)
        m = p.evaluate(MESURE)
        note(L, f'{nom} : liste du minuteur sans débordement en largeur', m['page'] <= w + 1 and not m['dehors'], f"page {m['page']} px ; {m['dehors'][:3]}"); s.cap(f'F_liste_{suf}', pleine=True)
        p.evaluate("document.querySelector('[data-epreuve=\"821\"]').click()"); p.wait_for_selector('.feuille [data-action="demarrer"]'); m = p.evaluate(MESURE); a = atteignable(p)
        note(L, f'{nom} : feuille de l\'épreuve, largeur tenue, dernier bouton atteignable', m['page'] <= w + 1 and not m['dehors'] and a and a['touche'], f"{m['dehors'][:2]} ; {a}")
        p.evaluate("document.querySelector('.feuille [data-action=\"demarrer\"]').click()"); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(80)
        m = p.evaluate(MESURE); a = atteignable(p); s.cap(f'F_preparation_{suf}')
        note(L, f'{nom} : plein écran « PRÉPARATION 5:00 », rien ne dépasse en largeur, « Arrêter » atteignable', m['page'] <= w + 1 and not m['dehors'] and not m['coupes'] and a['touche'], f"page {m['page']} × {m['hauteurPage']} (fenêtre {w} × {h}) ; hors écran : {m['dehors'][:3]} ; coupés : {m['coupes'][:3]} ; dernier bouton : {a} ; défilement : {m['defilable']}")
        passer_a(s, lambda m: m['mot'] == 'ATTENTION'); p.wait_for_timeout(60); m = p.evaluate(MESURE); a = atteignable(p)
        note(L, f'{nom} : plein écran « ATTENTION », largeur tenue, boutons atteignables', m['page'] <= w + 1 and not m['dehors'] and a['touche'], f"hors écran : {m['dehors'][:3]} ; {a}")
        passer_a(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); p.wait_for_timeout(60)
        m = p.evaluate(MESURE); a = atteignable(p); s.cap(f'F_gongs_{suf}', pleine=True)
        gongs = p.evaluate("[...document.querySelectorAll('[data-gong]')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.width), Math.round(r.height)]; })")
        hors = [g for g in gongs if g[0] < 0 or g[1] > w + 1]; mini = min(min(g[2], g[3]) for g in gongs)
        note(L, f'{nom} : saisie des 10 gongs du 821, tous dans l\'écran, assez grands (44 px), « Valider » et « Arrêter » atteignables', not hors and mini >= 44 and m['page'] <= w + 1 and a['touche'], f"gongs hors écran : {len(hors)} ; plus petit côté : {mini} px ; page {m['page']} × {m['hauteurPage']} ; {a} ; petits : {m['petits'][:4]}")
        p.evaluate("document.querySelector('#btn-gongs-valider').click()"); p.wait_for_selector('#btn-min-suite')
        passer_a(s, lambda m: m['mot'] == 'TIREZ' and m['i'] > 9); m = p.evaluate(MESURE); s.cap(f'F_tirez_{suf}')
        note(L, f'{nom} : plein écran « TIREZ », mot et temps entiers', m['page'] <= w + 1 and not m['dehors'] and not m['coupes'], f"{m['dehors'][:3]} {m['coupes'][:3]}")
        passer_a(s, lambda m: m is None or (m['mot'] == 'STOP' and m['i'] == m['n'] - 1)); p.evaluate("document.querySelector('#btn-gongs-valider') && document.querySelector('#btn-gongs-valider').click()"); p.wait_for_timeout(60); p.evaluate("document.querySelector('#btn-min-suite').click()"); p.wait_for_selector('#btn-match-garder')
        m = p.evaluate(MESURE); a = atteignable(p); s.cap(f'F_resultat_{suf}', pleine=True)
        note(L, f'{nom} : résultat du match, largeur tenue, « Ne pas garder » atteignable', m['page'] <= w + 1 and not m['dehors'] and a['touche'], f"{m['dehors'][:3]} ; {a}")
        p.evaluate("document.querySelector('#btn-match-jeter').click()"); p.wait_for_selector('#liste-epreuves')
        p.evaluate("document.querySelector('#btn-sons').click()"); p.wait_for_selector('#son-fichier'); m = p.evaluate(MESURE); a = atteignable(p); s.cap(f'F_sons_{suf}')
        note(L, f'{nom} : feuille « Sons », largeur tenue, « Fermer » atteignable', m['page'] <= w + 1 and not m['dehors'] and a['touche'], f"{m['dehors'][:3]} ; {a}")
        p.keyboard.press('Escape'); p.wait_for_timeout(80)
        p.evaluate("document.querySelector('#btn-programme-ajouter').click()"); p.wait_for_selector('#prog-nom'); m = p.evaluate(MESURE); a = atteignable(p); s.cap(f'F_programme_{suf}')
        note(L, f'{nom} : feuille « Nouveau programme », largeur tenue, « Annuler » atteignable', m['page'] <= w + 1 and not m['dehors'] and a['touche'], f"{m['dehors'][:3]} ; {a}")
        note(L, f'{nom} : console', not s.logs, s.logs[:3])
        s.fermer()

    # ---------- Clavier seul ----------
    s = S(pw, has_touch=False, is_mobile=False); p = s.ouvrir()
    p.focus('[data-epreuve="821"]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille')
    f0 = p.evaluate("document.activeElement.textContent"); ordre = []
    for _ in range(4): p.keyboard.press('Tab'); ordre.append(p.evaluate("document.activeElement.closest('.feuille') ? document.activeElement.textContent : 'HORS FEUILLE'"))
    note(L, 'clavier : Entrée ouvre la feuille de l\'épreuve, le focus y entre et y reste (4 tabulations)', f0 == "Démarrer l'épreuve" and 'HORS FEUILLE' not in ordre, f'{f0} → {ordre}')
    p.keyboard.press('Escape'); p.wait_for_timeout(100); retour = p.evaluate("document.activeElement.dataset.epreuve || document.activeElement.tagName")
    note(L, 'clavier : Échap ferme la feuille et rend le focus au bouton d\'origine', p.query_selector('.voile') is None and retour == '821', retour)
    p.keyboard.press('Enter'); p.wait_for_selector('.feuille'); p.keyboard.press('Enter'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(80)
    actif = p.evaluate("document.activeElement.id"); vus = []
    for _ in range(4): p.keyboard.press('Tab'); vus.append(p.evaluate("document.activeElement.id || document.activeElement.tagName"))
    note(L, 'clavier : en plein écran le focus est sur le mot, puis Tab atteint Pause, Passer, Arrêter', actif == 'min-mot' and vus[:3] == ['btn-min-pause', 'btn-min-passer', 'btn-min-arreter'], f'{actif} → {vus}')
    # passer au clavier jusqu'aux gongs, noter où est le focus après chaque geste
    perdu = []
    def touche_sur(ident, touche='Enter'):
        p.focus('#' + ident); p.keyboard.press(touche); p.wait_for_timeout(80)
        a = p.evaluate("document.activeElement === document.body ? 'PERDU (body)' : (document.activeElement.id || document.activeElement.tagName)")
        if a.startswith('PERDU'): perdu.append(ident)
        return a
    f1 = touche_sur('btn-min-passer')        # préparation → chargez
    f2 = touche_sur('btn-min-passer')        # chargez → attention
    s.avancer(37100); p.wait_for_timeout(80)  # attention + tirez → stop (essais)
    f3 = p.evaluate("document.activeElement === document.body ? 'PERDU (body)' : (document.activeElement.id || document.activeElement.tagName)")
    f4 = touche_sur('btn-min-suite'); f5 = touche_sur('btn-min-passer'); s.avancer(37100); p.wait_for_timeout(80)
    p.focus('[data-gong="5"]'); p.keyboard.press('Space'); p.keyboard.press('Tab'); p.keyboard.press('Enter'); p.wait_for_timeout(60)
    etat_g = p.evaluate("[...document.querySelectorAll('[data-gong]')].map(b => b.getAttribute('aria-pressed'))")
    f6 = touche_sur('btn-gongs-valider'); m = s.m()
    note(L, 'clavier : gongs cochés avec Espace et Entrée, validés avec Entrée', etat_g[:2] == ['true', 'true'] and m['valide'] and sum(m['series'][0]['tombes']) == 2, f'{etat_g}')
    note(L, 'clavier : où va le focus après chaque geste (passer, passer, fin de tir, série suivante, passer, valider) ?', not perdu and 'PERDU' not in f3, f'{[f1, f2, f3, f4, f5, f6]} ; focus perdu après : {perdu}')
    # ---------- Noms et rôles ----------
    r = p.evaluate("""() => { const v = document.querySelector('#minuteur-cours'), a = document.querySelector('#min-annonce'), t = document.querySelector('#min-temps');
      return { main: v.tagName, h1: document.querySelectorAll('#minuteur-cours h1').length, annonce: [a.getAttribute('role'), a.getAttribute('aria-live'), a.textContent], temps_cache: t.getAttribute('aria-hidden'), titre: document.title,
               sans_nom: [...v.querySelectorAll('button')].filter(b => !(b.textContent.trim() || b.getAttribute('aria-label'))).length, lang: document.documentElement.lang }; }""")
    note(L, 'lecteur d\'écran : plein écran = un « main », un titre, une annonce vivante (« STOP. Tir interdit. »), aucun bouton sans nom, page en français', r['main'] == 'MAIN' and r['h1'] == 1 and r['annonce'][0] == 'status' and r['annonce'][1] == 'assertive' and 'Tir interdit' in r['annonce'][2] and r['sans_nom'] == 0 and r['lang'] == 'fr', r)
    note(L, 'lecteur d\'écran : le temps restant est caché (aria-hidden) et jamais annoncé ; l\'annonce ne dit ni la série ni la durée', 'constat', f"temps aria-hidden = {r['temps_cache']} ; annonce : « {r['annonce'][2]} »")
    p.focus('#btn-gongs-corriger'); p.keyboard.press('Enter'); p.wait_for_timeout(60)
    g = p.evaluate("(() => { const z = document.querySelector('#gongs'); return { role: z.getAttribute('role'), nom: document.getElementById(z.getAttribute('aria-labelledby')).textContent, boutons: [...z.querySelectorAll('button')].map(b => b.getAttribute('aria-label') + ' ' + b.getAttribute('aria-pressed')).slice(0, 2) }; })()")
    note(L, 'lecteur d\'écran : les gongs forment un groupe nommé, chaque gong dit son rang, sa distance et son état', g['role'] == 'group' and 'touche les gongs tombés' in g['nom'] and g['boutons'][0] == 'Gong 1 à 50 m true', g)
    p.focus('#btn-min-arreter'); p.keyboard.press('Enter'); p.keyboard.press('Enter'); p.wait_for_selector('#btn-match-garder')
    foc = p.evaluate("document.activeElement.tagName + ' ' + document.activeElement.textContent.slice(0, 30)")
    lab = p.evaluate("[...document.querySelectorAll('#form-match input')].map(i => !!document.querySelector('label[for=\"' + i.id + '\"]'))")
    note(L, 'lecteur d\'écran : sur le résultat le focus va au titre, chaque champ a son étiquette', foc.startswith('H1') and all(lab), f'{foc} {lab}')
    p.evaluate("document.querySelector('#btn-match-jeter').click()"); p.wait_for_selector('#liste-epreuves')
    nav = p.evaluate("[...document.querySelectorAll('nav.onglets a')].map(a => a.textContent.trim() + ':' + (a.getAttribute('aria-current') || '-'))")
    note(L, 'barre d\'onglets : quatre onglets, « Minuteur » marqué comme l\'onglet courant', len(nav) == 4 and 'Minuteur:page' in nav, nav)
    p.focus('#btn-sons'); p.keyboard.press('Enter'); p.wait_for_selector('#son-fichier')
    d = p.evaluate("(() => { const f = document.querySelector('.feuille'); return { role: f.getAttribute('role'), modal: f.getAttribute('aria-modal'), nom: document.getElementById(f.getAttribute('aria-labelledby')).textContent, selects: [...f.querySelectorAll('select')].map(x => !!f.querySelector('label[for=\"' + x.id + '\"]')), ecouter: [...f.querySelectorAll('[data-action^=ecouter]')].map(b => b.getAttribute('aria-label')), fichier: [document.querySelector('#son-fichier').tabIndex, document.querySelector('#son-fichier').getAttribute('aria-hidden')] }; })()")
    note(L, 'feuille « Sons » : dialogue nommé, chaque liste a son étiquette, chaque « Écouter » dit de quel commandement', d['role'] == 'dialog' and d['modal'] == 'true' and all(d['selects']) and all(x and 'Écouter le son de' in x for x in d['ecouter']), d)
    note(L, 'clavier et lecteur d\'écran : console', not s.logs, s.logs[:3])
    s.fermer()

    # ---------- Contrastes ----------
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821')
    CONTR = """() => { const fondDe = (el) => { for (let x = el; x; x = x.parentElement) { const b = getComputedStyle(x).backgroundColor; const m = b.match(/[\\d.]+/g); if (m && (m.length < 4 || Number(m[3]) > 0.99)) return b; } return 'rgb(255, 255, 255)'; };
      return [...document.querySelectorAll('#minuteur-cours *')].filter(el => el.offsetParent && !el.classList.contains('hors-vue') && [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(el => ({ q: (el.id || el.className || el.tagName) + ' « ' + el.textContent.trim().slice(0, 16) + ' »', couleur: getComputedStyle(el).color, fond: fondDe(el), taille: parseFloat(getComputedStyle(el).fontSize), gras: Number(getComputedStyle(el).fontWeight) >= 700,
        bord: getComputedStyle(el).borderTopWidth !== '0px' ? getComputedStyle(el).borderTopColor : null })); }"""
    pires = {}
    def mesurer(nom):
        faibles = []; mini = 99
        for x in p.evaluate(CONTR):
            c = contraste(rgb(x['couleur'])[0], rgb(x['fond'])[0]); seuil = 3 if (x['taille'] >= 24 or (x['taille'] >= 18.66 and x['gras'])) else 4.5
            mini = min(mini, c)
            if c < seuil: faibles.append(f"{x['q']} {c:.2f} (seuil {seuil})")
        pires[nom] = (round(mini, 2), faibles)
    mesurer('rouge, préparation')
    passer_a(s, lambda m: m['mot'] == 'TIREZ'); p.wait_for_timeout(50); mesurer('vert, tirez')
    p.evaluate("document.querySelector('#btn-min-pause').click()"); p.wait_for_timeout(50); mesurer('sombre, pause'); p.evaluate("document.querySelector('#btn-min-reprendre').click()")
    passer_a(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); p.tap('[data-gong="0"]'); p.wait_for_timeout(50); mesurer('rouge, gongs')
    bord_gong = p.evaluate("(() => { const b = document.querySelector('[data-gong=\"1\"]'); const c = getComputedStyle(b); return [c.borderTopColor, c.backgroundColor, c.color, c.borderTopWidth]; })()")
    p.tap('#btn-min-arreter'); p.wait_for_timeout(50); mesurer('rouge, arrêt à confirmer')
    note(L, 'contrastes du texte sur fond rouge, vert et sombre (4,5 pour le texte courant, 3 pour le grand texte)', all(not v[1] for v in pires.values()), ' ; '.join(f"{k} : plus faible {v[0]}{' ; sous le seuil : ' + str(v[1][:3]) if v[1] else ''}" for k, v in pires.items()))
    cg = contraste(rgb(bord_gong[0])[0], (179, 32, 44))
    note(L, 'gong non coché : bord et chiffre lisibles sur le rouge (3 au moins pour le bord)', cg >= 3, f'bord {bord_gong[0]} épaisseur {bord_gong[3]}, contraste {cg:.2f}')
    p.focus('[data-gong="1"]'); foc = p.evaluate("(() => { const c = getComputedStyle(document.activeElement); return [c.outlineStyle, c.outlineWidth, c.outlineColor]; })()")
    note(L, 'repère de focus visible sur fond rouge', foc[0] != 'none' and foc[1] != '0px' and contraste(rgb(foc[2])[0], (179, 32, 44)) >= 3, foc)
    s.fermer()
    sauver('lot_f_resultats.json')
