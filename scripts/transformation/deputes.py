"""
Transformation des données des députés et de leurs votes (Assemblée nationale).

Entrée : les archives organes.zip (députés, mandats) et scrutins.zip
(vote de chaque député, nom par nom).

Sortie (écrite par transformer_donnees.py) :
- la liste des députés de la législature ;
- pour chaque député, la liste de ses votes, rangés par mois ;
- un catalogue des scrutins par mois (titre, date, résultat), pour que la
  page d'un député puisse afficher le titre des votes sans tout recharger.

Les absents ne figurent pas dans les données : un député absent d'un
scrutin n'a simplement « pas de vote enregistré ».
"""

import os

from transformation.lecture import en_liste, lire_json_dans_zip

LEGISLATURE = "17"

# Positions de vote, en une lettre pour garder des fichiers légers :
# p = pour, c = contre, a = abstention, n = non-votant.
POSITIONS = {
    "pours": "p",
    "contres": "c",
    "abstentions": "a",
    "nonVotants": "n",
    "nonVotantsVolontaires": "n",
}


def lien_depute(uid):
    """Fiche officielle du député sur le site de l'Assemblée nationale."""
    return f"https://www.assemblee-nationale.fr/dyn/deputes/{uid}"


# ---------------------------------------------------------------------------
# Les députés
# ---------------------------------------------------------------------------

def lire_deputes(chemin_organes_zip):
    """
    Renvoie les députés qui ont siégé pendant la législature :
        { identifiant : {civilite, prenom, nom, nom_tri, departement,
                         num_departement, circonscription, groupe,
                         en_fonction, mandats: [{debut, fin, cause_fin}], lien} }
    """
    deputes = {}
    for contenu in lire_json_dans_zip(chemin_organes_zip, dossier="/acteur/"):
        acteur = contenu["acteur"]
        mandats = en_liste((acteur.get("mandats") or {}).get("mandat"))
        mandats_depute = sorted(
            (m for m in mandats if m.get("typeOrgane") == "ASSEMBLEE" and m.get("legislature") == LEGISLATURE),
            key=lambda m: m.get("dateDebut") or "",
        )
        if not mandats_depute:
            continue

        identite = (acteur.get("etatCivil") or {}).get("ident") or {}
        dernier = mandats_depute[-1]
        lieu = ((dernier.get("election") or {}).get("lieu")) or {}
        uid = acteur["uid"]
        if isinstance(uid, dict):  # parfois écrit {"#text": "PA…"} (format XML converti)
            uid = uid.get("#text")
        deputes[uid] = {
            "id": uid,
            "civilite": identite.get("civ"),
            "prenom": identite.get("prenom"),
            "nom": identite.get("nom"),
            # « alpha » : le nom tel que l'Assemblée le trie (sans particule).
            "nom_tri": identite.get("alpha") or identite.get("nom"),
            "departement": lieu.get("departement"),
            "num_departement": lieu.get("numDepartement"),
            "circonscription": lieu.get("numCirco"),
            "groupe": _groupe_actuel(mandats),
            "en_fonction": any(m.get("dateFin") is None for m in mandats_depute),
            "mandats": [
                {
                    "debut": m.get("dateDebut"),
                    "fin": m.get("dateFin"),
                    "cause_fin": (m.get("mandature") or {}).get("causeFin"),
                }
                for m in mandats_depute
            ],
            "lien": lien_depute(uid),
        }
    return deputes


def _groupe_actuel(mandats):
    """
    Groupe politique du député : le groupe en cours, ou à défaut le dernier
    groupe de la législature (pour un ancien député). None si inconnu.
    """
    groupes = sorted(
        (m for m in mandats if m.get("typeOrgane") == "GP" and m.get("legislature") == LEGISLATURE),
        key=lambda m: m.get("dateDebut") or "",
    )
    if not groupes:
        return None
    en_cours = [m for m in groupes if m.get("dateFin") is None]
    choisi = (en_cours or groupes)[-1]
    return ((choisi.get("organes") or {}).get("organeRef"))


# ---------------------------------------------------------------------------
# Les votes de chaque député
# ---------------------------------------------------------------------------

def lire_votes_nominatifs(chemin_scrutins_zip):
    """
    Parcourt tous les scrutins et renvoie :
    - votes : { député : { "AAAA-MM" : [[numéro, position, par_délégation (0 ou 1), mise_au_point], …] } }
      (mise_au_point, seulement s'il y en a une : la position que le député
      dit avoir voulu prendre) ;
    - catalogue : { "AAAA-MM" : { numéro : {date, titre, resultat, principal, dossier, lien} } } ;
    - details : { numéro : vote de chaque député, groupe par groupe } (page d'un vote) ;
    - ecarts : numéros des scrutins où la liste nominative ne correspond pas
      au décompte des voix (pour contrôle).
    """
    votes, catalogue, details, ecarts = {}, {}, {}, []
    for contenu in lire_json_dans_zip(chemin_scrutins_zip):
        scrutin = contenu["scrutin"]
        numero = int(scrutin["numero"])
        date = scrutin.get("dateScrutin")
        mois = (date or "")[:7]
        if not mois:
            continue

        titre = scrutin.get("titre")
        type_vote = (scrutin.get("typeVote") or {}).get("libelleTypeVote")
        dossier = ((scrutin.get("objet") or {}).get("dossierLegislatif") or {}).get("dossierRef")
        catalogue.setdefault(mois, {})[numero] = {
            "date": date,
            "titre": titre,
            "resultat": (scrutin.get("sort") or {}).get("code"),
            # Vote sur le texte entier, ou motion de censure.
            "principal": _porte_sur_l_ensemble(titre) or type_vote == "motion de censure",
            "dossier": dossier,
            "lien": f"https://www.assemblee-nationale.fr/dyn/{scrutin.get('legislature', LEGISLATURE)}/scrutins/{numero}",
        }

        synthese = scrutin.get("syntheseVote") or {}
        decompte = synthese.get("decompte") or {}
        detail = {
            "numero": numero,
            **catalogue[mois][numero],
            "type": type_vote,
            "pour": _nombre(decompte.get("pour")),
            "contre": _nombre(decompte.get("contre")),
            "abstentions": _nombre(decompte.get("abstentions")),
            "voix_necessaires": _nombre(synthese.get("nbrSuffragesRequis")),
            # Un élément par groupe : [code du groupe, nombre de membres,
            #   {"p": [députés pour], "c": [contre], "a": [abstention], "n": [non-votants]}]
            # Chaque député est noté par le nombre de son identifiant (PA796118 → 796118),
            # pour garder des fichiers légers.
            "groupes": [],
            "par_delegation": [],
            "mises_au_point": {},
        }
        details[numero] = detail

        mises_au_point = _mises_au_point(scrutin)
        compte = {"p": 0, "c": 0, "a": 0}
        attendu = {"p": 0, "c": 0, "a": 0}
        organe = (scrutin.get("ventilationVotes") or {}).get("organe") or {}
        for groupe in en_liste((organe.get("groupes") or {}).get("groupe")):
            vote = groupe.get("vote") or {}
            voix = vote.get("decompteVoix") or {}
            for cle, nom in (("pour", "p"), ("contre", "c"), ("abstentions", "a")):
                attendu[nom] += int(voix.get(cle) or 0)
            nominatif = vote.get("decompteNominatif") or {}
            noms_du_groupe = {"p": [], "c": [], "a": [], "n": []}
            detail["groupes"].append([groupe.get("organeRef"), _nombre(groupe.get("nombreMembresGroupe")), noms_du_groupe])
            for cle in ("pours", "contres", "abstentions", "nonVotants"):
                for votant in en_liste((nominatif.get(cle) or {}).get("votant")):
                    depute = votant.get("acteurRef")
                    if not depute:
                        continue
                    position = POSITIONS[cle]
                    if position in compte:
                        compte[position] += 1
                    ligne = [numero, position, 1 if votant.get("parDelegation") == "true" else 0]
                    if depute in mises_au_point:
                        ligne.append(mises_au_point[depute])
                    numero_depute = _numero_depute(depute)
                    noms_du_groupe[position].append(numero_depute)
                    if ligne[2]:
                        detail["par_delegation"].append(numero_depute)
                    if depute in mises_au_point:
                        detail["mises_au_point"][numero_depute] = mises_au_point[depute]
                    votes.setdefault(depute, {}).setdefault(mois, []).append(ligne)
        if compte != attendu:
            ecarts.append(numero)

    # Du plus récent au plus ancien dans chaque mois.
    for mois_par_depute in votes.values():
        for liste in mois_par_depute.values():
            liste.sort(key=lambda ligne: ligne[0], reverse=True)
    return votes, catalogue, details, ecarts


def _numero_depute(identifiant):
    """« PA796118 » → 796118 (le site remet « PA » devant)."""
    return int(identifiant[2:]) if identifiant.startswith("PA") and identifiant[2:].isdigit() else identifiant


def _nombre(valeur):
    """Convertit un nombre écrit en texte (« 76 ») ; None s'il manque."""
    try:
        return int(valeur)
    except (TypeError, ValueError):
        return None


def _mises_au_point(scrutin):
    """
    Après un vote, un député peut faire savoir qu'il voulait voter autrement.
    Renvoie { député : position souhaitée }. Le résultat du vote ne change pas.
    """
    resultat = {}
    mise_au_point = scrutin.get("miseAuPoint") or {}
    for cle, position in POSITIONS.items():
        for bloc in en_liste(mise_au_point.get(cle)):
            if not isinstance(bloc, dict):
                continue
            for votant in en_liste(bloc.get("votant")):
                if votant.get("acteurRef"):
                    resultat[votant["acteurRef"]] = position
    return resultat


def _porte_sur_l_ensemble(titre):
    if not titre:
        return False
    return titre.lower().replace("’", "'").startswith("l'ensemble")


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------

def transformer(dossier_donnees_brutes, textes_avec_page):
    """
    Renvoie un dictionnaire avec :
    - "liste" : la liste des députés (page « Députés ») ;
    - "votes" : les votes de chaque député, par mois ;
    - "catalogue" : les scrutins par mois ;
    - "principaux" : les votes sur un texte entier et les motions de censure ;
    - "details" : pour chaque vote, le vote de chaque député, groupe par groupe ;
    - "controle" : quelques chiffres pour vérifier que tout s'est bien passé.

    `textes_avec_page` : identifiants des textes qui ont une page sur le site,
    pour ne mettre le lien « Page du texte » que s'il mène quelque part.
    """
    dossier = os.path.join(dossier_donnees_brutes, "assemblee")
    deputes = lire_deputes(os.path.join(dossier, "organes.zip"))
    votes, catalogue, details, ecarts = lire_votes_nominatifs(os.path.join(dossier, "scrutins.zip"))

    for scrutins_du_mois in catalogue.values():
        for scrutin in scrutins_du_mois.values():
            dossier_du_texte = scrutin.pop("dossier")
            scrutin["page_texte"] = dossier_du_texte if dossier_du_texte in textes_avec_page else None

    for detail in details.values():
        dossier_du_texte = detail.pop("dossier")
        detail["page_texte"] = dossier_du_texte if dossier_du_texte in textes_avec_page else None
        detail.pop("principal")

    principaux = {
        numero: scrutin
        for scrutins_du_mois in catalogue.values()
        for numero, scrutin in scrutins_du_mois.items()
        if scrutin["principal"]
    }

    liste = sorted(deputes.values(), key=lambda d: ((d["nom_tri"] or "").lower(), d["prenom"] or ""))
    for depute in liste:
        depute["nombre_votes"] = sum(len(v) for v in votes.get(depute["id"], {}).values())

    return {
        "liste": liste,
        "votes": votes,
        "catalogue": catalogue,
        "principaux": principaux,
        "details": details,
        "controle": {
            "deputes": len(liste),
            "deputes_en_fonction": sum(1 for d in liste if d["en_fonction"]),
            "deputes_sans_groupe": sum(1 for d in liste if not d["groupe"]),
            "deputes_sans_vote": sum(1 for d in liste if d["nombre_votes"] == 0),
            "votants_inconnus": len(set(votes) - set(deputes)),
            "scrutins_ecart_nominatif": len(ecarts),
            "scrutins_principaux": len(principaux),
        },
    }
