# Lot D : sons. Choix par commandement, écoute, import (taille, durée, nombre, noms), suppression d'un son qui sert.
import sys, wave, struct; sys.path.insert(0, '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5')
from outils import *

L = 'D'
os.makedirs(TMP + 'sons', exist_ok=True)


def wav(nom, secondes, hz=8000, canaux=1, octets_voulus=None):
    chemin = TMP + 'sons/' + nom
    n = int(secondes * hz)
    with wave.open(chemin, 'wb') as f:
        f.setnchannels(canaux); f.setsampwidth(2); f.setframerate(hz)
        f.writeframes(b''.join(struct.pack('<h', int(12000 * math.sin(2 * math.pi * 440 * i / hz))) * canaux for i in range(n)))
    if octets_voulus:   # taille exacte : on rallonge les données et on corrige l'en-tête
        d = open(chemin, 'rb').read(); manque = octets_voulus - len(d)
        d = bytearray(d + b'\0' * manque); struct.pack_into('<I', d, 4, len(d) - 8); struct.pack_into('<I', d, 40, len(d) - 44); open(chemin, 'wb').write(d)
    return chemin


court = wav('sifflet.wav', 1.0)
long_ = wav('long dix secondes.wav', 10.0)
juste = wav('juste 2 Mo.wav', 1.0, hz=44100, canaux=2, octets_voulus=2 * 1024 * 1024)
trop = wav('trop gros.wav', 1.0, hz=44100, canaux=2, octets_voulus=2 * 1024 * 1024 + 2)
open(TMP + 'sons/notes.txt', 'w').write('ceci n\'est pas un son')
open(TMP + 'sons/faux.mp3', 'w').write('ceci n\'est pas un son non plus' * 50)
balise = wav('<img src=x onerror=window.__xss=1> "a" \'b\'.wav', 0.5)
emoji = wav('🎯 départ été.wav', 0.5)
tres_long = wav('n' * 90 + '.wav', 0.5)
vide = TMP + 'sons/vide.wav'; open(vide, 'wb').close()


def ouvrir_sons(s):
    p = s.page
    if p.query_selector('#son-fichier') is None:
        p.tap('#btn-sons'); p.wait_for_selector('#son-fichier')


def importer(s, chemin, attendre=600):
    """Rend (liste des sons après, message d'erreur visible)."""
    p = s.page; ouvrir_sons(s)
    p.set_input_files('#son-fichier', chemin); p.wait_for_timeout(attendre)
    err = p.evaluate("(() => { const e = document.querySelector('#son-erreur'); return e && !e.hidden ? e.textContent : null; })()")
    return (s.reglage('sons') or []), err


with sync_playwright() as pw:
    s = S(pw); p = s.ouvrir()
    ouvrir_sons(s); s.cap('D_feuille_sons')
    defauts = p.evaluate("Object.fromEntries([...document.querySelectorAll('select[data-commandement]')].map(x => [x.dataset.commandement, x.value]))")
    choix = p.evaluate("[...document.querySelector('#son-tirez').options].map(o => o.textContent)")
    note(L, 'sons par défaut des quatre commandements, sept choix fournis', defauts == {'chargez': 'bip-grave', 'attention': 'bip-court', 'tirez': 'bip-long', 'stop': 'double-bip'} and len(choix) == 7, f'{defauts} ; {choix}')
    # Écouter : chaque bip fourni appelle vraiment l'audio
    formes = {}
    for v in ['bip-court', 'bip-long', 'bip-grave', 'bip-grave-long', 'double-bip', 'triple-bip', 'aucun']:
        n0 = len(s.audio()); p.select_option('#son-tirez', v); p.wait_for_timeout(80); p.tap('[data-action="ecouter:tirez"]'); p.wait_for_timeout(150)
        formes[v] = [(round(x['hz']), x['etat']) for x in s.audio()[n0:]]
    ok = formes['bip-court'] == [(880, 'running')] and formes['double-bip'] == [(880, 'running')] * 2 and formes['triple-bip'] == [(988, 'running')] * 3 and formes['bip-grave'] == [(392, 'running')] and formes['bip-grave-long'] == [(330, 'running')] and formes['aucun'] == []
    note(L, '« Écouter » : chaque bip fourni lance le bon nombre d\'oscillateurs, audio actif ; « Aucun son » n\'en lance pas', ok, formes)
    p.select_option('#son-tirez', 'triple-bip'); p.wait_for_timeout(150)
    note(L, 'choix d\'un son pour « Tirez » gardé tout de suite', (s.reglage('sons_tar') or {}).get('tirez') == 'triple-bip', s.reglage('sons_tar'))
    # Imports
    l, err = importer(s, court)
    brut = [x for x in s.bd()['magasins']['reglages'] if x['cle'].startswith('son:')]
    note(L, 'import d\'un WAV d\'une seconde : listé avec nom et durée, gardé dans « reglages »', len(l) == 1 and l[0]['nom'] == 'sifflet' and l[0]['duree_s'] == 1 and len(brut) == 1 and brut[0]['valeur']['octets'] == os.path.getsize(court) and err is None, f"{l} ; {s.texte('#liste-sons')}")
    l, err = importer(s, long_)
    txt = s.texte('#liste-sons')
    note(L, 'import d\'un son de 10 s : accepté, annoncé « joué 8 s »', len(l) == 2 and l[1]['duree_s'] == 10 and 'joué 8 s' in txt, txt)
    n0 = len(s.audio()); p.select_option('#son-stop', f"son:{l[1]['id']}"); p.wait_for_timeout(120); p.tap('[data-action="ecouter:stop"]'); p.wait_for_timeout(300)
    a = s.audio()[n0:]
    note(L, 'son de 10 s écouté : lecture demandée pour 8 s au plus', len(a) == 1 and a[0]['quoi'] == 'fichier' and a[0]['jouee'] == 8 and abs(a[0]['duree'] - 10) < 0.01, a)
    l, err = importer(s, trop); note(L, 'fichier de 2 Mo + 2 octets refusé avec un message', len(l) == 2 and err and '2 Mo' in err, err)
    l, err = importer(s, juste, attendre=1200); note(L, 'fichier de 2 Mo juste accepté', len(l) == 3 and err is None, f'{err} ; {[x["nom"] for x in l]}')
    l, err = importer(s, TMP + 'sons/notes.txt'); note(L, 'fichier texte refusé avec un message', len(l) == 3 and bool(err), err)
    l, err = importer(s, TMP + 'sons/faux.mp3'); note(L, 'faux MP3 (du texte) refusé avec un message', len(l) == 3 and bool(err), err)
    l, err = importer(s, vide); note(L, 'fichier audio vide refusé avec un message', len(l) == 3 and bool(err), err)
    apres_erreur = p.evaluate("document.querySelector('#son-erreur').hidden")
    l, err = importer(s, balise); l, err = importer(s, emoji); l, err = importer(s, tres_long); l, err = importer(s, court)
    noms = [x['nom'] for x in l]; p.wait_for_timeout(200)
    xss = p.evaluate("({ x: window.__xss || null, n: document.querySelectorAll('.feuille img').length })")
    note(L, 'noms de fichier : balises affichées comme du texte, émoji gardé, 90 lettres coupées à 40, doublon renommé', len(l) == 7 and xss == {'x': None, 'n': 0} and '<img' in noms[3] and '🎯' in noms[4] and len(noms[5]) == 40 and noms[6] != 'sifflet' and noms[6].startswith('sifflet'), noms)
    deb = p.evaluate("(() => { const f = document.querySelector('.feuille'); return { page: document.documentElement.scrollWidth, fenetre: innerWidth, feuille: f.scrollWidth + '/' + f.clientWidth }; })()")
    note(L, 'feuille « Sons » avec un nom de 40 lettres sans espace : largeur de l\'écran tenue', deb['page'] <= 391 and deb['feuille'].split('/')[0] == deb['feuille'].split('/')[1], deb)
    s.cap('D_sons_importes', pleine=False)
    for k in range(5): l, err = importer(s, wav(f'serie {k}.wav', 0.3))
    note(L, 'douze sons importés', len(l) == 12 and err is None, f'{len(l)} ; {err}')
    l, err = importer(s, wav('treizieme.wav', 0.3))
    note(L, 'treizième import refusé avec un message', len(l) == 12 and err and '12' in err, err)
    brut = [x for x in s.bd()['magasins']['reglages'] if x['cle'].startswith('son:')]
    note(L, 'douze fichiers gardés, pas un de plus', len(brut) == 12, f"{len(brut)} fichiers, {sum(x['valeur']['octets'] for x in brut)} octets")
    # Deux imports coup sur coup (deux fichiers choisis très vite)
    ident12 = l[11]['id']; p.tap(f'[data-action="oter:{ident12}"]'); p.wait_for_timeout(300); p.tap(f'[data-action="oter:{l[10]["id"]}"]'); p.wait_for_timeout(300)
    p.set_input_files('#son-fichier', wav('rapide a.wav', 0.3)); p.set_input_files('#son-fichier', wav('rapide b.wav', 0.3)); p.wait_for_timeout(900)
    l2 = s.reglage('sons'); brut = [x for x in s.bd()['magasins']['reglages'] if x['cle'].startswith('son:')]
    note(L, 'deux imports coup sur coup : la liste et les fichiers gardés concordent', len(l2) == len(brut) == 12, f"{len(l2)} sons listés ({[x['nom'] for x in l2][-2:]}), {len(brut)} fichiers gardés")
    # Un son importé sert : épreuve (commandement) et programme libre, puis il est supprimé
    idlong = l[1]['id']; idcourt = l[0]['id']
    p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(100)
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Avec mon son'); p.fill('#prog-tours', '2'); p.fill('#ph-duree-0', '3'); p.fill('#ph-duree-1', '3'); p.select_option('#prog-depart', 'aucun'); p.wait_for_timeout(60)
    p.select_option('#ph-son-0', f'son:{idcourt}'); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(250)
    p.reload(); p.wait_for_selector('#liste-epreuves')   # après rechargement : le son doit venir du stockage
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); fiche = s.texte('#programme-deroule'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur")
    p.wait_for_timeout(100); a1 = [x for x in s.audio() if x['quoi'] == 'fichier']
    note(L, 'programme libre avec un son importé, après rechargement de la page : le fichier est joué à la première étape', len(a1) == 1 and abs(a1[0]['duree'] - 1) < 0.01 and s.sons()[-1]['ok'], f"{fiche} ; journal : {s.sons()[-1]}")
    # second onglet : suppression du son pendant qu'il sert
    q = s.nouvelle(); s.ouvrir(page=q); q.tap('#btn-sons'); q.wait_for_selector(f'[data-action="oter:{idcourt}"]'); q.tap(f'[data-action="oter:{idcourt}"]'); q.wait_for_timeout(300); q.close()
    s.avancer(6100); p.wait_for_timeout(100)   # tour 2, étape 1 : le son vient d'être supprimé ailleurs
    a2 = [x for x in s.audio() if x['quoi'] == 'fichier']; j = [x for x in s.sons() if x['son'].startswith('son:')]
    note(L, 'son supprimé dans un autre onglet pendant qu\'il sert : le programme en cours ne plante pas', len(j) == 2 and not [x for x in s.logs if 'exception' in x], f"lectures du fichier : {len(a2)} ; journal : {j[-1]}")
    s.avancer(6100); p.wait_for_selector('#btn-min-fermer'); p.tap('#btn-min-fermer'); p.wait_for_selector('#liste-epreuves')
    p.reload(); p.wait_for_selector('#liste-epreuves')
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); fiche2 = s.texte('#programme-deroule')
    n0 = len(s.audio()); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(150)
    a3 = s.audio(); j3 = s.sons()[-1]
    note(L, 'programme dont le son a été supprimé : « son supprimé » sur la fiche, bip court à la place', 'son supprimé' in fiche2 and [round(x['hz']) for x in a3 if x['quoi'] == 'bip'][:1] == [880] and j3['pourquoi'].startswith('son introuvable'), f'{fiche2} ; journal : {j3}')
    p.tap('#btn-min-arreter'); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves')
    p.tap('[data-programme]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('#ph-son-0'); opt = p.evaluate("document.querySelector('#ph-son-0').selectedOptions[0].textContent")
    p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(250)
    note(L, 'modifier ce programme : le choix affiche « Son supprimé », le programme se réenregistre', opt == 'Son supprimé' and p.query_selector('.voile') is None, opt)
    # commandement « stop » réglé sur le son de 10 s : épreuve, puis suppression → retour au bip d'origine
    s.demarrer_epreuve('821')
    for _ in range(8):
        m = s.m()
        if m['mot'] == 'STOP': break
        if p.query_selector('#btn-min-passer'): p.tap('#btn-min-passer')
        else: s.avancer(int(m['reste_ms']) + 60)
        p.wait_for_timeout(40)
    p.wait_for_timeout(100)
    fich = [x for x in s.audio() if x['quoi'] == 'fichier' and x['duree'] and abs(x['duree'] - 10) < 0.01]; tirez = [round(x['hz']) for x in s.audio() if x['quoi'] == 'bip'][-3:]
    note(L, 'épreuve avec « Tirez » = trois bips et « Stop » = son importé de 10 s : les deux sont joués', len(fich) == 1 and fich[0]['jouee'] == 8 and tirez == [988, 988, 988], f'{fich} ; {tirez}')
    p.tap('#btn-min-arreter'); p.tap('#btn-min-arreter'); p.wait_for_timeout(300)
    if p.query_selector('#btn-match-jeter'): p.tap('#btn-match-jeter')
    p.wait_for_selector('#liste-epreuves')
    ouvrir_sons(s); p.tap(f'[data-action="oter:{idlong}"]'); p.wait_for_timeout(350)
    apres = s.reglage('sons_tar'); val = p.evaluate("document.querySelector('#son-stop').value")
    note(L, 'son supprimé alors qu\'un commandement s\'en sert : le commandement reprend son bip d\'origine', apres.get('stop') == 'double-bip' and val == 'double-bip' and apres.get('tirez') == 'triple-bip', apres)
    note(L, 'supprimer un son importé : un seul toucher, sans confirmation', 'constat', 'les autres suppressions de l\'appli (match, programme, arme) demandent deux touchers')
    note(L, 'console du lot', not [x for x in s.logs if 'decod' not in x.lower()] and not s.dehors, s.logs[:6])
    s.fermer()
    sauver('lot_d_resultats.json')
