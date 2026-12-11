"""
Programme principal de transformation des données.

À lancer depuis le dossier du projet, après la récupération :
    python scripts/recuperer_donnees.py
    python scripts/transformer_donnees.py

Il lit donnees_brutes/ et produit les fichiers lus par le site :
    site/donnees/meta.json                         informations générales
    site/donnees/assemblee/seances-AAAA-MM.json    séances d'un mois
    site/donnees/assemblee/groupes.json            groupes politiques
    site/donnees/assemblee/parcours/<texte>.json   parcours d'un texte de loi
"""

import json
import os
import sys

from transformation import assemblee
from transformation.ecriture import (
    ecrire_groupes, ecrire_meta, ecrire_parcours, ecrire_seances_par_mois,
)

DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER_DONNEES_BRUTES = os.path.join(DOSSIER_PROJET, "donnees_brutes")
DOSSIER_SORTIE = os.path.join(DOSSIER_PROJET, "site", "donnees")


def main():
    chemin_suivi = os.path.join(DOSSIER_DONNEES_BRUTES, "assemblee", "recuperation.json")
    if not os.path.exists(chemin_suivi):
        print("Aucune donnée trouvée. Lancez d'abord : python scripts/recuperer_donnees.py")
        sys.exit(1)
    with open(chemin_suivi, encoding="utf-8") as fichier:
        suivi = json.load(fichier)

    print("Transformation des données de l'Assemblée nationale...")
    resultat = assemblee.transformer(DOSSIER_DONNEES_BRUTES)
    mois = ecrire_seances_par_mois(
        resultat["seances"], os.path.join(DOSSIER_SORTIE, "assemblee")
    )
    ecrire_groupes(os.path.join(DOSSIER_SORTIE, "assemblee", "groupes.json"), resultat["groupes"])
    ecrire_parcours(os.path.join(DOSSIER_SORTIE, "assemblee", "parcours"), resultat["parcours"])

    ecrire_meta(
        os.path.join(DOSSIER_SORTIE, "meta.json"),
        sources={
            "assemblee": {
                "nom": "Assemblée nationale",
                "site": "https://data.assemblee-nationale.fr",
                # La date la plus ancienne des fichiers récupérés : c'est la
                # date qu'on peut garantir pour l'ensemble des données.
                "date_recuperation": min(f["date_recuperation"] for f in suivi.values()),
                "mois_disponibles": mois,
            }
        },
    )

    print("Chiffres de contrôle :")
    for nom, valeur in resultat["controle"].items():
        print(f"  {nom} : {valeur}")
    print(f"Mois écrits : {len(mois)} (de {mois[0]} à {mois[-1]})")
    print(f"Fichiers enregistrés dans {DOSSIER_SORTIE}")


if __name__ == "__main__":
    main()
