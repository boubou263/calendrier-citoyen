"""
Lecture des pages du site du Sénat enregistrées par recuperation/senat.py.

Entrée : donnees_brutes/senat/ (ordre du jour et pages des scrutins)
Sortie :
- les séances à venir du Sénat (au même format que les autres séances) ;
- les scrutins du Sénat (au même format que ceux de l'Assemblée, avec en
  plus le vote de chaque groupe tel que publié par le Sénat).

Ces pages sont faites pour être lues par des humains : si l'une d'elles n'a
pas la forme attendue (le Sénat a pu modifier son site), on n'invente rien.
L'information manquante reste vide et le problème est compté dans les
« chiffres de contrôle ». Le programme principal s'arrête en erreur si
plus rien n'est lisible.
"""

import glob
import html
import os
import re

from transformation.dossiers import cle_dossier_senat, lien_compte_rendu_senat

SITE = "https://www.senat.fr"
ADRESSE_ORDRE_DU_JOUR = f"{SITE}/ordre-du-jour/ordre-du-jour.html"

MOIS = {
    "janvier": 1, "fevrier": 2, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "août": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "decembre": 12, "décembre": 12,
}


# ---------------------------------------------------------------------------
# Petits outils de lecture du HTML
# ---------------------------------------------------------------------------

def texte(fragment):
    """Retire les balises HTML, décode les accents (&eacute;…) et les espaces en trop."""
    if fragment is None:
        return None
    sans_notes = re.sub(r"<sup>.*?</sup>", "", fragment, flags=re.S)  # renvois « * » vers des notes
    sans_balises = re.sub(r"<[^>]+>", " ", sans_notes)
    propre = re.sub(r"\s+", " ", html.unescape(sans_balises)).strip()
    # « l' antisémitisme » → « l'antisémitisme » (espace laissé par une balise retirée)
    propre = re.sub(r"\b(\w{1,3}['’]) ", r"\1", propre)
    return propre or None


def nombre(fragment):
    valeur = texte(fragment)
    return int(valeur) if valeur and valeur.isdigit() else None


def date_en_texte(jour, mois, annee):
    """(« 10 », « décembre », « 2026 ») → « 2026-12-10 », ou None."""
    numero_mois = MOIS.get(mois.lower())
    if not numero_mois:
        return None
    return f"{int(annee):04d}-{numero_mois:02d}-{int(jour):02d}"


def adresse_dossier(chemin):
    """« /dossier-legislatif/ppl25-284.html » → adresse complète en https."""
    if not chemin:
        return None
    chemin = re.sub(r"^https?://www\.senat\.fr", "", chemin)
    return f"{SITE}{chemin}"


# ---------------------------------------------------------------------------
# Scrutins
# ---------------------------------------------------------------------------

def lire_scrutins(dossier_senat):
    """
    Lit toutes les pages de scrutins enregistrées.
    Renvoie (liste des scrutins, nombre de pages illisibles).
    """
    scrutins, illisibles = [], 0
    for chemin in sorted(glob.glob(os.path.join(dossier_senat, "scrutins", "*", "scr*-*.html"))):
        if os.sep + "listes" + os.sep in chemin:
            continue
        session, numero = re.search(r"scr(\d{4})-(\d+)\.html$", chemin).groups()
        with open(chemin, encoding="utf-8") as fichier:
            scrutin = lire_page_scrutin(fichier.read(), int(session), int(numero))
        if scrutin is None:
            illisibles += 1
        else:
            scrutins.append(scrutin)
    scrutins.sort(key=lambda s: (s["date"], s["session"], s["numero"]))
    return scrutins, illisibles


def lire_page_scrutin(page, session, numero):
    """Extrait les informations d'une page de scrutin. Renvoie None si la page est illisible."""
    titre = re.search(r'<h1 class="page-title">(.*?)</h1>', page, re.S)
    date = None
    if titre:
        trouve = re.search(r"s[ée]ance du (\d{1,2})(?:er)? (\w+) (\d{4})", texte(titre.group(1)))
        if trouve:
            date = date_en_texte(*trouve.groups())
    if date is None:
        return None  # sans date, impossible de placer le vote dans le calendrier

    objet = re.search(r'<p class="page-lead">(.*?)</p>', page, re.S)
    badge = re.search(r'<span class="badge[^"]*">(.*?)</span>', page, re.S)
    dossier = re.search(r'href="([^"]*/dossier-legislatif/[^"#]+\.html)"', page)
    objet_texte = texte(objet.group(1)) if objet else None
    resultat = (texte(badge.group(1)) or "").lower() if badge else ""

    scrutin = {
        "chambre": "senat",
        "session": session,
        "numero": numero,
        "date": date,
        "dossier_senat": adresse_dossier(dossier.group(1)) if dossier else None,
        "titre": objet_texte,
        "type": None,
        "resultat": resultat if resultat in ("adopté", "rejeté") else None,
        "sur_l_ensemble": bool(objet_texte) and objet_texte.lower().replace("’", "'").startswith("sur l'ensemble"),
        "lien": f"{SITE}/scrutin-public/{session}/scr{session}-{numero}.html",
        **_totaux(page),
        "groupes_senat": None,
    }
    scrutin["groupes_senat"] = _groupes(page, scrutin)
    return scrutin


def _totaux(page):
    """Votants, pour, contre, abstentions, non-participants (bloc « Résultat du scrutin »)."""
    bloc = re.search(r"R&eacute;sultat du scrutin|Résultat du scrutin", page)
    debut = bloc.start() if bloc else 0
    fin = page.find("Analyse par groupes", debut)
    zone = page[debut:fin if fin > 0 else None]

    grands = {}
    for valeur, libelle in re.findall(r"<strong[^>]*>\s*(\d+)\s*</strong>\s*([^<]+)</li>", zone):
        grands[texte(libelle).lower()] = int(valeur)
    petits = {}
    for libelle, valeur in re.findall(r"<li[^>]*>([^<]+?)&nbsp;:\s*<span[^>]*>\s*(\d+)\s*</span>", zone):
        petits[texte(libelle).lower()] = int(valeur)

    return {
        "votants": grands.get("votants"),
        "pour": grands.get("pour"),
        "contre": grands.get("contre"),
        "abstentions": _premiere_valeur(petits, "abstention"),
        "non_votants": _premiere_valeur(petits, "pris part"),
    }


def _groupes(page, scrutin):
    """
    Vote de chaque groupe : [nom, pour, contre, abstentions, membres].
    Contrôle : la somme des groupes doit redonner les totaux du scrutin.
    Sinon, on renvoie None (« information non disponible ») plutôt qu'un
    tableau peut-être faux.
    """
    debut = page.find("Analyse par groupes")
    fin = page.find("Analyse d", debut + 10)
    if debut < 0:
        return None
    zone = page[debut:fin if fin > 0 else None]

    groupes = []
    for entete in re.findall(r'<div class="flex-grow-1 me-2">(.*?)</ul>', zone, re.S):
        nom_membres = re.search(r'<h3 class="accordion-title[^"]*">(.*?)</h3>', entete, re.S)
        if not nom_membres:
            return None
        trouve = re.match(r"(.*?)\s*:\s*(\d+)", texte(nom_membres.group(1)))
        if not trouve:
            return None
        nom, membres = trouve.group(1), int(trouve.group(2))
        valeurs = {}
        for libelle, valeur in re.findall(r"</svg>(.*?)&nbsp;:\s*<span[^>]*>\s*(\d+)\s*</span>", entete, re.S):
            valeurs[texte(libelle).lower()] = int(valeur)
        groupes.append([
            nom,
            _premiere_valeur(valeurs, "pour"),
            _premiere_valeur(valeurs, "contre"),
            _premiere_valeur(valeurs, "abstention"),
            membres,
        ])

    if not groupes or any(None in g for g in groupes):
        return None
    for indice, cle in ((1, "pour"), (2, "contre"), (3, "abstentions")):
        if scrutin[cle] is not None and sum(g[indice] for g in groupes) != scrutin[cle]:
            return None
    return groupes


def _premiere_valeur(valeurs, debut_du_libelle):
    for libelle, valeur in valeurs.items():
        if libelle.startswith(debut_du_libelle) or debut_du_libelle in libelle:
            return valeur
    return None


# ---------------------------------------------------------------------------
# Ordre du jour (séances à venir)
# ---------------------------------------------------------------------------

def lire_ordre_du_jour(chemin):
    """
    Renvoie la liste des prochaines séances du Sénat : une par jour, avec
    pour chaque sujet son horaire (« À 14 h 30 et le soir »), son intitulé
    et le lien vers son dossier sur le site du Sénat.
    """
    if not os.path.exists(chemin):
        return []
    with open(chemin, encoding="utf-8") as fichier:
        page = fichier.read()

    # Chaque jour commence par un titre <h2 … id="mardi_15_decembre_2026">.
    reperes = list(re.finditer(r'<h2 class="accordion-header[^"]*" id="([a-z]+)_(\d+)_([a-zéû]+)_(\d{4})">(.*?)</h2>', page, re.S))
    seances = []
    for i, repere in enumerate(reperes):
        _, jour, mois, annee, titre_jour = repere.groups()
        date = date_en_texte(jour, mois, annee)
        if date is None:
            continue
        fin = reperes[i + 1].start() if i + 1 < len(reperes) else len(page)
        zone = page[repere.end():fin]
        eventuelle = "ventuellement" in (texte(titre_jour) or "")

        debats = []
        # Un créneau horaire par « timeline-item » (on découpe sur ce repère,
        # car chaque créneau contient lui-même des listes).
        for creneau in zone.split('<li class="timeline-item">')[1:]:
            horaire = re.search(r'<h3 class="timeline-title">(.*?)</h3>', creneau, re.S)
            horaire_texte = texte(horaire.group(1)) if horaire else None
            for paragraphe in re.findall(r'<div class="activiteParagraphe1"\s*>(.*?)</div>', creneau, re.S):
                lien = re.search(r'href="([^"]*/dossier-legislatif/[^"#]+\.html)"', paragraphe)
                debats.append({
                    "id": None,
                    "type": None,
                    "horaire": horaire_texte,
                    "intitule": texte(paragraphe),
                    "procedure": None,
                    "dossier": None,
                    "lien_dossier": None,
                    "lien_senat": adresse_dossier(lien.group(1)) if lien else None,
                    "votes": [],
                })

        seances.append({
            "id": f"senat-{date}",
            "chambre": "senat",
            "source": "senat",
            "date": date,
            "debut": f"{date}T00:00:00",
            "heure_connue": False,
            "fin": None,
            "etat": "Éventuelle" if eventuelle else "Prévue",
            "rang_dans_la_journee": None,
            "lien_agenda": f"{ADRESSE_ORDRE_DU_JOUR}#{repere.group(1)}_{jour}_{mois}_{annee}",
            "lien_compte_rendu": None,
            "debats": debats,
            "autres_votes": [],
        })
    return seances


# ---------------------------------------------------------------------------
# Séance du Sénat créée pour des votes (quand l'Assemblée ne l'a pas publiée)
# ---------------------------------------------------------------------------

def seance_pour_votes(date):
    return {
        "id": f"senat-{date}",
        "chambre": "senat",
        "source": "senat",
        "date": date,
        "debut": f"{date}T00:00:00",
        "heure_connue": False,
        "fin": None,
        "etat": "Confirmé",
        "rang_dans_la_journee": None,
        "lien_agenda": None,
        "lien_compte_rendu": lien_compte_rendu_senat(date),
        "debats": [],
        "autres_votes": [],
    }


# ---------------------------------------------------------------------------
# Ajout du Sénat au calendrier
# ---------------------------------------------------------------------------

def ajouter_au_calendrier(seances, parcours, dossiers_assemblee, scrutins, ordre_du_jour):
    """
    Complète la liste des séances (modifiée sur place) avec les données du Sénat :
    - chaque scrutin est placé dans la séance du Sénat du même jour, sous le
      texte correspondant (même dossier) ; si l'Assemblée n'a pas publié cette
      séance, on la crée (avec le lien vers le compte rendu du Sénat) ;
    - les prochaines séances de l'ordre du jour du Sénat sont ajoutées ;
    - dans le parcours des textes, l'étape « Sénat » renvoie au vote sur
      l'ensemble du texte quand on le connaît.

    `dossiers_assemblee` : { clé du dossier au Sénat : dossier de l'Assemblée }
    (titre, identifiant, étapes), pour relier les deux sans rien deviner.

    Renvoie des chiffres de contrôle.
    """
    controle = {"senat_votes_sous_un_texte": 0, "senat_votes_autres": 0, "senat_seances_creees": 0}
    seances_senat = {s["date"]: s for s in seances if s["chambre"] == "senat"}

    for scrutin in scrutins:
        seance = seances_senat.get(scrutin["date"])
        if seance is None:
            seance = seance_pour_votes(scrutin["date"])
            seances.append(seance)
            seances_senat[scrutin["date"]] = seance
            controle["senat_seances_creees"] += 1

        cle = cle_dossier_senat(scrutin["dossier_senat"])
        vote = {k: v for k, v in scrutin.items() if k not in ("date", "dossier_senat", "session")}
        if cle is None:
            seance["autres_votes"].append(vote)
            controle["senat_votes_autres"] += 1
            continue
        debat = next((d for d in seance["debats"] if cle_dossier_senat(d.get("lien_senat")) == cle), None)
        if debat is None:
            debat = _debat_pour_dossier(scrutin["dossier_senat"], dossiers_assemblee.get(cle), parcours)
            seance["debats"].append(debat)
        if not debat["intitule"]:
            # Texte inconnu de l'Assemblée : on reprend son nom tel que le Sénat
            # l'écrit dans l'objet du vote (« … de la proposition de loi visant à … »).
            debat["intitule"] = titre_depuis_objet(scrutin["titre"])
        debat["votes"].append(vote)
        controle["senat_votes_sous_un_texte"] += 1

    # Prochaines séances (l'Assemblée ne publie que les séances passées du Sénat).
    for seance in ordre_du_jour:
        if seance["date"] in seances_senat:
            continue
        for debat in seance["debats"]:
            dossier = dossiers_assemblee.get(cle_dossier_senat(debat["lien_senat"]))
            if dossier:
                _relier_au_dossier_assemblee(debat, dossier, parcours)
        seances.append(seance)
        seances_senat[seance["date"]] = seance
    controle["senat_jours_a_venir"] = sum(1 for s in ordre_du_jour if s["date"] in seances_senat)

    # Dans les parcours : lien vers le vote du Sénat sur l'ensemble du texte.
    votes_ensemble = {
        (cle_dossier_senat(s["dossier_senat"]), s["date"]): s["lien"]
        for s in scrutins if s["sur_l_ensemble"] and s["dossier_senat"]
    }
    for texte_parcours in parcours.values():
        cle = cle_dossier_senat(texte_parcours.get("lien_senat"))
        for etape in texte_parcours["etapes"]:
            if etape["chambre"] == "Sénat" and (cle, etape["date"]) in votes_ensemble:
                etape["lien"] = votes_ensemble[(cle, etape["date"])]

    seances.sort(key=lambda s: (s["date"], s["chambre"] == "senat", s["debut"]))
    return controle


def titre_depuis_objet(objet):
    """
    « sur l'article 2 de la proposition de loi visant à … » → « Proposition de loi visant à … »
    Renvoie None si l'objet ne nomme pas de texte.
    """
    if not objet:
        return None
    trouve = re.search(
        r"\b(?:de la |du |de l['’])((?:proposition|projet) de (?:loi|résolution).*)$", objet, re.I
    )
    if not trouve:
        return None
    titre = trouve.group(1)
    return titre[0].upper() + titre[1:]


def _debat_pour_dossier(adresse_senat, dossier_assemblee, parcours):
    """Sujet créé pour ranger les votes d'un texte que la séance ne mentionnait pas."""
    debat = {
        "id": None, "type": None, "intitule": None, "procedure": None,
        "dossier": None, "lien_dossier": None,
        "lien_senat": adresse_senat, "votes": [],
    }
    if dossier_assemblee:
        _relier_au_dossier_assemblee(debat, dossier_assemblee, parcours)
    return debat


def _relier_au_dossier_assemblee(debat, dossier, parcours):
    """Ajoute au sujet le titre, le lien et le parcours connus par l'Assemblée."""
    debat["dossier"] = dossier["uid"]
    debat["lien_dossier"] = dossier["lien_assemblee"]
    # Pour un sujet créé à partir d'un vote, le titre vient du dossier.
    debat["intitule"] = debat.get("intitule") or dossier["titre"]
    debat["parcours"] = bool(dossier["etapes"])
    if dossier["etapes"] and dossier["uid"] not in parcours:
        parcours[dossier["uid"]] = {
            "titre": dossier["titre"],
            "lien_assemblee": dossier["lien_assemblee"],
            "lien_senat": dossier["lien_senat"],
            "etapes": dossier["etapes"],
        }
