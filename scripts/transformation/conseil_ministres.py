"""
Lecture des comptes rendus du Conseil des ministres (pages du site de l'Élysée).

Chaque compte rendu devient une entrée du calendrier, rangée avec les séances
du Parlement (chambre « conseil »). On en garde :
- la date du Conseil ;
- le sommaire publié en tête du compte rendu : les rubriques (projets de loi,
  ordonnances, décrets, communications, mesures d'ordre individuel) et, sous
  chacune, les sujets, tels que l'Élysée les écrit ;
- le lien vers la page du compte rendu.

Le texte des sujets n'est jamais réécrit ni complété. Les projets de loi ne
sont pas reliés aux dossiers du Parlement : aucun identifiant commun ne le
permet sans deviner (voir docs/exploration-phase-c.md).
"""

import glob
import html
import os
import re

from recuperation.conseil_ministres import PREFIXE_PAGES

MOIS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
}

# Les rubriques sont écrites en majuscules, parfois sans accents : on les
# présente en minuscules. Une rubrique inconnue est gardée telle quelle.
NOMS_RUBRIQUES = {
    "PROJET DE LOI": "Projet de loi",
    "PROJETS DE LOI": "Projets de loi",
    "PROJET DE LOI ORGANIQUE": "Projet de loi organique",
    "PROJETS DE LOI ORGANIQUE": "Projets de loi organique",
    "PROJETS DE LETTRE": "Projets de lettre",
    "ORDONNANCE": "Ordonnance",
    "ORDONNANCES": "Ordonnances",
    "DECRET": "Décret",
    "DECRETS": "Décrets",
    "COMMUNICATION": "Communication",
    "COMMUNICATIONS": "Communications",
    "MESURE D'ORDRE INDIVIDUEL": "Mesure d'ordre individuel",
    "MESURES D'ORDRE INDIVIDUEL": "Mesures d'ordre individuel",
}


def texte(morceau_html):
    """Texte lisible d'un morceau de page : sans balises, espaces normalisés."""
    sans_balises = re.sub(r"<[^>]+>", "", morceau_html)
    return re.sub(r"\s+", " ", html.unescape(sans_balises).replace("\xa0", " ")).strip()


def nom_rubrique(titre):
    cle = titre.upper().replace("’", "'").replace("É", "E").replace("È", "E")
    return NOMS_RUBRIQUES.get(re.sub(r"\s+", " ", cle), titre)


def date_depuis_adresse(chemin):
    """
    « …-du-mercredi-1er-juillet-2026 » → « 2026-07-01 ».
    La fin de l'adresse donne la date du Conseil (le début de l'adresse donne
    la date de publication, parfois le lendemain).
    """
    trouve = re.search(r"-(\d{1,2})(?:er)?-([a-z]+)-(\d{4})$", chemin)
    if not trouve or trouve.group(2) not in MOIS:
        return None
    jour, mois, annee = int(trouve.group(1)), MOIS[trouve.group(2)], int(trouve.group(3))
    return f"{annee:04d}-{mois:02d}-{jour:02d}"


def lire_page(page, chemin):
    """Renvoie le Conseil décrit par une page, ou None si la page n'a pas la forme attendue."""
    date = date_depuis_adresse(chemin)
    debut = page.find('reset-last-space ck-styled')
    if date is None or debut < 0:
        return None
    sommaire = page[debut:page.find("</div>", debut)]

    rubriques = []
    for balise, contenu in re.findall(r"<(h2|li)[^>]*>(.*?)</\1>", sommaire, re.S):
        if balise == "h2":
            rubriques.append({"nom": nom_rubrique(texte(contenu)), "sujets": []})
        elif rubriques and texte(contenu):
            rubriques[-1]["sujets"].append(texte(contenu))
    if not rubriques:
        return None

    return {
        "id": f"conseil-{date}",
        "chambre": "conseil",
        "source": "elysee",
        "date": date,
        "debut": f"{date}T00:00:00",
        "heure_connue": False,
        "lien_compte_rendu": PREFIXE_PAGES + chemin,
        "rubriques": rubriques,
        "debats": [],
        "autres_votes": [],
    }


def lire_conseils(dossier):
    """Lit toutes les pages enregistrées. Renvoie (conseils, nombre de pages illisibles)."""
    conseils, illisibles = [], 0
    for fichier in sorted(glob.glob(os.path.join(dossier, "comptes_rendus", "*.html"))):
        # Nom du fichier : « 2026_12_09_compte-rendu-… » → adresse « 2026/12/09/compte-rendu-… ».
        nom = os.path.basename(fichier)[:-len(".html")]
        # (les 10 premiers caractères sont la date, puis vient un « _ » à remplacer aussi).
        chemin = nom[:10].replace("_", "/") + "/" + nom[11:]
        with open(fichier, encoding="utf-8") as f:
            conseil = lire_page(f.read(), chemin)
        if conseil is None:
            print(f"    Page illisible : {nom}")
            illisibles += 1
        else:
            conseils.append(conseil)
    return conseils, illisibles


def ajouter_au_calendrier(seances, conseils):
    """Ajoute les Conseils aux séances (un seul Conseil par date) et trie le tout."""
    deja = {s["id"] for s in seances}
    ajoutes = 0
    for conseil in conseils:
        if conseil["id"] not in deja:
            seances.append(conseil)
            deja.add(conseil["id"])
            ajoutes += 1
    # Dans une journée : le Conseil des ministres (le matin) d'abord, puis l'Assemblée, puis le Sénat.
    ordre = {"conseil": 0, "senat": 2}
    seances.sort(key=lambda s: (s["date"], ordre.get(s.get("chambre"), 1), s["debut"]))
    return {"conseils_ajoutes": ajoutes}
