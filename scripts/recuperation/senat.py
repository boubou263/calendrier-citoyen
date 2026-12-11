"""
Récupération des pages publiques du site du Sénat (www.senat.fr).

Le Sénat ne publie pas son ordre du jour ni ses scrutins dans ses données
ouvertes (data.senat.fr) : on lit donc les pages de son site, dont le
fichier robots.txt autorise la lecture (voir docs/exploration-phase-b.md).
Une question sur les conditions de réutilisation a été posée au Sénat :
selon sa réponse, seul ce module (et transformation/senat.py) sera à revoir.

Pages enregistrées dans donnees_brutes/senat/ :
- ordre-du-jour.html : les prochaines séances (téléchargée chaque jour) ;
- scrutins/listes/scrAAAA.html : la liste des scrutins d'une session ;
- scrutins/AAAA/scrAAAA-N.html : un scrutin. Une fois publié, un scrutin ne
  change plus : on ne télécharge que les nouveaux.

Pour ne pas surcharger le site du Sénat, on fait une pause entre deux pages.
"""

import json
import os
import re
import time
from datetime import date, datetime, timezone

from recuperation.telechargement import ErreurTelechargement, ecrire_texte, telecharger_page

NOM_SOURCE = "senat"
SITE = "https://www.senat.fr"

ADRESSE_ORDRE_DU_JOUR = f"{SITE}/ordre-du-jour/ordre-du-jour.html"

# Première session suivie : 2024-2025 (le site couvre la législature de
# l'Assemblée commencée en juillet 2024 ; le Sénat n'a pas siégé l'été 2024).
PREMIERE_SESSION = 2024

# Pause entre deux pages téléchargées (en secondes).
PAUSE_ENTRE_PAGES = 1

# Petits morceaux de texte qui prouvent qu'une page a la forme attendue.
TEMOIN_ORDRE_DU_JOUR = "accordion-item"
TEMOIN_LISTE_SCRUTINS = "Scrutins de la session"
# (Les pages de scrutin écrivent les accents en code HTML, ex. « R&eacute;sultat » :
# on choisit donc un repère sans accent.)
TEMOIN_SCRUTIN = "Analyse par groupes"


def adresse_liste_scrutins(session):
    return f"{SITE}/scrutin-public/scr{session}.html"


def adresse_scrutin(session, numero):
    return f"{SITE}/scrutin-public/{session}/scr{session}-{numero}.html"


def session_en_cours(aujourdhui=None):
    """La session parlementaire commence le 1er octobre : 2026-2027 → 2026."""
    aujourdhui = aujourdhui or date.today()
    return aujourdhui.year if aujourdhui.month >= 10 else aujourdhui.year - 1


def recuperer(dossier_donnees_brutes):
    dossier = os.path.join(dossier_donnees_brutes, NOM_SOURCE)
    chemin_suivi = os.path.join(dossier, "recuperation.json")

    # 1. Ordre du jour des prochaines séances.
    print(f"  - ordre du jour : {ADRESSE_ORDRE_DU_JOUR}")
    page = telecharger_page(ADRESSE_ORDRE_DU_JOUR, TEMOIN_ORDRE_DU_JOUR)
    ecrire_texte(os.path.join(dossier, "ordre-du-jour.html"), page)
    print("    OK")

    # 2. Scrutins de chaque session.
    nouveaux = 0
    for session in range(PREMIERE_SESSION, session_en_cours() + 1):
        nouveaux += _recuperer_session(dossier, session)
    print(f"  - {nouveaux} nouveau(x) scrutin(s) téléchargé(s)")

    _ecrire_suivi(chemin_suivi, {
        "source": SITE,
        "date_recuperation": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })


def _recuperer_session(dossier, session):
    """Télécharge la liste des scrutins d'une session, puis les scrutins manquants."""
    chemin_liste = os.path.join(dossier, "scrutins", "listes", f"scr{session}.html")
    # La liste d'une session terminée ne change plus : on la garde si on l'a.
    if session == session_en_cours() or not os.path.exists(chemin_liste):
        url = adresse_liste_scrutins(session)
        print(f"  - liste des scrutins {session}-{session + 1} : {url}")
        ecrire_texte(chemin_liste, telecharger_page(url, TEMOIN_LISTE_SCRUTINS))
        time.sleep(PAUSE_ENTRE_PAGES)

    # Les liens de la liste sont écrits « 2026/scr2026-260.html » (adresse relative).
    with open(chemin_liste, encoding="utf-8") as fichier:
        numeros = sorted({int(n) for n in re.findall(
            rf"{session}/scr{session}-(\d+)\.html", fichier.read()
        )})
    print(f"    {len(numeros)} scrutins dans la liste")

    nouveaux = 0
    for numero in numeros:
        chemin = os.path.join(dossier, "scrutins", str(session), f"scr{session}-{numero}.html")
        if os.path.exists(chemin):
            continue
        try:
            page = telecharger_page(adresse_scrutin(session, numero), TEMOIN_SCRUTIN)
        except ErreurTelechargement as erreur:
            # Un scrutin manquant n'empêche pas les autres : il sera retenté demain.
            print(f"    Scrutin {numero} non récupéré : {erreur}")
            continue
        ecrire_texte(chemin, page)
        nouveaux += 1
        if nouveaux % 50 == 0:
            print(f"    … {nouveaux} scrutins téléchargés")
        time.sleep(PAUSE_ENTRE_PAGES)
    return nouveaux


def _ecrire_suivi(chemin, suivi):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(suivi, fichier, ensure_ascii=False, indent=2)
