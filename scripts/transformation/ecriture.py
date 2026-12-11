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
