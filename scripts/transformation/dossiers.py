"""
Transformation des dossiers législatifs de l'Assemblée nationale.

Entrée : l'archive dossiers.zip de donnees_brutes/assemblee/
Sortie, pour chaque dossier (un texte de loi, une résolution…) :
- son titre et ses liens officiels (Assemblée nationale, Sénat) ;
- son parcours : la liste simplifiée de ses grandes étapes (lectures à
  l'Assemblée et au Sénat, commission mixte paritaire, Conseil
  constitutionnel, promulgation) ;
- les décisions prises en séance au Sénat, pour les afficher sous les
  séances du Sénat (le Sénat ne publie pas ici le détail des voix).

Voir docs/exploration-phase-a.md pour la description des données.
"""

import re

from transformation.lecture import en_liste, lire_json_dans_zip

LEGISLATURE = 17


# ---------------------------------------------------------------------------
# Liens officiels (adresses vérifiées le 11 décembre 2026)
# ---------------------------------------------------------------------------

def lien_dossier_assemblee(uid):
    return f"https://www.assemblee-nationale.fr/dyn/{LEGISLATURE}/dossiers/{uid}"


def lien_compte_rendu_senat(date):
    """Compte rendu d'une journée de séance au Sénat (date « 2026-12-10 »)."""
    jour = date.replace("-", "")
    return f"https://www.senat.fr/seances/s{jour[:6]}/s{jour}/"


def lien_scrutin(numero):
    return f"https://www.assemblee-nationale.fr/dyn/{LEGISLATURE}/scrutins/{numero}"


def cle_dossier_senat(adresse):
    """
    Identifiant court d'un dossier du Sénat, tiré de son adresse :
    « https://www.senat.fr/dossier-legislatif/ppl25-284.html » → « ppl25-284 ».
    """
    if not adresse:
        return None
    trouve = re.search(r"/([a-z0-9-]+)\.html$", adresse)
    return trouve.group(1) if trouve else None


def en_https(adresse):
    """Les données donnent parfois d'anciennes adresses en « http:// »."""
    if not adresse:
        return None
    return re.sub(r"^http://", "https://", adresse)


# ---------------------------------------------------------------------------
# Étapes retenues pour le parcours
# ---------------------------------------------------------------------------

CHAMBRES = {"AN": "Assemblée nationale", "SN": "Sénat"}

# Code d'une lecture (après « AN » ou « SN ») → nom affiché.
LECTURES = {
    "1": "1re lecture",
    "2": "2e lecture",
    "3": "3e lecture",
    "NLEC": "Nouvelle lecture",
    "LDEF": "Lecture définitive",
    "LUNI": "Lecture unique",
}
CODE_LECTURE = re.compile(r"^(AN|SN)(1|2|3|NLEC|LDEF|LUNI)$")


def lire_dossiers(chemin_dossiers_zip):
    """
    Renvoie un dictionnaire { identifiant du dossier : informations }.
    Chaque dossier contient :
        titre, lien_assemblee, lien_senat, etapes (le parcours),
        decisions_senat ({ identifiant de séance : décision })
    """
    dossiers = {}
    for contenu in lire_json_dans_zip(chemin_dossiers_zip, dossier="/dossierParlementaire/"):
        dossier = contenu["dossierParlementaire"]
        uid = dossier["uid"]
        titre = dossier.get("titreDossier") or {}
        actes = en_liste((dossier.get("actesLegislatifs") or {}).get("acteLegislatif"))
        dossiers[uid] = {
            "titre": titre.get("titre"),
            "lien_assemblee": lien_dossier_assemblee(uid),
            "lien_senat": en_https(titre.get("senatChemin")),
            "etapes": _parcours(actes),
            "decisions_senat": _decisions_senat(actes),
        }
    return dossiers


def _parcours(actes):
    """Transforme l'arbre des actes en une liste d'étapes simples, dans l'ordre."""
    etapes = []
    for acte in actes:
        code = acte["codeActe"]
        lecture = CODE_LECTURE.match(code)
        if lecture:
            etapes.append(_etape_lecture(acte, CHAMBRES[lecture.group(1)], LECTURES[lecture.group(2)]))
        elif code == "CMP":
            etapes.extend(_etapes_cmp(acte))
        elif code == "CC":
            etapes.append(_etape_conseil_constitutionnel(acte))
        elif code == "PROM":
            etapes.append(_etape_promulgation(acte))
        # Les autres codes (rapports, missions d'information…) ne font pas
        # partie du parcours d'une loi : on les ignore.

    # Les données ne sont pas toujours dans l'ordre (ex. promulgation placée
    # avant la décision du Conseil constitutionnel) : on trie par date.
    # Une étape sans décision est placée à sa date de dépôt ; sans aucune
    # date, elle reste à la fin. Le tri garde l'ordre d'origine en cas d'égalité.
    etapes.sort(key=lambda etape: etape["date"] or etape["depot"] or "9999")
    return etapes


def _etape_lecture(acte, chambre, nom):
    code = acte["codeActe"]
    depot = _premier(acte, f"{code}-DEPOT")
    decision = _dernier(acte, f"{code}-DEBATS-DEC")
    retrait = _premier(acte, f"{code}-RTRINI")
    etape = {
        "etape": nom,
        "chambre": chambre,
        "depot": _date(depot),
        "date": None,
        "resultat": None,
        "lien": None,
    }
    if decision:
        etape["date"] = _date(decision)
        etape["resultat"] = (decision.get("statutConclusion") or {}).get("libelle")
        etape["lien"] = _lien_decision(decision, chambre)
    elif retrait:
        etape["date"] = _date(retrait)
        etape["resultat"] = "retiré"
    return etape


def _etapes_cmp(acte):
    """La commission mixte paritaire, puis le vote de son texte dans chaque assemblée."""
    decision = _premier(acte, "CMP-DEC")
    etapes = [{
        "etape": "Commission mixte paritaire",
        "chambre": None,
        "depot": _date(_premier(acte, "CMP-SAISIE")),
        "date": _date(decision),
        "resultat": (decision.get("statutConclusion") or {}).get("libelle") if decision else None,
        "lien": None,
    }]
    votes = []
    for sigle in ("AN", "SN"):
        vote = _dernier(acte, f"CMP-DEBATS-{sigle}-DEC")
        if vote:
            votes.append({
                "etape": "Texte de la commission mixte paritaire",
                "chambre": CHAMBRES[sigle],
                "depot": None,
                "date": _date(vote),
                "resultat": (vote.get("statutConclusion") or {}).get("libelle"),
                "lien": _lien_decision(vote, CHAMBRES[sigle]),
            })
    # Les deux assemblées votent dans un ordre variable : on suit les dates.
    votes.sort(key=lambda etape: etape["date"] or "")
    return etapes + votes


def _etape_conseil_constitutionnel(acte):
    conclusion = _premier(acte, "CC-CONCLUSION")
    saisine = _premier_commencant_par(acte, "CC-SAISIE")
    return {
        "etape": "Conseil constitutionnel",
        "chambre": None,
        "depot": _date(saisine),
        "date": _date(conclusion),
        "resultat": (conclusion.get("statutConclusion") or {}).get("libelle") if conclusion else None,
        "lien": en_https(conclusion.get("urlConclusion")) if conclusion else None,
    }


def _etape_promulgation(acte):
    publication = _premier(acte, "PROM-PUB") or {}
    info_jo = publication.get("infoJO") or {}
    numero = publication.get("codeLoi")
    return {
        "etape": "Promulgation",
        "chambre": None,
        "depot": None,
        "date": _date(publication),
        "resultat": f"loi n° {numero}" if numero else None,
        "lien": en_https(info_jo.get("urlLegifrance")),
    }


def _lien_decision(decision, chambre):
    """Lien vers le vote (Assemblée) ou le compte rendu de la séance (Sénat)."""
    if chambre == CHAMBRES["AN"]:
        votes = en_liste((decision.get("voteRefs") or {}).get("voteRef"))
        if votes:
            # « VTANR5L17V8430 » → scrutin n° 8430 (le dernier vote est celui sur l'ensemble).
            return lien_scrutin(int(votes[-1].rsplit("V", 1)[1]))
        return None
    date = _date(decision)
    return lien_compte_rendu_senat(date) if date else None


def _decisions_senat(actes):
    """{ identifiant de séance du Sénat : décision (« adopté », « modifié »…) }"""
    decisions = {}
    for acte in _tous(actes):
        code = acte["codeActe"]
        reunion = acte.get("reunionRef") or ""
        if reunion.startswith("RUSN") and code.endswith("-DEC"):
            libelle = (acte.get("statutConclusion") or {}).get("libelle")
            if libelle:
                decisions[reunion] = libelle
    return decisions


# ---------------------------------------------------------------------------
# Petits outils de parcours de l'arbre des actes
# ---------------------------------------------------------------------------

def _tous(actes):
    """Tous les actes, à tous les niveaux de l'arbre, dans l'ordre."""
    for acte in actes:
        yield acte
        yield from _tous(en_liste((acte.get("actesLegislatifs") or {}).get("acteLegislatif")))


def _sous_actes(acte):
    return _tous(en_liste((acte.get("actesLegislatifs") or {}).get("acteLegislatif")))


def _premier(acte, code):
    return next((a for a in _sous_actes(acte) if a["codeActe"] == code), None)


def _premier_commencant_par(acte, debut):
    return next((a for a in _sous_actes(acte) if a["codeActe"].startswith(debut)), None)


def _dernier(acte, code):
    trouves = [a for a in _sous_actes(acte) if a["codeActe"] == code]
    return trouves[-1] if trouves else None


def _date(acte):
    """« 2026-07-21T00:00:00.000+02:00 » → « 2026-07-21 », ou None."""
    if not acte or not acte.get("dateActe"):
        return None
    return acte["dateActe"][:10]
