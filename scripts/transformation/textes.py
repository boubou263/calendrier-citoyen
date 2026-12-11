"""
Données de la page « texte » : pour chaque texte suivi (un dossier législatif
de l'Assemblée), on ajoute à son fichier de parcours :
- les journées où il a été débattu, à l'Assemblée et au Sénat ;
- les votes sur le texte entier (« sur l'ensemble »), avec le vote des groupes.

Tout vient des séances déjà construites pour le calendrier : un débat n'est
rattaché à un texte que si les données officielles donnent son dossier.
Les votes sur les articles et les amendements restent dans le calendrier.
"""


def enrichir_parcours(seances, parcours):
    """Complète `parcours` (identifiant → contenu) à partir des séances. Renvoie des chiffres de contrôle."""
    debats_par_texte = {uid: {} for uid in parcours}
    votes_par_texte = {uid: {} for uid in parcours}

    for seance in seances:
        if seance.get("chambre") == "conseil":
            continue
        chambre = seance.get("chambre") or "assemblee"
        for debat in seance.get("debats", []):
            uid = debat.get("dossier")
            if uid not in parcours:
                continue
            # Une entrée par séance (un texte peut être débattu dans plusieurs séances le même jour).
            debats_par_texte[uid].setdefault(seance["id"], {
                "date": seance["date"],
                "chambre": chambre,
                "seance": seance.get("rang_dans_la_journee"),
                "intitule": debat.get("intitule"),
            })
            for vote in debat.get("votes", []):
                if vote.get("sur_l_ensemble"):
                    votes_par_texte[uid].setdefault(vote["lien"], {
                        **vote, "chambre": vote.get("chambre", chambre), "date": seance["date"],
                    })

    textes_avec_debats = textes_avec_votes = 0
    for uid, contenu in parcours.items():
        contenu["debats"] = sorted(debats_par_texte[uid].values(), key=lambda d: (d["date"], d["chambre"]))
        contenu["votes"] = sorted(votes_par_texte[uid].values(), key=lambda v: (v["date"], v["chambre"]))
        textes_avec_debats += bool(contenu["debats"])
        textes_avec_votes += bool(contenu["votes"])

    return {
        "textes": len(parcours),
        "textes_avec_debats": textes_avec_debats,
        "textes_avec_vote_sur_l_ensemble": textes_avec_votes,
    }


def index_des_textes(parcours):
    """
    Liste courte de tous les textes, pour la page « Tous les textes » :
    identifiant, titre, dernière étape connue, date de promulgation éventuelle.
    Triée du texte le plus récemment actif au plus ancien.
    """
    index = []
    for uid, contenu in parcours.items():
        etapes = contenu.get("etapes", [])
        # Dernière étape qui porte une date (décision, ou à défaut dépôt).
        datees = [e for e in etapes if e.get("date") or e.get("depot")]
        derniere = datees[-1] if datees else None
        promulgation = next((e for e in etapes if e.get("etape") == "Promulgation" and e.get("date")), None)

        dates_activite = [e.get("date") or e.get("depot") for e in datees]
        dates_activite += [d["date"] for d in contenu.get("debats", [])]
        index.append({
            "id": uid,
            "titre": contenu.get("titre"),
            "derniere_activite": max(dates_activite) if dates_activite else None,
            "derniere_etape": {
                "date": derniere.get("date") or derniere.get("depot"),
                "depot_seulement": not derniere.get("date"),
                "chambre": derniere.get("chambre"),
                "etape": derniere.get("etape"),
                "resultat": derniere.get("resultat"),
            } if derniere else None,
            "promulgation": promulgation["date"] if promulgation else None,
            # Dernière journée de débat (elle peut être à venir : ordre du jour).
            "dernier_debat": max(
                ({"date": d["date"], "chambre": d["chambre"]} for d in contenu.get("debats", [])),
                key=lambda d: d["date"], default=None,
            ),
        })
    index.sort(key=lambda t: (t["derniere_activite"] or "", t["id"]), reverse=True)
    return index
