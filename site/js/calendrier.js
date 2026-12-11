/*
  Affichage de la grille du calendrier d'un mois.
  Les jours qui ont au moins une séance sont des boutons cliquables.
*/

import { creer, dateLongue, joursDuMois, positionDansLaSemaine } from "./outils.js";

const JOURS_SEMAINE = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."];

/**
 * @param conteneur     élément où dessiner la grille
 * @param mois          « 2026-12 »
 * @param seances       séances du mois
 * @param jourChoisi    jour actuellement sélectionné (« 2026-12-10 ») ou null
 * @param jourActuel    date du jour (pour le repère « aujourd'hui »)
 * @param quandOnChoisit fonction appelée avec le jour cliqué
 * @param focusSurJourChoisi vrai pour replacer le curseur clavier sur le jour choisi
 *                       (sinon, en redessinant la grille, il serait perdu)
 */
export function afficherCalendrier(conteneur, {
  mois, seances, jourChoisi, jourActuel, quandOnChoisit, focusSurJourChoisi = false,
}) {
  // Nombre de séances du Parlement par jour, jours avec une séance au Sénat,
  // et jours de Conseil des ministres.
  const nombreParJour = new Map();
  const joursAuSenat = new Set();
  const joursDeConseil = new Set();
  for (const seance of seances) {
    if (seance.chambre === "conseil") {
      joursDeConseil.add(seance.date);
      continue;
    }
    nombreParJour.set(seance.date, (nombreParJour.get(seance.date) || 0) + 1);
    if (seance.chambre === "senat") joursAuSenat.add(seance.date);
  }

  conteneur.replaceChildren();

  for (const nom of JOURS_SEMAINE) {
    conteneur.append(creer("div", { classe: "jour-semaine", texte: nom, attributs: { "aria-hidden": "true" } }));
  }

  const jours = joursDuMois(mois);

  // Cases vides avant le 1er du mois, pour commencer le bon jour de la semaine.
  for (let i = 0; i < positionDansLaSemaine(jours[0]); i++) {
    conteneur.append(creer("div", { classe: "case case-vide", attributs: { "aria-hidden": "true" } }));
  }

  for (const jour of jours) {
    const numero = String(Number(jour.slice(8)));
    const nombre = nombreParJour.get(jour) || 0;
    const conseil = joursDeConseil.has(jour);
    const estAujourdhui = jour === jourActuel;

    if (nombre === 0 && !conseil) {
      // Jour sans séance : simple repère visuel, ignoré par les lecteurs d'écran
      // (ils n'annoncent ainsi que les jours où il se passe quelque chose).
      conteneur.append(creer("div", {
        classe: "case" + (estAujourdhui ? " case-aujourdhui" : ""),
        texte: numero,
        attributs: { "aria-hidden": "true" },
      }));
      continue;
    }

    const texteSeances = nombre === 0 ? "Conseil des ministres"
      : nombre === 1 ? "1 séance" : `${nombre} séances`;
    const auSenat = joursAuSenat.has(jour);
    const bouton = creer("button", {
      classe: "case case-seance"
        + (jour >= jourActuel ? " a-venir" : "")
        + (estAujourdhui ? " case-aujourdhui" : ""),
      attributs: {
        type: "button",
        "aria-pressed": String(jour === jourChoisi),
        "aria-label": `${dateLongue(jour)} : ${texteSeances}`
          + (auSenat ? ", dont Sénat" : "")
          + (conseil && nombre > 0 ? ", et Conseil des ministres" : "")
          + (estAujourdhui ? " (aujourd'hui)" : jour > jourActuel ? " (à venir)" : ""),
      },
    }, [
      creer("span", { texte: numero }),
      creer("span", {
        classe: "nombre-seances",
        texte: nombre === 0 ? "Conseil" : texteSeances,
        attributs: { "aria-hidden": "true" },
      }),
      auSenat ? creer("span", { classe: "marque-senat", attributs: { "aria-hidden": "true" } }) : null,
      conseil ? creer("span", { classe: "marque-conseil", attributs: { "aria-hidden": "true" } }) : null,
    ]);
    bouton.addEventListener("click", () => quandOnChoisit(jour));
    conteneur.append(bouton);
    if (focusSurJourChoisi && jour === jourChoisi) bouton.focus();
  }
}
