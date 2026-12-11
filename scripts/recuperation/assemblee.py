"""
Récupération des données ouvertes de l'Assemblée nationale.

Source : https://data.assemblee-nationale.fr
Les fichiers sont téléchargés tels quels (archives .zip) dans
donnees_brutes/assemblee/. Leur lecture et leur mise en forme sont faites
plus tard, par l'étape de transformation.

Pour ajouter une autre source (le Sénat par exemple), il suffira de créer
un module semblable à celui-ci (senat.py).
"""

import json
import os
from datetime import datetime, timezone

from recuperation.telechargement import telecharger_zip

NOM_SOURCE = "assemblee"

# Numéro de la législature en cours (la 17e a commencé en juillet 2024).
# À changer lors d'une nouvelle législature.
LEGISLATURE = 17

ADRESSE_BASE = (
    f"https://data.assemblee-nationale.fr/static/openData/repository/{LEGISLATURE}"
)

# Les fichiers à récupérer : un nom court, et leur adresse de téléchargement.
FICHIERS = {
    # Agenda : séances publiques et réunions (avec l'ordre du jour).
    "agenda": f"{ADRESSE_BASE}/vp/reunions/Agenda.json.zip",
    # Scrutins : résultat de chaque vote public.
    "scrutins": f"{ADRESSE_BASE}/loi/scrutins/Scrutins.json.zip",
    # Députés, mandats et organes (dont les groupes politiques), historique
    # complet : il contient aussi les groupes dissous ou recréés.
    "organes": (
        f"{ADRESSE_BASE}/amo/tous_acteurs_mandats_organes_xi_legislature/"
        "AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip"
    ),
    # Dossiers législatifs : tout le parcours de chaque texte (dépôt,
    # passages à l'Assemblée et au Sénat, commission mixte paritaire,
    # Conseil constitutionnel, promulgation).
    "dossiers": f"{ADRESSE_BASE}/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip",
}


def recuperer(dossier_donnees_brutes):
    """
    Télécharge tous les fichiers de l'Assemblée nationale dans
    `dossier_donnees_brutes`/assemblee/.

    Enregistre aussi un fichier `recuperation.json` qui note, pour chaque
    fichier, son adresse d'origine et la date du téléchargement. Cette date
    servira à afficher « données mises à jour le… » sur le site.
    """
    dossier = os.path.join(dossier_donnees_brutes, NOM_SOURCE)
    chemin_suivi = os.path.join(dossier, "recuperation.json")
    suivi = _lire_suivi(chemin_suivi)

    for nom, url in FICHIERS.items():
        print(f"  - {nom} : téléchargement depuis {url}")
        chemin = os.path.join(dossier, f"{nom}.zip")
        taille = telecharger_zip(url, chemin)
        print(f"    OK ({taille / 1_000_000:.1f} Mo)")

        suivi[nom] = {
            "source": url,
            "fichier": f"{nom}.zip",
            "date_recuperation": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        # On enregistre le suivi après chaque fichier réussi : si le suivant
        # échoue, les informations du précédent restent justes.
        _ecrire_suivi(chemin_suivi, suivi)


def _lire_suivi(chemin):
    """Lit le fichier de suivi s'il existe, sinon renvoie un suivi vide."""
    if os.path.exists(chemin):
        with open(chemin, encoding="utf-8") as fichier:
            return json.load(fichier)
    return {}


def _ecrire_suivi(chemin, suivi):
    """Enregistre le fichier de suivi (lisible par un humain)."""
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(suivi, fichier, ensure_ascii=False, indent=2)
