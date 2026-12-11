/*
  Pied de page : source des données et date de mise à jour,
  comme le demande le cahier des charges (CLAUDE.md).
*/

import { creer, dateHeureParis, lienOfficiel } from "./outils.js";

export function afficherPiedDePage(conteneur, meta) {
  conteneur.replaceChildren();

  for (const source of Object.values(meta.sources)) {
    conteneur.append(
      creer("p", {}, [
        "Source : ",
        lienOfficiel(source.site, `${source.nom} (${source.type || "données ouvertes"})`),
        `. Données récupérées le ${dateHeureParis(source.date_recuperation)}.`,
      ]),
    );
  }
  conteneur.append(
    creer("p", {
      texte: "Ce site n'est pas un site officiel : il présente simplement les informations publiques "
        + "de l'Assemblée nationale, du Sénat et de la Présidence de la République. Pour toute vérification, suivez les liens vers les sites officiels.",
    }),
  );
}
