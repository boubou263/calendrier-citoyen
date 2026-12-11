/*
  Affichage du détail d'un jour : ses séances et, pour chacune,
  les sujets débattus, les résultats des votes et les liens vers le site officiel.
*/

import { creer, dateLongue, heure, lienOfficiel, nomMois, NON_DISPONIBLE } from "./outils.js";
import { blocAutresVotesSeance, blocVotesDebat } from "./votes.js";
import { blocParcours } from "./parcours.js";

/**
 * @param conteneur  élément où afficher le détail
 * @param jour       « 2026-12-10 », ou null si le mois n'a aucune séance
 * @param mois       « 2026-12 »
 * @param seances    séances du mois
 * @param jourActuel date du jour
 */
export function afficherJour(conteneur, { jour, mois, seances, jourActuel }) {
  conteneur.replaceChildren();

  if (!jour) {
    conteneur.append(
      creer("h2", { texte: nomMois(mois) }),
      creer("p", { texte: "Aucune séance publique n'est prévue ou enregistrée ce mois-ci." }),
    );
    return;
  }

  const seancesDuJour = seances.filter((s) => s.date === jour);
  const aVenir = jour >= jourActuel;

  conteneur.append(
    creer("h2", { texte: dateLongue(jour) }),
    creer("span", {
      classe: "etiquette" + (aVenir ? " a-venir" : ""),
      texte: jour === jourActuel ? "Aujourd'hui" : aVenir ? "À venir" : "Passé",
    }),
  );

  const estPasse = jour < jourActuel;
  for (const seance of seancesDuJour) {
    conteneur.append(blocSeance(seance, aVenir, estPasse));
  }
}

function blocSeance(seance, aVenir, estPasse) {
  if (seance.chambre === "conseil") return blocConseil(seance);
  const auSenat = seance.chambre === "senat";
  const titre = auSenat
    ? (seance.etat === "Éventuelle" ? "Séance éventuelle au Sénat" : "Séance au Sénat")
    : seance.rang_dans_la_journee
      ? `${seance.rang_dans_la_journee} séance`
      : "Séance publique";

  let horaires;
  if (seance.debats.some((d) => d.horaire)) {
    // Ordre du jour du Sénat : l'horaire est indiqué pour chaque sujet.
    horaires = null;
  } else if (seance.heure_connue === false) {
    horaires = `Horaire : ${NON_DISPONIBLE}`;
  } else if (seance.fin) {
    horaires = `De ${heure(seance.debut)} à ${heure(seance.fin)}`;
  } else {
    horaires = `À partir de ${heure(seance.debut)} (heure de fin : ${NON_DISPONIBLE})`;
  }

  // Liens officiels de la séance.
  const liens = creer("p", { classe: "liens-seance" });
  if (seance.lien_agenda) {
    liens.append(lienOfficiel(seance.lien_agenda, auSenat
      ? "Voir dans l'ordre du jour du Sénat"
      : "Voir dans l'agenda officiel"));
  }
  // Le compte rendu n'est publié que quelques heures après la séance : on ne
  // montre le lien qu'à partir du lendemain (aVenir est vrai aussi pour aujourd'hui).
  if (seance.lien_compte_rendu && !aVenir) {
    liens.append(lienOfficiel(seance.lien_compte_rendu, "Lire le compte rendu"));
  } else if (!aVenir) {
    liens.append(creer("span", { classe: "non-disponible", texte: `Compte rendu : ${NON_DISPONIBLE}` }));
  }

  const bloc = creer("article", { classe: "seance" + (auSenat ? " seance-senat" : "") }, [
    creer("div", { classe: "entete-seance" }, [
      creer("span", {
        classe: "chambre" + (auSenat ? " chambre-senat" : ""),
        texte: auSenat ? "Sénat" : "Assemblée nationale",
      }),
      creer("h3", { texte: titre }),
    ]),
    horaires ? creer("p", { classe: "horaires", texte: horaires }) : null,
    liens,
  ]);

  if (seance.debats.length === 0) {
    bloc.append(creer("p", { classe: "non-disponible", texte: `Ordre du jour : ${NON_DISPONIBLE}` }));
  } else {
    bloc.append(creer("ul", { classe: "debats" }, seance.debats.map((d) => blocDebat(d, auSenat, estPasse, seance.autres_votes.length > 0))));
  }
  const autresVotes = blocAutresVotesSeance(seance);
  if (autresVotes) bloc.append(autresVotes);
  return bloc;
}

function blocDebat(debat, auSenat, estPasse, seanceAAutresVotes) {
  const element = creer("li", { classe: "debat" });

  // Ordre du jour du Sénat : l'horaire de chaque sujet (« À 14 h 30 et le soir »).
  if (debat.horaire) {
    element.append(creer("div", { classe: "type-debat", texte: debat.horaire }));
  // On n'affiche pas le type quand il répète l'intitulé (ex. « Questions au Gouvernement »).
  } else if (debat.type && debat.type !== debat.intitule) {
    element.append(creer("div", { classe: "type-debat", texte: debat.type }));
  }
  element.append(creer("p", { classe: "intitule", texte: debat.intitule || `Sujet : ${NON_DISPONIBLE}` }));

  if (debat.lien_dossier || debat.lien_senat) {
    element.append(
      creer("div", { classe: "lien-dossier" }, [
        debat.lien_dossier ? lienOfficiel(debat.lien_dossier, "Dossier à l'Assemblée nationale") : null,
        debat.lien_senat ? lienOfficiel(debat.lien_senat, "Dossier au Sénat") : null,
      ]),
    );
  }

  if (auSenat) {
    // Le Sénat : seule la décision est connue (pas le détail des voix).
    // Un texte débattu sur plusieurs jours n'a de décision que le dernier jour.
    if (debat.decision_senat) {
      element.append(creer("p", { classe: "decision-senat" }, [
        "Décision du Sénat : ",
        creer("strong", { texte: debat.decision_senat }),
      ]));
    }
    // Votes publiés par le Sénat (pages de scrutins du site du Sénat).
    if (debat.votes.length > 0) element.append(blocVotesDebat(debat, estPasse, false));
  } else {
    const votes = blocVotesDebat(debat, estPasse, seanceAAutresVotes);
    if (votes) element.append(votes);
  }

  if (debat.parcours) {
    element.append(blocParcours(debat.dossier));
    // Puis la page du texte (sur ce site) : parcours, votes et journées de débat réunis.
    element.append(creer("p", { classe: "lien-page-texte" }, [
      creer("a", { texte: "Page du texte", attributs: { href: `texte.html?id=${encodeURIComponent(debat.dossier)}` } }),
    ]));
  }
  return element;
}

/** Un Conseil des ministres : le sommaire de son compte rendu, rubrique par rubrique. */
function blocConseil(conseil) {
  const bloc = creer("article", { classe: "seance seance-conseil" }, [
    creer("div", { classe: "entete-seance" }, [
      creer("span", { classe: "chambre chambre-conseil", texte: "Présidence de la République" }),
      creer("h3", { texte: "Conseil des ministres" }),
    ]),
    creer("p", { classe: "liens-seance" }, [
      lienOfficiel(conseil.lien_compte_rendu, "Lire le compte rendu sur le site de l'Élysée"),
    ]),
  ]);
  const liste = creer("ul", { classe: "debats" });
  for (const rubrique of conseil.rubriques) {
    const element = creer("li", { classe: "debat" }, [
      creer("div", { classe: "type-debat", texte: rubrique.nom }),
    ]);
    if (rubrique.sujets.length > 0) {
      element.append(creer("ul", { classe: "sujets-conseil" },
        rubrique.sujets.map((sujet) => creer("li", { classe: "intitule", texte: sujet }))));
    }
    liste.append(element);
  }
  bloc.append(liste);
  return bloc;
}
