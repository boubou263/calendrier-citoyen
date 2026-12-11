"""
Transformation des données de l'Assemblée nationale.

Entrée : les archives agenda.zip, scrutins.zip, organes.zip et dossiers.zip
de donnees_brutes/assemblee/
Sortie : une liste de séances simplifiées, chacune avec ses débats et ses votes,
et le parcours des textes débattus.

Règles importantes (voir docs/exploration-donnees.md et docs/exploration-phase-a.md) :
- on garde les séances publiques de l'Assemblée (organe PO838901) et celles
  du Sénat que l'Assemblée publie (organe PO78718 : seulement les séances
  passées, sur des textes que l'Assemblée examine aussi) ;
- on écarte les séances et les points de l'ordre du jour « Supprimé » ;
- on n'invente rien : une information absente reste vide (None),
  et c'est le site qui affichera « information non disponible ».
"""

import os

from transformation import dossiers as module_dossiers
from transformation.lecture import en_liste, en_nombre, lire_json_dans_zip

# Identifiants des assemblées dans les données, et nom court utilisé par le site.
CHAMBRE_PAR_ORGANE = {
    "PO838901": "assemblee",  # séance publique de l'Assemblée nationale
    "PO78718": "senat",       # Sénat
}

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
        and reunion.get("organeReuniRef") in CHAMBRE_PAR_ORGANE
    )


def _simplifier_seance(reunion):
    uid = reunion["uid"]
    debut = reunion["timeStampDebut"]
    date = debut[:10]  # « 2026-12-10T09:00:00.000+01:00 » → « 2026-12-10 »
    identifiants = reunion.get("identifiants") or {}
    reference_cr = reunion.get("compteRenduRef")

    chambre = CHAMBRE_PAR_ORGANE[reunion["organeReuniRef"]]

    points = []
    for point in en_liste((reunion["ODJ"].get("pointsODJ") or {}).get("pointODJ")):
        if point["cycleDeVie"]["etat"] != ETAT_SUPPRIME:
            points.append(_simplifier_point(point))

    if chambre == "senat":
        # Pour le Sénat, l'Assemblée indique une seule entrée par jour, toujours
        # à « 9 h 00 » : ce n'est pas l'horaire réel, on ne l'affiche donc pas.
        # Le compte rendu de la journée est sur le site du Sénat.
        heure_connue = False
        lien_ag = None
        lien_cr = module_dossiers.lien_compte_rendu_senat(date)
    else:
        heure_connue = True
        lien_ag = lien_agenda(date, uid)
        lien_cr = lien_compte_rendu(reference_cr) if reference_cr else None

    return {
        "id": uid,
        "chambre": chambre,
        "date": date,
        "debut": debut,
        "heure_connue": heure_connue,
        "fin": reunion.get("timeStampFin"),  # souvent absent
        "etat": reunion["cycleDeVie"]["etat"],
        "rang_dans_la_journee": identifiants.get("quantieme") if chambre == "assemblee" else None,
        "lien_agenda": lien_ag,
        "lien_compte_rendu": lien_cr,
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
        "groupes": _voix_par_groupe(scrutin),
    }


# Code laissé par l'Assemblée quand le groupe d'une ligne de vote n'est pas renseigné.
GROUPE_INCONNU = "PO0"


def _voix_par_groupe(scrutin):
    """
    Voix de chaque groupe politique, sous forme compacte (pour garder des
    fichiers légers) : une liste de lignes
        [code du groupe, pour, contre, abstentions, nombre de membres]
    Renvoie None si la répartition est absente ou si un groupe n'est pas
    identifié dans les données : on n'essaie pas de deviner.
    """
    organe = (scrutin.get("ventilationVotes") or {}).get("organe") or {}
    groupes = en_liste((organe.get("groupes") or {}).get("groupe"))
    if not groupes:
        return None

    lignes = []
    for groupe in groupes:
        code = groupe.get("organeRef")
        if not code or code == GROUPE_INCONNU:
            return None
        voix = (groupe.get("vote") or {}).get("decompteVoix") or {}
        lignes.append([
            code,
            en_nombre(voix.get("pour")),
            en_nombre(voix.get("contre")),
            en_nombre(voix.get("abstentions")),
            en_nombre(groupe.get("nombreMembresGroupe")),
        ])
    return lignes


def _porte_sur_l_ensemble(titre):
    if not titre:
        return False
    return titre.lower().replace("’", "'").startswith("l'ensemble")


# ---------------------------------------------------------------------------
# Groupes politiques
# ---------------------------------------------------------------------------

def lire_groupes(chemin_organes_zip, codes_utilises):
    """
    Renvoie les groupes politiques utilisés dans les votes :
        { code : {"sigle", "nom", "couleur", "debut", "fin"} }
    Le fichier contient tous les organes (commissions, groupes d'amitié…) :
    on ne lit que les groupes politiques (codeType « GP ») utiles.
    """
    groupes = {}
    for contenu in lire_json_dans_zip(chemin_organes_zip, dossier="/organe/"):
        organe = contenu["organe"]
        if organe.get("codeType") != "GP" or organe["uid"] not in codes_utilises:
            continue
        periode = organe.get("viMoDe") or {}
        groupes[organe["uid"]] = {
            "sigle": organe.get("libelleAbrev"),
            "nom": organe.get("libelle"),
            "couleur": organe.get("couleurAssociee"),
            "debut": periode.get("dateDebut"),
            "fin": periode.get("dateFin"),
        }
    return groupes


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

        # Une fois le vote rangé, ces informations sont connues par son
        # emplacement (sa séance, son débat) : on les retire pour alléger les fichiers.
        for cle in ("seance", "dossier", "date"):
            del vote[cle]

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
# Parcours des textes (dossiers législatifs)
# ---------------------------------------------------------------------------

def rattacher_dossiers(seances, dossiers):
    """
    Complète chaque débat avec les informations de son dossier législatif :
    - lien vers le dossier sur le site du Sénat ;
    - indication qu'un parcours est disponible (le site le charge à la demande) ;
    - pour les séances du Sénat : le titre du texte (l'agenda dit seulement
      « Discussion ») et la décision prise par le Sénat ce jour-là.

    Renvoie les parcours des dossiers utilisés : { identifiant : parcours }.
    """
    parcours = {}
    for seance in seances:
        for debat in seance["debats"]:
            dossier = dossiers.get(debat["dossier"])
            if dossier is None:
                if seance["chambre"] == "senat":
                    # Sans dossier, l'agenda dit seulement « Discussion » :
                    # le texte débattu n'est pas connu.
                    debat["intitule"] = None
                continue
            debat["lien_senat"] = dossier["lien_senat"]
            debat["parcours"] = bool(dossier["etapes"])
            if dossier["etapes"]:
                parcours[debat["dossier"]] = {
                    "titre": dossier["titre"],
                    "lien_assemblee": dossier["lien_assemblee"],
                    "lien_senat": dossier["lien_senat"],
                    "etapes": dossier["etapes"],
                }
            if seance["chambre"] == "senat":
                debat["intitule"] = dossier["titre"]
                debat["decision_senat"] = dossier["decisions_senat"].get(seance["id"])
    return parcours


# ---------------------------------------------------------------------------
# Point d'entrée de ce module
# ---------------------------------------------------------------------------

def transformer(dossier_donnees_brutes):
    """
    Lit les archives de l'Assemblée et renvoie un dictionnaire :
    - "seances" : la liste des séances avec leurs débats et votes ;
    - "groupes" : les groupes politiques (nom, sigle, couleur) ;
    - "controle" : quelques chiffres pour vérifier que tout s'est bien passé.
    """
    dossier = os.path.join(dossier_donnees_brutes, "assemblee")
    seances, remplacements = lire_seances(os.path.join(dossier, "agenda.zip"))
    scrutins = lire_scrutins(os.path.join(dossier, "scrutins.zip"))
    votes_sans_seance = rattacher_votes(seances, scrutins, remplacements)

    codes_utilises = {ligne[0] for vote in scrutins for ligne in (vote["groupes"] or [])}
    groupes = lire_groupes(os.path.join(dossier, "organes.zip"), codes_utilises)

    dossiers = module_dossiers.lire_dossiers(os.path.join(dossier, "dossiers.zip"))
    parcours = rattacher_dossiers(seances, dossiers)
    debats_senat = [d for s in seances if s["chambre"] == "senat" for d in s["debats"]]

    # Dossiers connus de l'Assemblée, rangés par leur adresse au Sénat :
    # ils servent à relier les données du Sénat aux mêmes textes.
    dossiers_par_cle_senat = {}
    for uid, dossier in dossiers.items():
        cle = module_dossiers.cle_dossier_senat(dossier["lien_senat"])
        if cle:
            dossiers_par_cle_senat[cle] = {"uid": uid, **dossier}

    return {
        "seances": seances,
        "groupes": groupes,
        "parcours": parcours,
        "dossiers_par_cle_senat": dossiers_par_cle_senat,
        "controle": {
            "seances_senat": sum(1 for s in seances if s["chambre"] == "senat"),
            "debats_senat_sans_titre": sum(1 for d in debats_senat if not d["intitule"]),
            "debats_senat_sans_decision": sum(1 for d in debats_senat if not d.get("decision_senat")),
            "parcours_ecrits": len(parcours),
            "debats_avec_dossier_inconnu": sum(
                1 for s in seances for d in s["debats"] if d["dossier"] and d["dossier"] not in dossiers
            ),
            "groupes": len(groupes),
            "groupes_sans_nom": sorted(codes_utilises - set(groupes)),
            "votes_sans_repartition_par_groupe": sum(1 for v in scrutins if v["groupes"] is None),
            "seances": len(seances),
            "seances_recreees": len(remplacements),
            "debats": sum(len(s["debats"]) for s in seances),
            "votes": len(scrutins),
            "votes_rattaches_a_un_debat": sum(len(d["votes"]) for s in seances for d in s["debats"]),
            "votes_rattaches_a_la_seance_seulement": sum(len(s["autres_votes"]) for s in seances),
            "votes_sans_seance": votes_sans_seance,
        },
    }
