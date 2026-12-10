/*
  Affichage du détail d'un jour : ses séances et, pour chacune,
  les sujets débattus, les résultats des votes et les liens vers le site officiel.
*/

import { creer, dateLongue, heure, lienOfficiel, nomMois, NON_DISPONIBLE } from "./outils.js";
import { blocAutresVotesSeance, blocVotesDebat } from "./votes.js";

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
  const titre = seance.rang_dans_la_journee
    ? `${seance.rang_dans_la_journee} séance`
    : "Séance publique";

  const horaires = seance.fin
    ? `De ${heure(seance.debut)} à ${heure(seance.fin)}`
    : `À partir de ${heure(seance.debut)} (heure de fin : ${NON_DISPONIBLE})`;

  // Liens officiels de la séance.
  const liens = creer("p", { classe: "liens-seance" }, [
    lienOfficiel(seance.lien_agenda, "Voir dans l'agenda officiel"),
  ]);
  if (seance.lien_compte_rendu) {
    liens.append(lienOfficiel(seance.lien_compte_rendu, "Lire le compte rendu"));
  } else if (!aVenir) {
    liens.append(creer("span", { classe: "non-disponible", texte: `Compte rendu : ${NON_DISPONIBLE}` }));
  }

  const bloc = creer("article", { classe: "seance" }, [
    creer("h3", { texte: titre }),
    creer("p", { classe: "horaires", texte: horaires }),
    liens,
  ]);

  if (seance.debats.length === 0) {
    bloc.append(creer("p", { classe: "non-disponible", texte: `Ordre du jour : ${NON_DISPONIBLE}` }));
  } else {
    bloc.append(creer("ul", { classe: "debats" }, seance.debats.map((d) => blocDebat(d, estPasse, seance.autres_votes.length > 0))));
  }
  const autresVotes = blocAutresVotesSeance(seance);
  if (autresVotes) bloc.append(autresVotes);
  return bloc;
}

function blocDebat(debat, estPasse, seanceAAutresVotes) {
  const element = creer("li", { classe: "debat" });

  // On n'affiche pas le type quand il répète l'intitulé (ex. « Questions au Gouvernement »).
  if (debat.type && debat.type !== debat.intitule) {
    element.append(creer("div", { classe: "type-debat", texte: debat.type }));
  }
  element.append(creer("p", { classe: "intitule", texte: debat.intitule || `Sujet : ${NON_DISPONIBLE}` }));

  if (debat.lien_dossier) {
    element.append(
      creer("div", { classe: "lien-dossier" }, [
        lienOfficiel(debat.lien_dossier, "Tout le parcours de ce texte"),
      ]),
    );
  }
  const votes = blocVotesDebat(debat, estPasse, seanceAAutresVotes);
  if (votes) element.append(votes);
  return element;
}
