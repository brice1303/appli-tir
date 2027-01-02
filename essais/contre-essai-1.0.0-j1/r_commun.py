# Contre-essai des corrections : gestes communs. Reprend commun.py ; captures et résultats préfixés « r_ ».
# Changement : « Tirer un coup » n'accepte plus qu'un tir toutes les 0,7 s, donc au moins 0,8 s entre deux touchers.
from commun import *
import outils

_cap = outils.Nav.cap
async def _cap_r(self, nom, page=None, full=False):
    await _cap(self, "r_" + nom, page, full)
outils.Nav.cap = _cap_r

_nouvelle = outils.Nav.nouvelle_page
async def _nouvelle_r(self):
    page = await _nouvelle(self)
    page.set_default_timeout(8000)
    return page
outils.Nav.nouvelle_page = _nouvelle_r

async def tirer(n, combien, page=None, attente=3000):
    page = page or n.page
    rates = 0
    for i in range(combien):
        avant = await nb(n, page)
        await page.click('#btn-coup')
        t = 0
        while t < attente:
            await page.wait_for_timeout(100); t += 100
            if (await nb(n, page)) > avant: break
        else:
            rates += 1
        if t < 800: await page.wait_for_timeout(800 - t)
    return rates

def sauver(nom):
    json.dump(R, open(DOSSIER + "r_" + nom, "w"), ensure_ascii=False, indent=1)
    print(f"\n{sum(1 for x in R if x['ok'])} réussis, {sum(1 for x in R if x['ok'] is False)} échecs, {sum(1 for x in R if x['ok'] is None)} constats / {len(R)}")

async def derouler(fonctions, nom_resultats):
    """Lance chaque essai ; une panne de l'un n'arrête pas les autres et s'écrit comme « non lancé jusqu'au bout »."""
    import traceback
    for f in fonctions:
        try:
            await f()
        except Exception as ex:
            note(f"PANNE dans {f.__name__} : essai non mené jusqu'au bout", False, (str(ex).splitlines() or ['?'])[0][:300])
            traceback.print_exc()
    sauver(nom_resultats)
