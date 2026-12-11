"""
Enregistrement des fichiers lus par le site.

On découpe les séances par mois (un fichier par mois) : le site ne charge
ainsi que le mois affiché, ce qui est plus rapide, surtout sur mobile.
"""

import glob
import json
import os
from datetime import datetime, timezone


def ecrire_seances_par_mois(seances, dossier_sortie):
    """
    Écrit un fichier seances-AAAA-MM.json par mois dans `dossier_sortie`.
    Les anciens fichiers sont supprimés d'abord, pour ne pas garder un mois
    qui n'existerait plus dans les données.

    Renvoie la liste triée des mois écrits (ex. ["2024-07", "2024-09", …]).
    """
    par_mois = {}
    for seance in seances:
        mois = seance["date"][:7]  # « 2026-12-10 » → « 2026-12 »
        par_mois.setdefault(mois, []).append(seance)

    os.makedirs(dossier_sortie, exist_ok=True)
    for ancien in glob.glob(os.path.join(dossier_sortie, "seances-*.json")):
        os.remove(ancien)

    for mois, seances_du_mois in par_mois.items():
        _ecrire_json(os.path.join(dossier_sortie, f"seances-{mois}.json"), seances_du_mois)

    return sorted(par_mois)


def ecrire_parcours(dossier_sortie, parcours):
    """
    Écrit un petit fichier par texte : parcours/<identifiant>.json.
    Le site ne le charge que si l'on ouvre « Parcours du texte ».
    Les anciens fichiers sont supprimés d'abord.
    """
    os.makedirs(dossier_sortie, exist_ok=True)
    for ancien in glob.glob(os.path.join(dossier_sortie, "*.json")):
        os.remove(ancien)
    for uid, contenu in parcours.items():
        _ecrire_json(os.path.join(dossier_sortie, f"{uid}.json"), contenu)


def ecrire_index_textes(chemin, index):
    """Écrit la liste de tous les textes (page « Tous les textes »)."""
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    _ecrire_json(chemin, index)


def ecrire_deputes(dossier_sortie, deputes):
    """
    Écrit les fichiers de la page « Députés » dans `dossier_sortie` :
    - deputes.json : la liste courte de tous les députés ;
    - deputes/<identifiant>.json : un député et tous ses votes, par mois ;
    - scrutins/<AAAA-MM>.json : titre, date et résultat des scrutins du mois ;
    - scrutins-principaux.json : votes sur un texte entier et motions de censure ;
    - votes/<numéro>.json : le vote de chaque député pour un scrutin, groupe par groupe.
    Les anciens fichiers sont supprimés d'abord.
    """
    champs_liste = ("id", "civilite", "prenom", "nom", "nom_tri", "departement",
                    "num_departement", "circonscription", "groupe", "en_fonction")
    liste = []
    for depute in deputes["liste"]:
        courte = {champ: depute[champ] for champ in champs_liste}
        courte["fin"] = depute["mandats"][-1]["fin"]
        liste.append(courte)
    _ecrire_json(os.path.join(dossier_sortie, "deputes.json"), liste)

    for sous_dossier in ("deputes", "scrutins", "votes"):
        os.makedirs(os.path.join(dossier_sortie, sous_dossier), exist_ok=True)
        for ancien in glob.glob(os.path.join(dossier_sortie, sous_dossier, "*.json")):
            os.remove(ancien)

    for depute in deputes["liste"]:
        contenu = {**depute, "votes": deputes["votes"].get(depute["id"], {})}
        _ecrire_json(os.path.join(dossier_sortie, "deputes", f"{depute['id']}.json"), contenu)
    for mois, scrutins in deputes["catalogue"].items():
        _ecrire_json(os.path.join(dossier_sortie, "scrutins", f"{mois}.json"), scrutins)
    _ecrire_json(os.path.join(dossier_sortie, "scrutins-principaux.json"), deputes["principaux"])
    for numero, detail in deputes["details"].items():
        _ecrire_json(os.path.join(dossier_sortie, "votes", f"{numero}.json"), detail)


def ecrire_groupes(chemin, groupes):
    """Écrit la liste des groupes politiques (nom, sigle, couleur)."""
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    _ecrire_json(chemin, groupes, lisible=True)


def ecrire_meta(chemin, sources, mois_disponibles):
    """
    Écrit meta.json : les informations générales affichées sur le site
    (sources des données, date de mise à jour, mois disponibles).
    """
    meta = {
        "date_generation": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mois_disponibles": mois_disponibles,
        "sources": sources,
    }
    _ecrire_json(chemin, meta, lisible=True)


def _ecrire_json(chemin, donnees, lisible=False):
    """
    Enregistre des données au format JSON (encodage UTF-8, accents conservés).
    Les fichiers de séances sont écrits sans espaces inutiles pour être plus légers.
    """
    with open(chemin, "w", encoding="utf-8") as fichier:
        if lisible:
            json.dump(donnees, fichier, ensure_ascii=False, indent=2)
        else:
            json.dump(donnees, fichier, ensure_ascii=False, separators=(",", ":"))
