"""
Outils génériques pour lire les fichiers téléchargés.
Utilisables pour toutes les sources (Assemblée nationale, plus tard Sénat…).
"""

import json
import zipfile


def lire_json_dans_zip(chemin_zip, dossier=None):
    """
    Parcourt une archive .zip et renvoie, un par un, le contenu de chaque
    fichier .json qu'elle contient (déjà converti en dictionnaire Python).

    `dossier` (facultatif) limite la lecture aux fichiers dont le chemin
    contient ce texte, par exemple "/organe/".

    On lit directement dans l'archive, sans la décompresser sur le disque.
    """
    with zipfile.ZipFile(chemin_zip) as archive:
        for nom in archive.namelist():
            if nom.endswith(".json") and (dossier is None or dossier in nom):
                with archive.open(nom) as fichier:
                    yield json.load(fichier)


def en_liste(valeur):
    """
    Les données de l'Assemblée viennent du format XML converti en JSON :
    quand il y a un seul élément, on reçoit l'élément seul ; quand il y en a
    plusieurs, on reçoit une liste ; quand il n'y en a pas, on reçoit null.
    Cette fonction renvoie toujours une liste, pour simplifier la suite.
    """
    if valeur is None:
        return []
    if isinstance(valeur, list):
        return valeur
    return [valeur]


def en_nombre(valeur):
    """Convertit un texte en nombre entier, ou renvoie None si c'est impossible."""
    try:
        return int(valeur)
    except (TypeError, ValueError):
        return None
