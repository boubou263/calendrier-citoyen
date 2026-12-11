"""
Programme principal de récupération des données.

À lancer depuis le dossier du projet avec :
    python scripts/recuperer_donnees.py

Il télécharge les fichiers de chaque source dans le dossier donnees_brutes/.
Ce dossier n'est pas sauvegardé dans Git : on peut le recréer à tout moment
en relançant ce programme.
"""

import os
import sys

from recuperation import assemblee, conseil_ministres, senat
from recuperation.telechargement import ErreurTelechargement

# Dossier du projet (le dossier parent de scripts/).
DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER_DONNEES_BRUTES = os.path.join(DOSSIER_PROJET, "donnees_brutes")

# Liste des sources à récupérer.
SOURCES = [assemblee, senat, conseil_ministres]


def main():
    erreurs = 0
    for source in SOURCES:
        print(f"Source : {source.NOM_SOURCE}")
        try:
            source.recuperer(DOSSIER_DONNEES_BRUTES)
        except ErreurTelechargement as erreur:
            print(f"  ÉCHEC : {erreur}")
            erreurs += 1

    if erreurs:
        print(f"\nTerminé avec {erreurs} erreur(s). Les anciennes données sont conservées.")
        sys.exit(1)
    print(f"\nTerminé. Données enregistrées dans {DOSSIER_DONNEES_BRUTES}")


if __name__ == "__main__":
    main()
