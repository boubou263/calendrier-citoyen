"""
Programme principal de transformation des données.

À lancer depuis le dossier du projet, après la récupération :
    python scripts/recuperer_donnees.py
    python scripts/transformer_donnees.py

Il lit donnees_brutes/ et produit les fichiers lus par le site :
    site/donnees/meta.json                         informations générales
    site/donnees/assemblee/seances-AAAA-MM.json    séances d'un mois (Assemblée, Sénat, Conseil des ministres)
    site/donnees/assemblee/groupes.json            groupes politiques de l'Assemblée
    site/donnees/assemblee/parcours/<texte>.json   parcours, débats et votes d'un texte de loi
    site/donnees/assemblee/textes.json             liste de tous les textes (page « Tous les textes »)
    site/donnees/assemblee/deputes.json            liste des députés (page « Députés »)
    site/donnees/assemblee/deputes/<député>.json   un député et tous ses votes
    site/donnees/assemblee/scrutins/AAAA-MM.json   titre et résultat des scrutins d'un mois
"""

import json
import os
import sys

from transformation import assemblee, conseil_ministres, deputes, senat, textes
from transformation.ecriture import (
    ecrire_deputes, ecrire_groupes, ecrire_index_textes, ecrire_meta, ecrire_parcours, ecrire_seances_par_mois,
)

DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER_DONNEES_BRUTES = os.path.join(DOSSIER_PROJET, "donnees_brutes")
DOSSIER_SORTIE = os.path.join(DOSSIER_PROJET, "site", "donnees")


def lire_suivi(source):
    """Lit le fichier recuperation.json d'une source, ou None s'il n'existe pas."""
    chemin = os.path.join(DOSSIER_DONNEES_BRUTES, source, "recuperation.json")
    if not os.path.exists(chemin):
        return None
    with open(chemin, encoding="utf-8") as fichier:
        return json.load(fichier)


def main():
    suivi_assemblee = lire_suivi("assemblee")
    if suivi_assemblee is None:
        print("Aucune donnée trouvée. Lancez d'abord : python scripts/recuperer_donnees.py")
        sys.exit(1)

    print("Transformation des données de l'Assemblée nationale...")
    resultat = assemblee.transformer(DOSSIER_DONNEES_BRUTES)
    seances, parcours, controle = resultat["seances"], resultat["parcours"], resultat["controle"]
    sources = {
        "assemblee": {
            "nom": "Assemblée nationale",
            "type": "données ouvertes",
            "site": "https://data.assemblee-nationale.fr",
            # La date la plus ancienne des fichiers récupérés : c'est la
            # date qu'on peut garantir pour l'ensemble des données.
            "date_recuperation": min(f["date_recuperation"] for f in suivi_assemblee.values()),
        }
    }

    suivi_senat = lire_suivi("senat")
    if suivi_senat is None:
        print("Pas de données du Sénat (pages non récupérées) : le Sénat est ignoré.")
    else:
        print("Ajout des données du Sénat...")
        dossier_senat = os.path.join(DOSSIER_DONNEES_BRUTES, "senat")
        scrutins, illisibles = senat.lire_scrutins(dossier_senat)
        ordre_du_jour = senat.lire_ordre_du_jour(os.path.join(dossier_senat, "ordre-du-jour.html"))
        # Garde-fou : si plus rien n'est lisible, le site du Sénat a sans doute
        # changé. On s'arrête plutôt que de publier un calendrier incomplet.
        if not scrutins or not ordre_du_jour:
            print("ERREUR : les pages du Sénat n'ont plus la forme attendue "
                  f"({len(scrutins)} scrutins lus, {len(ordre_du_jour)} jours d'ordre du jour).")
            sys.exit(1)
        controle.update(senat.ajouter_au_calendrier(
            seances, parcours, resultat["dossiers_par_cle_senat"], scrutins, ordre_du_jour,
        ))
        controle["senat_scrutins_lus"] = len(scrutins)
        controle["senat_pages_illisibles"] = illisibles
        controle["senat_scrutins_sans_groupes"] = sum(1 for s in scrutins if s["groupes_senat"] is None)
        sources["senat"] = {
            "nom": "Sénat",
            "type": "pages publiques du site",
            "site": senat.SITE,
            "date_recuperation": suivi_senat["date_recuperation"],
        }

    suivi_conseil = lire_suivi("conseil_ministres")
    if suivi_conseil is None:
        print("Pas de comptes rendus du Conseil des ministres : le Conseil est ignoré.")
    else:
        print("Ajout des Conseils des ministres...")
        conseils, illisibles = conseil_ministres.lire_conseils(
            os.path.join(DOSSIER_DONNEES_BRUTES, "conseil_ministres"))
        # Garde-fou : si plus rien n'est lisible, le site de l'Élysée a sans doute changé.
        if not conseils:
            print("ERREUR : les comptes rendus de l'Élysée n'ont plus la forme attendue.")
            sys.exit(1)
        controle.update(conseil_ministres.ajouter_au_calendrier(seances, conseils))
        controle["conseil_pages_illisibles"] = illisibles
        sources["conseil_ministres"] = {
            "nom": "Présidence de la République",
            "type": "comptes rendus du Conseil des ministres depuis décembre 2025",
            "site": "https://www.elysee.fr",
            "date_recuperation": suivi_conseil["date_recuperation"],
        }

    # Page « texte » : journées de débat et votes sur l'ensemble de chaque texte.
    controle.update(textes.enrichir_parcours(seances, parcours))

    # Page « Députés » : chaque député et ses votes, nom par nom.
    print("Lecture des votes de chaque député...")
    resultat_deputes = deputes.transformer(DOSSIER_DONNEES_BRUTES, set(parcours))
    controle.update(resultat_deputes["controle"])

    mois = ecrire_seances_par_mois(seances, os.path.join(DOSSIER_SORTIE, "assemblee"))
    ecrire_groupes(os.path.join(DOSSIER_SORTIE, "assemblee", "groupes.json"), resultat["groupes"])
    ecrire_parcours(os.path.join(DOSSIER_SORTIE, "assemblee", "parcours"), parcours)
    ecrire_index_textes(os.path.join(DOSSIER_SORTIE, "assemblee", "textes.json"), textes.index_des_textes(parcours))
    ecrire_deputes(os.path.join(DOSSIER_SORTIE, "assemblee"), resultat_deputes)
    ecrire_meta(os.path.join(DOSSIER_SORTIE, "meta.json"), sources=sources, mois_disponibles=mois)

    print("Chiffres de contrôle :")
    for nom, valeur in controle.items():
        print(f"  {nom} : {valeur}")
    print(f"Mois écrits : {len(mois)} (de {mois[0]} à {mois[-1]})")
    print(f"Fichiers enregistrés dans {DOSSIER_SORTIE}")


if __name__ == "__main__":
    main()
