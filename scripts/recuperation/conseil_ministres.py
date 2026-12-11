"""
Récupération des comptes rendus du Conseil des ministres sur le site de l'Élysée.

L'Élysée publie chaque compte rendu sur une page de son site, sous licence
ouverte (voir ses mentions légales et docs/exploration-phase-c.md). Il n'existe
pas de liste complète lisible par un programme :
- on part de la liste des comptes rendus connus depuis décembre 2025
  (comptes_rendus_connus.txt) ;
- chaque jour, on repère les nouveaux comptes rendus sur la page
  « Toutes les actualités », qui montre les 30 dernières publications.
Une question a été posée à l'Élysée : selon sa réponse, seul ce module
(et transformation/conseil_ministres.py) sera à revoir.

Pages enregistrées dans donnees_brutes/conseil_ministres/comptes_rendus/ :
une par compte rendu. Une fois publié, un compte rendu ne change plus : on ne
télécharge que les nouveaux.
"""

import json
import os
import re
import time
from datetime import datetime, timezone

from recuperation.telechargement import ErreurTelechargement, ecrire_texte, telecharger_page

NOM_SOURCE = "conseil_ministres"
SITE = "https://www.elysee.fr"
ADRESSE_ACTUALITES = f"{SITE}/toutes-les-actualites"
PREFIXE_PAGES = f"{SITE}/emmanuel-macron/"

# On suit les comptes rendus publiés à partir de cette date (la liste
# complète n'est connue qu'à partir de décembre 2025).
PREMIER_MOIS = "2025/12"

FICHIER_CONNUS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "comptes_rendus_connus.txt")

# Pause entre deux pages téléchargées (en secondes).
PAUSE_ENTRE_PAGES = 1

# Petits morceaux de texte qui prouvent qu'une page a la forme attendue.
TEMOIN_ACTUALITES = "newsBlock"
TEMOIN_COMPTE_RENDU = "Compte rendu du Conseil des ministres"

# Fin d'adresse d'un compte rendu : « 2026/12/09/compte-rendu-du-conseil-des-ministres-du-9-decembre-2026 ».
MOTIF_COMPTE_RENDU = re.compile(r"(\d{4}/\d{2}/\d{2}/compte-rendu-du-conseil-des-ministres-[a-z0-9-]+)")


def adresse_compte_rendu(chemin):
    return PREFIXE_PAGES + chemin


def recuperer(dossier_donnees_brutes):
    dossier = os.path.join(dossier_donnees_brutes, NOM_SOURCE)
    dossier_pages = os.path.join(dossier, "comptes_rendus")

    # 1. Comptes rendus connus + ceux de la page des actualités.
    chemins = set(_lire_connus())
    print(f"  - page des actualités : {ADRESSE_ACTUALITES}")
    page = telecharger_page(ADRESSE_ACTUALITES, TEMOIN_ACTUALITES)
    recents = set(MOTIF_COMPTE_RENDU.findall(page))
    print(f"    {len(recents)} compte(s) rendu(s) dans les dernières publications")
    chemins |= recents
    chemins = sorted(c for c in chemins if c[:7] >= PREMIER_MOIS)

    # 2. Téléchargement des comptes rendus pas encore enregistrés.
    nouveaux = 0
    for chemin in chemins:
        fichier = os.path.join(dossier_pages, chemin.replace("/", "_") + ".html")
        if os.path.exists(fichier):
            continue
        try:
            contenu = telecharger_page(adresse_compte_rendu(chemin), TEMOIN_COMPTE_RENDU)
        except ErreurTelechargement as erreur:
            # Un compte rendu manquant n'empêche pas les autres : il sera retenté demain.
            print(f"    Compte rendu {chemin} non récupéré : {erreur}")
            continue
        ecrire_texte(fichier, contenu)
        nouveaux += 1
        time.sleep(PAUSE_ENTRE_PAGES)
    print(f"  - {nouveaux} nouveau(x) compte(s) rendu(s) téléchargé(s) ({len(chemins)} au total)")

    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(dossier, "recuperation.json"), "w", encoding="utf-8") as suivi:
        json.dump({
            "source": SITE,
            "date_recuperation": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }, suivi, ensure_ascii=False, indent=2)


def _lire_connus():
    with open(FICHIER_CONNUS, encoding="utf-8") as fichier:
        return [ligne.strip() for ligne in fichier if ligne.strip() and not ligne.startswith("#")]
