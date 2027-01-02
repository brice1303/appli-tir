# SECOND PASSAGE. Mêmes 35 cas qu'au premier passage, plus 7 cas pour le nombre de séances « à faire ». Ma lecture de la règle : p2_regle_carnet.py.
# Textes changés à dessein par l'équipe : « dès aujourd'hui », « Attention : la séance du … Il te faudra N séances de plus, et non M »,
# « Cela fait plus de douze mois », « 1er », règle repliée sous « D'où vient cette règle ? », « Confirmer la suppression ».
# Lot C : carnet de tir. La date du jour est fixée par l'horloge de Playwright ; les séances sont saisies par l'écran ;
# ce que l'écran dit est comparé à ma lecture de la règle, calculée à part par force brute (regle_carnet.py).
import traceback
from p2_outils import *
from p2_regle_carnet import *
L = 'C'
KW = dict(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris', device_scale_factor=2)
C, NC = True, False

# (code, titre, date du jour, [(date, contrôlée)]) : les séances sont saisies dans l'ordre écrit ici.
CAS = [
    ('C01', 'aucune séance', '2026-12-27', []),
    ('C02', 'une séance contrôlée', '2026-12-27', [('2026-11-10', C)]),
    ('C03', 'deux séances à deux mois pile (15 janvier, 15 mars)', '2026-04-01', [('2026-01-15', C), ('2026-03-15', C)]),
    ('C04', 'deux mois moins un jour (15 janvier, 14 mars)', '2026-04-01', [('2026-01-15', C), ('2026-03-14', C)]),
    ('C05', 'fin de mois : 31 décembre puis 28 février (année ordinaire)', '2026-03-10', [('2025-12-31', C), ('2026-02-28', C)]),
    ('C06', 'fin de mois : 31 décembre puis 27 février', '2026-03-10', [('2025-12-31', C), ('2026-02-27', C)]),
    ('C07', 'année bissextile : 31 décembre 2023 puis 28 février 2024 (un jour trop tôt)', '2024-03-10', [('2023-12-31', C), ('2024-02-28', C)]),
    ('C08', 'année bissextile : 31 décembre 2023 puis 29 février 2024', '2024-03-10', [('2023-12-31', C), ('2024-02-29', C)]),
    ('C09', 'départ un 29 février : 29 février puis 29 avril 2024', '2024-05-10', [('2024-02-29', C), ('2024-04-29', C)]),
    ('C10', 'départ un 29 février : 29 février puis 28 avril 2024', '2024-05-10', [('2024-02-29', C), ('2024-04-28', C)]),
    ('C11', '31 août puis 31 octobre', '2026-11-05', [('2026-08-31', C), ('2026-10-31', C)]),
    ('C12', '31 août puis 30 octobre', '2026-11-05', [('2026-08-31', C), ('2026-10-30', C)]),
    ('C13', '31 juillet puis 30 septembre (pas de 31 septembre)', '2026-10-05', [('2026-07-31', C), ('2026-09-30', C)]),
    ('C14', 'trois séances espacées de deux mois pile', '2026-06-01', [('2026-01-10', C), ('2026-03-10', C), ('2026-05-10', C)]),
    ('C15', 'cinq séances bien espacées', '2026-10-01', [('2026-01-10', C), ('2026-03-12', C), ('2026-05-15', C), ('2026-07-20', C), ('2026-09-25', C)]),
    ('C16', 'six séances dont deux trop proches, saisies dans le désordre', '2026-08-01', [('2026-05-15', C), ('2026-01-10', C), ('2026-07-20', C), ('2026-02-01', C), ('2026-04-20', C), ('2026-03-12', C)]),
    ('C17', 'deux séances contrôlées le même jour, puis une troisième', '2026-06-01', [('2026-03-10', C), ('2026-03-10', C), ('2026-05-10', C)]),
    ('C18', 'changement d\'année : 20 novembre 2025, 20 janvier et 20 mars 2026', '2026-04-01', [('2025-11-20', C), ('2026-01-20', C), ('2026-03-20', C)]),
    ('C19', 'la plus ancienne a douze mois pile aujourd\'hui (15 juin 2025, vue le 15 juin 2026)', '2026-06-15', [('2025-06-15', C), ('2025-09-01', C), ('2025-12-01', C)]),
    ('C20', 'la même, vue la veille (14 juin 2026)', '2026-06-14', [('2025-06-15', C), ('2025-09-01', C), ('2025-12-01', C)]),
    ('C21', 'la plus ancienne est un 29 février, vue le 27 février de l\'année suivante', '2025-02-27', [('2024-02-29', C), ('2024-05-02', C), ('2024-07-05', C)]),
    ('C22', 'la même, vue le 28 février', '2025-02-28', [('2024-02-29', C), ('2024-05-02', C), ('2024-07-05', C)]),
    ('C23', 'la même, vue le 1er mars', '2025-03-01', [('2024-02-29', C), ('2024-05-02', C), ('2024-07-05', C)]),
    ('C24', 'deux séances de plus de douze mois et une récente', '2026-12-27', [('2024-01-10', C), ('2024-03-10', C), ('2026-11-01', C)]),
    ('C25', 'deux séances non contrôlées seulement', '2026-12-27', [('2026-10-01', NC), ('2026-11-15', NC)]),
    ('C26', 'contrôlées et non contrôlées mêlées ; la dernière pratique est une séance libre', '2026-12-27', [('2026-06-01', C), ('2026-07-15', NC), ('2026-08-05', C), ('2026-12-20', NC)]),
    ('C27', 'deux séances qui comptent, dont une qui sortira des douze mois avant la date annoncée', '2026-12-27', [('2026-01-10', C), ('2026-11-20', C)]),
    ('C28', 'dix mois pile sans pratique (27 février, vu le 27 décembre)', '2026-12-27', [('2026-02-27', NC)]),
    ('C29', 'dix mois moins un jour sans pratique', '2026-12-26', [('2026-02-27', NC)]),
    ('C30', 'dix mois depuis un 30 avril, vus le 28 février', '2027-02-28', [('2026-04-30', NC)]),
    ('C31', 'la même, vue le 27 février', '2027-02-27', [('2026-04-30', NC)]),
    ('C32', 'douze mois pile sans pratique', '2026-12-27', [('2025-12-27', NC)]),
    ('C33', 'plus de douze mois sans pratique (1er octobre 2025, vu le 27 décembre 2026)', '2026-12-27', [('2025-10-01', NC)]),
    ('C34', 'quatre séances : la première et la deuxième à deux mois moins un jour, la troisième et la quatrième bien placées', '2026-09-01', [('2026-01-31', C), ('2026-03-30', C), ('2026-05-31', C), ('2026-07-31', C)]),
    ('C35', 'trois séances à un mois d\'écart', '2026-06-01', [('2026-03-01', C), ('2026-04-01', C), ('2026-05-01', C)]),
    # --- cas ajoutés au second passage : nombre de séances à faire ---
    ('C80', 'une seule séance, vieille de dix mois et demi : elle sortira avant que la troisième compte', '2026-12-27', [('2026-02-10', C)]),
    ('C81', 'une seule séance, récente', '2026-12-27', [('2026-12-01', C)]),
    ('C82', 'deux séances qui comptent, la troisième possible dès aujourd\'hui', '2026-12-27', [('2026-03-01', C), ('2026-06-01', C)]),
    ('C83', 'deux séances qui comptent, la troisième possible plus tard, la première encore valable ce jour-là', '2026-12-27', [('2026-06-01', C), ('2026-12-01', C)]),
    ('C84', 'la première a douze mois pile le premier jour où la troisième peut compter (20 février, 20 décembre)', '2026-12-27', [('2026-02-20', C), ('2026-12-20', C)]),
    ('C85', 'la même avec un jour de marge (21 février, 20 décembre)', '2026-12-27', [('2026-02-21', C), ('2026-12-20', C)]),
    ('C86', 'une séance comptée de dix mois pile, vue un 29 février', '2028-02-29', [('2027-04-29', C)]),
]


def comparer(code, titre, aujourdhui, seances, phrases, alerte_visuelle):
    a, v = attendu([(jour(d), c) for d, c in seances], jour(aujourdhui)), lu(phrases)
    e = ecarts(a, v)
    if (a['alerte'] or a['depasse']) != alerte_visuelle: e.append(f"couleur d'alerte : {alerte_visuelle}")
    note(L, f"{code} {titre}", not e, f"le {aujourdhui} : {phrases}" + (f" ; ÉCARTS : {e}" if e else ''))
    return a, v

try:
    with sync_playwright() as pw:
        nav = pw.chromium.launch(headless=True)
        attentions, passes, depasses, premiers = [], [], [], []
        for code, titre, aujourdhui, seances in CAS:
            s = S(pw, ctx=nav.new_context(**KW), jour=aujourdhui + 'T10:00:00'); p = s.ouvrir(); s.choisir('c50'); s.materiel()
            for d, c in seances:
                if not s.seance(d, c): raise RuntimeError(f"{code} : séance {d} refusée : {p.inner_text('.feuille')[:200]}")
            li = s.listes()
            a, v = comparer(code, titre, aujourdhui, seances, li['carnet'], li['alerte'])
            if len(li['seances']) != len(seances): note(L, f"{code} liste des séances", False, f"{len(li['seances'])} lignes pour {len(seances)} séances saisies")
            if a['attention']: attentions.append(f"{code} (vu le {aujourdhui}) : « {next((x for x in li['carnet'] if x.startswith('Attention : l')), 'PAS D’AVERTISSEMENT')} » ; mon calcul : {a['attention']['n']} séances à faire et non {a['attention']['m']}, trois compteront au plus tôt le {a['fin']}")
            if isinstance(v.get('prochaine'), dt.date) and v['prochaine'] <= jour(aujourdhui): passes.append(f"{code} : vu le {aujourdhui}, « {li['carnet'][1]} »")
            if a['depasse']: depasses.append((code, li['carnet'][-1]))
            premiers += [x for x in li['carnet'] + [y['texte'] for y in li['seances']] if re.search(r'(^|[ (])1 (janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)', x)]
            if code == 'C16': s.cap('C_carnet_six_seances', pleine=True)
            if code == 'C33': s.cap('C_carnet_plus_de_douze_mois', pleine=True)
            if code == 'C27': s.cap('C_carnet_seance_qui_sortira', pleine=True)
            if code == 'C22': s.cap('C_carnet_29_fevrier_vu_le_28', pleine=True)
            # Pour les cas complets : le dernier jour annoncé, puis le lendemain.
            if v['complet'] and v['jusquau'] and v['jusquau'] >= jour(aujourdhui):
                for quand, doit in ((v['jusquau'], True), (v['jusquau'] + dt.timedelta(days=1), False)):
                    p.clock.set_fixed_time(quand.isoformat() + 'T10:00:00'); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.materiel(); w = lu(s.listes()['carnet'])
                    note(L, f"{code}b le {quand} ({'dernier jour annoncé' if doit else 'lendemain du dernier jour annoncé'}) : les 3 séances {'comptent encore' if doit else 'ne comptent plus toutes'}", w['complet'] == doit, f"{s.listes()['carnet'][0]}")
            if s.logs: note(L, f"{code} console", False, str(s.logs[:3]))
            s.ctx.close()
        note(L, 'C40 (défaut I2) quand une séance comptée sortira des douze mois avant la troisième, l\'écran le dit et donne le bon nombre de séances à faire', len(attentions) >= 3 and not any('PAS D’AVERTISSEMENT' in x for x in attentions), f"{len(attentions)} cas : " + ' | '.join(attentions))
        note(L, 'C41 aucune date « à partir du » déjà passée ou égale à aujourd\'hui : l\'écran dit « dès aujourd\'hui »', not passes, ' | '.join(passes) or 'aucun cas')
        note(L, 'C42 (défaut m5) douze mois sans pratique ou plus : l\'écran le dit comme tel, et dit quoi faire', len(depasses) >= 2 and all('Cela fait plus de douze mois : parles-en à ton club avant toute demande.' in x for _, x in depasses), str(depasses))
        note(L, 'C43 le premier du mois s\'écrit « 1er »', not premiers, str(premiers[:4] or 'aucun « 1 » seul devant un nom de mois, dans les phrases et la liste'))

        # --- Modifier, supprimer, saisie refusée ---
        s = S(pw, ctx=nav.new_context(**KW), jour='2026-06-01T10:00:00'); p = s.ouvrir(); s.choisir('c50'); s.materiel()
        for d in ('2026-01-10', '2026-03-10', '2026-05-10'): s.seance(d, C, 'Stand')
        li = s.listes(); ordre = [x['texte'] for x in li['seances']]
        note(L, 'C50 liste des séances : de la plus récente à la plus ancienne, lieu et étiquette « Contrôlée »', ordre == ['10 mai 2026 Stand Contrôlée', '10 mars 2026 Stand Contrôlée', '10 janvier 2026 Stand Contrôlée'], str(ordre))
        p.tap(f"[data-seance=\"{li['seances'][1]['id']}\"]"); p.wait_for_selector('#seance-date'); pre = (p.input_value('#seance-date'), p.input_value('#seance-lieu'), p.is_checked('#seance-controlee'), p.inner_text('#feuille-titre'))
        s.seance('2026-03-09', C, 'Stand', ouvrir=False); v = lu(s.listes()['carnet'])
        note(L, 'C51 modifier une séance (10 mars -> 9 mars) : fiche préremplie, le compte est refait (2 comptent, 1 ne compte pas)', pre == ('2026-03-10', 'Stand', True, 'Modifier la séance') and v['nombre'] == 2 and v['non_comptees'] == 1 and len(s.listes()['seances']) == 3, f"prérempli {pre} ; {s.listes()['carnet']}")
        li = s.listes(); p.tap(f"[data-seance=\"{li['seances'][1]['id']}\"]"); p.wait_for_selector('#seance-date'); s.seance('2026-03-10', NC, 'Stand', ouvrir=False); v = lu(s.listes()['carnet'])
        note(L, 'C52 décocher « contrôlée » : la séance ne compte plus, sans être dite « trop proche »', v['nombre'] == 2 and v['non_comptees'] == 0 and v['prochaine'] == jour('2026-07-10'), str(s.listes()['carnet']))
        li = s.listes(); p.tap(f"[data-seance=\"{li['seances'][0]['id']}\"]"); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(120); milieu = p.inner_text('.feuille [data-action="supprimer"]'); n1 = len(s.base_de_donnees()['magasins']['carnet_tirs'])
        p.tap('.feuille [data-action="supprimer"]'); s.feuille_fermee(); li = s.listes(); v = lu(li['carnet'])
        note(L, 'C53 supprimer une séance : deux touchers (P2 : « Confirmer la suppression »), annonce, compte refait', milieu == 'Confirmer la suppression' and n1 == 3 and li['annonce'] == 'Séance supprimée du carnet.' and len(li['seances']) == 2 and v['nombre'] == 1 and v['derniere'] == jour('2026-03-10'), f"{li['annonce']} ; {li['carnet']}")
        p.tap('#btn-seance-ajouter'); p.wait_for_selector('#seance-date'); defaut = (p.input_value('#seance-date'), p.get_attribute('#seance-date', 'max'), p.is_checked('#seance-controlee'))
        g = s.seance('2026-06-02', C, ouvrir=False); e1 = p.evaluate("() => [...document.querySelectorAll('.feuille .erreur')].filter((e) => !e.hidden).map((e) => e.innerText)")
        note(L, 'C54 nouvelle séance : date du jour proposée, case non cochée ; une date future est refusée avec un message qui dit quoi faire', defaut == ('2026-06-01', '2026-06-01', False) and (not g) and e1 == ['Cette date est dans le futur. Indique une séance déjà faite.'], f"proposé : {defaut} ; message : {e1}")
        p.fill('#seance-date', ''); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(150); e2 = p.evaluate("() => [...document.querySelectorAll('.feuille .erreur')].filter((e) => !e.hidden).map((e) => e.innerText)")
        note(L, 'C55 date vide refusée', p.query_selector('.voile') is not None and e2 == ['Indique la date de la séance.'], str(e2))
        g = s.seance('1899-12-31', C, ouvrir=False); n = len(s.listes()['seances']) if g else None
        note(L, 'C56 constat : une date très ancienne (31 décembre 1899) est acceptée', 'info', f"gardée : {g} ; {n} séances ; {s.listes()['carnet'] if g else ''}")
        if not g: p.keyboard.press('Escape'); s.feuille_fermee()
        mechant = '<img src=x onerror="window.__x=1">'
        s.seance('2026-05-20', NC, mechant, mechant); t = s.listes()['seances'][0]['texte']
        note(L, 'C57 lieu et note contenant du code de page : affichés comme du texte', p.evaluate('window.__x') is None and t.count(mechant) == 2 and p.query_selector('main img[src="x"]') is None, t[:120])
        p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.materiel()
        note(L, 'C58 après rechargement : le carnet est gardé', len(s.listes()['seances']) == (4 if g else 3), str(len(s.listes()['seances'])))
        note(L, 'C59 console', not s.logs and not s.dehors, str(s.logs[:3]))
        s.ctx.close()

        # --- Dernière pratique : carnet + séries réelles gardées ; un tir simulé ne compte pas ---
        s = S(pw, ctx=nav.new_context(**KW), jour='2026-03-10T10:00:00'); p = s.ouvrir(); s.choisir('c50')
        s.seance('2026-01-05', NC)
        s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + 'un_double_10_5.6_noir_propre.png'); s.valider_photo()
        p.clock.set_fixed_time('2026-05-05T10:00:00'); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route')
        s.serie_simulee(2)
        p.clock.set_fixed_time('2026-06-01T10:00:00'); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.materiel(); v = lu(s.listes()['carnet'])
        note(L, 'C60 dernière pratique : la série gardée d\'après une photo le 10 mars compte, le tir simulé du 5 mai ne compte pas', v['derniere'] == jour('2026-03-10'), str(s.listes()['carnet']))
        p.clock.set_fixed_time('2027-01-10T10:00:00'); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.materiel(); li = s.listes(); v = lu(li['carnet'])
        note(L, 'C61 dix mois après cette série (10 janvier 2027) : alerte, limite au 10 mars 2027', v['alerte'] and v['limite'] == jour('2027-03-10') and li['alerte'], str(li['carnet']))
        p.clock.set_fixed_time('2027-01-09T10:00:00'); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.materiel(); v = lu(s.listes()['carnet'])
        note(L, 'C62 la veille (9 janvier 2027) : pas d\'alerte', not v['alerte'], str(s.listes()['carnet']))
        note(L, 'C63 constat : la série d\'après une photo compte comme pratique le jour où la photo est analysée, pas le jour du tir', 'info', 'une photo d\'une cible tirée la semaine passée, analysée aujourd\'hui, donne « Dernière pratique : aujourd\'hui »')
        s.ctx.close()

        # --- Minuit : le jour est celui du téléphone, pas celui du temps universel ---
        s = S(pw, ctx=nav.new_context(**KW), jour='2026-06-30T22:30:00'); p = s.ouvrir(); s.choisir('c50'); s.materiel()
        p.tap('#btn-seance-ajouter'); p.wait_for_selector('#seance-date'); d = p.input_value('#seance-date'); g = s.seance('2026-07-01', C, ouvrir=False)
        note(L, 'C64 à 0 h 30 heure de Paris le 1er juillet (22 h 30 la veille en temps universel) : le jour proposé est le 1er juillet, et il est accepté', d == '2026-07-01' and g, f"proposé {d} ; gardé {g}")
        s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + 'un_double_10_5.6_noir_propre.png'); s.valider_photo(); s.materiel(); v = lu(s.listes()['carnet'])
        note(L, 'C65 une série gardée à 0 h 30 compte pour le 1er juillet', v['derniere'] == jour('2026-07-01'), str(s.listes()['carnet']))
        s.ctx.close()

        # --- Ce que l'écran dit de la règle ---
        s = S(pw, ctx=nav.new_context(**KW), jour='2026-12-27T10:00:00'); p = s.ouvrir(); s.choisir('c50'); s.materiel(); t = p.inner_text('#carnet-note')
        ferme = p.evaluate("() => { const d = document.querySelector('#carnet-regle'); return [d.open, d.querySelector('summary').innerText, document.querySelector('#carnet-source').checkVisibility() ? 1 : 0]; }")   # 0 : le texte de la règle n'est pas rendu tant que c'est replié
        note(L, 'C70 l\'écran dit, sans rien déplier, que ce n\'est pas un document officiel', t.startswith('Suivi personnel : depuis 2020, le carnet de tir n\'est plus un document officiel.'), t)
        note(L, 'C73 l\'écran dit, sans rien déplier, que le club et la préfecture font foi', t.rstrip().endswith('Ton club et la préfecture font foi.'), t[-60:])
        p.tap('#carnet-regle summary'); p.wait_for_timeout(200); src = p.inner_text('#carnet-source'); ouvert = p.evaluate("document.querySelector('#carnet-regle').open")
        note(L, 'C71 P2 : la règle est repliée sous « D\'où vient cette règle ? » ; dépliée, elle rappelle les 3 séances en douze mois espacées de deux mois et la pratique régulière', ferme[0] is False and ferme[1] == 'D\'où vient cette règle ?' and ferme[2] == 0 and ouvert and '3 séances contrôlées en douze mois, espacées d\'au moins deux mois' in src and 'sans douze mois d\'arrêt' in src, f"repliée au départ : {not ferme[0]} ; « {ferme[1]} » ; dépliée : {src[:150]}")
        note(L, 'C72 dépliée, elle dit d\'où vient la règle et quand elle a été lue', 'Règle lue le 27 décembre 2026 dans : arrêté du 28 avril 2020' in src and 'article 3' in src, src[150:])
        p.tap('#carnet-regle summary'); p.wait_for_timeout(150); p.focus('#carnet-regle summary'); p.keyboard.press('Enter'); p.wait_for_timeout(150)
        note(L, 'C74 la règle se déplie aussi au clavier (Entrée)', p.evaluate("document.querySelector('#carnet-regle').open") is True)
        s.cap('C_carnet_regle', pleine=True)
        s.ctx.close()
        nav.close()
except Exception:
    note(L, 'C exception du script', False, traceback.format_exc()[-900:])
sauver('lot_c_resultats.json')
