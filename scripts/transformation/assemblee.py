"""
Transformation des données de l'Assemblée nationale.

Entrée : les archives agenda.zip et scrutins.zip de donnees_brutes/assemblee/
Sortie : une liste de séances simplifiées, chacune avec ses débats et ses votes.

Règles importantes (voir docs/exploration-donnees.md) :
- on garde seulement les séances publiques de l'Assemblée (organe PO838901) ;
- on écarte les séances et les points de l'ordre du jour « Supprimé » ;
- on n'invente rien : une information absente reste vide (None),
  et c'est le site qui affichera « information non disponible ».
"""

import os

from transformation.lecture import en_liste, en_nombre, lire_json_dans_zip

# Identifiant de la « séance publique » de l'Assemblée dans les données.
ORGANE_SEANCE_PUBLIQUE = "PO838901"

# État donné aux séances et points annulés ou déplacés.
ETAT_SUPPRIME = "Supprimé"

# Législature en cours, utilisée dans les adresses du site officiel.
LEGISLATURE = 17


# ---------------------------------------------------------------------------
# Liens vers le site officiel de l'Assemblée nationale
# (adresses vérifiées lors de l'étape 1)
# ---------------------------------------------------------------------------

def lien_agenda(date, uid_seance):
    """Page de l'agenda du jour, positionnée sur la séance."""
    return f"https://www2.assemblee-nationale.fr/agendas/les-agendas/{date}#odj-OMC_{uid_seance}"


def lien_compte_rendu(reference):
    """Compte rendu officiel d'une séance (seulement après la séance)."""
    return f"https://www.assemblee-nationale.fr/dyn/{LEGISLATURE}/comptes-rendus/seance/{reference}"


def lien_dossier(reference):
    """Dossier législatif : tout le parcours d'un texte."""
    return f"https://www.assemblee-nationale.fr/dyn/{LEGISLATURE}/dossiers/{reference}"


def lien_scrutin(legislature, numero):
    """Analyse détaillée d'un vote."""
    return f"https://www.assemblee-nationale.fr/dyn/{legislature}/scrutins/{numero}"


# ---------------------------------------------------------------------------
# Lecture des séances
# ---------------------------------------------------------------------------

def lire_seances(chemin_agenda_zip):
    """
    Renvoie deux choses :
    - la liste des séances publiques de l'Assemblée, simplifiées ;
    - un dictionnaire des séances remplacées : { ancien identifiant → nouveau }.

    Pourquoi des séances remplacées ? Il arrive que l'Assemblée recrée une
    séance : l'ancienne passe à « Supprimé », une nouvelle « Confirmé » la
    remplace avec le même compte rendu. Mais les votes pointent parfois encore
    vers l'ancienne. On s'en sert pour les rediriger vers la bonne séance.
    """
    gardees = []
    supprimees = []
    for contenu in lire_json_dans_zip(chemin_agenda_zip):
        reunion = contenu["reunion"]
        if not _est_seance_publique(reunion):
            continue
        if reunion["cycleDeVie"]["etat"] == ETAT_SUPPRIME:
            supprimees.append(reunion)
        else:
            gardees.append(reunion)

    # Séance gardée correspondant à chaque compte rendu.
    par_compte_rendu = {r["compteRenduRef"]: r["uid"] for r in gardees if r.get("compteRenduRef")}
    remplacements = {
        r["uid"]: par_compte_rendu[r["compteRenduRef"]]
        for r in supprimees
        if r.get("compteRenduRef") in par_compte_rendu
    }

    seances = [_simplifier_seance(r) for r in gardees]
    seances.sort(key=lambda seance: seance["debut"])
    return seances, remplacements


def _est_seance_publique(reunion):
    return (
        reunion.get("@xsi:type") == "seance_type"
        and reunion.get("organeReuniRef") == ORGANE_SEANCE_PUBLIQUE
    )


def _simplifier_seance(reunion):
    uid = reunion["uid"]
    debut = reunion["timeStampDebut"]
    date = debut[:10]  # « 2026-12-10T09:00:00.000+01:00 » → « 2026-12-10 »
    identifiants = reunion.get("identifiants") or {}
    reference_cr = reunion.get("compteRenduRef")

    points = []
    for point in en_liste((reunion["ODJ"].get("pointsODJ") or {}).get("pointODJ")):
        if point["cycleDeVie"]["etat"] != ETAT_SUPPRIME:
            points.append(_simplifier_point(point))

    return {
        "id": uid,
        "date": date,
        "debut": debut,
        "fin": reunion.get("timeStampFin"),  # souvent absent
        "etat": reunion["cycleDeVie"]["etat"],
        "rang_dans_la_journee": identifiants.get("quantieme"),  # « Première », « Deuxième »…
        "lien_agenda": lien_agenda(date, uid),
        "lien_compte_rendu": lien_compte_rendu(reference_cr) if reference_cr else None,
        "debats": points,
        "autres_votes": [],  # votes de la séance qu'on ne sait pas rattacher à un débat
    }


def _simplifier_point(point):
    reference_dossier = (point.get("dossiersLegislatifsRefs") or {}).get("dossierRef")
    return {
        "id": point["uid"],
        "type": point.get("typePointODJ"),  # « Discussion », « Questions au Gouvernement »…
        "intitule": point.get("objet"),
        "procedure": point.get("procedure"),
        "dossier": reference_dossier,
        "lien_dossier": lien_dossier(reference_dossier) if reference_dossier else None,
        "votes": [],
    }


# ---------------------------------------------------------------------------
# Lecture des votes (scrutins)
# ---------------------------------------------------------------------------

def lire_scrutins(chemin_scrutins_zip):
    """Renvoie la liste des votes, simplifiés, sans le détail par député."""
    scrutins = []
    for contenu in lire_json_dans_zip(chemin_scrutins_zip):
        scrutins.append(_simplifier_scrutin(contenu["scrutin"]))
    scrutins.sort(key=lambda vote: vote["numero"])
    return scrutins


def _simplifier_scrutin(scrutin):
    numero = int(scrutin["numero"])
    titre = scrutin.get("titre")
    synthese = scrutin.get("syntheseVote") or {}
    decompte = synthese.get("decompte") or {}
    dossier = ((scrutin.get("objet") or {}).get("dossierLegislatif") or {}).get("dossierRef")

    return {
        "numero": numero,
        "date": scrutin.get("dateScrutin"),
        "seance": scrutin.get("seanceRef"),
        "dossier": dossier,
        "titre": titre,
        "type": (scrutin.get("typeVote") or {}).get("libelleTypeVote"),
        "resultat": (scrutin.get("sort") or {}).get("code"),  # « adopté » ou « rejeté »
        "pour": en_nombre(decompte.get("pour")),
        "contre": en_nombre(decompte.get("contre")),
        "abstentions": en_nombre(decompte.get("abstentions")),
        "votants": en_nombre(synthese.get("nombreVotants")),
        # Nombre de voix « pour » nécessaires (pour une motion de censure :
        # la majorité absolue des députés, soit 289 quand les 577 sièges sont pourvus).
        "voix_necessaires": en_nombre(synthese.get("nbrSuffragesRequis")),
        # Vrai quand le vote porte sur le texte entier (et pas un article ou un amendement).
        "sur_l_ensemble": _porte_sur_l_ensemble(titre),
        "lien": lien_scrutin(scrutin.get("legislature", LEGISLATURE), numero),
    }


def _porte_sur_l_ensemble(titre):
    if not titre:
        return False
    return titre.lower().replace("’", "'").startswith("l'ensemble")


# ---------------------------------------------------------------------------
# Rattachement des votes aux séances et aux débats
# ---------------------------------------------------------------------------

def rattacher_votes(seances, scrutins, remplacements):
    """
    Place chaque vote dans sa séance, puis dans le débat qui porte sur le même
    dossier législatif. Si aucun débat ne correspond, le vote va dans
    « autres_votes » de la séance.

    `remplacements` redirige les votes d'une séance recréée vers la nouvelle
    (voir lire_seances).

    Renvoie le nombre de votes dont la séance est introuvable (pour contrôle).
    """
    seances_par_id = {seance["id"]: seance for seance in seances}
    votes_sans_seance = 0

    for vote in scrutins:
        if vote["seance"] in remplacements:
            vote["seance"] = remplacements[vote["seance"]]
        seance = seances_par_id.get(vote["seance"])
        if seance is None:
            votes_sans_seance += 1
            continue

        debat = _trouver_debat(seance, vote["dossier"])
        if debat is not None:
            debat["votes"].append(vote)
        else:
            seance["autres_votes"].append(vote)

    return votes_sans_seance


def _trouver_debat(seance, dossier):
    """Renvoie le premier débat de la séance qui porte sur ce dossier, ou None."""
    if not dossier:
        return None
    for debat in seance["debats"]:
        if debat["dossier"] == dossier:
            return debat
    return None


# ---------------------------------------------------------------------------
# Point d'entrée de ce module
# ---------------------------------------------------------------------------

def transformer(dossier_donnees_brutes):
    """
    Lit les archives de l'Assemblée et renvoie un dictionnaire :
    - "seances" : la liste des séances avec leurs débats et votes ;
    - "controle" : quelques chiffres pour vérifier que tout s'est bien passé.
    """
    dossier = os.path.join(dossier_donnees_brutes, "assemblee")
    seances, remplacements = lire_seances(os.path.join(dossier, "agenda.zip"))
    scrutins = lire_scrutins(os.path.join(dossier, "scrutins.zip"))
    votes_sans_seance = rattacher_votes(seances, scrutins, remplacements)

    return {
        "seances": seances,
        "controle": {
            "seances": len(seances),
            "seances_recreees": len(remplacements),
            "debats": sum(len(s["debats"]) for s in seances),
            "votes": len(scrutins),
            "votes_rattaches_a_un_debat": sum(len(d["votes"]) for s in seances for d in s["debats"]),
            "votes_rattaches_a_la_seance_seulement": sum(len(s["autres_votes"]) for s in seances),
            "votes_sans_seance": votes_sans_seance,
        },
    }
