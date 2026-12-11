/*
  Parcours d'un texte de loi : ses grandes étapes (lectures à l'Assemblée et
  au Sénat, commission mixte paritaire, Conseil constitutionnel, promulgation).

  Le parcours est replié par défaut : il n'est téléchargé que lorsqu'on
  l'ouvre, pour garder la page légère.
*/

import { chargerParcours } from "./donnees.js";
import { creer, dateCourte, lienOfficiel, NON_DISPONIBLE } from "./outils.js";

/** Bloc repliable « Parcours du texte » pour un dossier législatif. */
export function blocParcours(identifiantDossier) {
  const contenu = creer("div", { classe: "contenu-parcours" }, [
    creer("p", { texte: "Chargement…" }),
  ]);
  const bloc = creer("details", { classe: "parcours" }, [
    creer("summary", { texte: "Parcours du texte" }),
    contenu,
  ]);

  let dejaCharge = false;
  bloc.addEventListener("toggle", async () => {
    if (!bloc.open || dejaCharge) return;
    dejaCharge = true;
    try {
      const parcours = await chargerParcours(identifiantDossier);
      contenu.replaceChildren(listeEtapes(parcours.etapes));
    } catch (erreur) {
      console.error(erreur);
      dejaCharge = false; // on pourra réessayer en rouvrant le bloc
      contenu.replaceChildren(creer("p", { classe: "non-disponible", texte: `Parcours : ${NON_DISPONIBLE}` }));
    }
  });
  return bloc;
}

export function listeEtapes(etapes) {
  return creer("ol", { classe: "etapes" }, etapes.map(ligneEtape));
}

/**
 * Une étape, par exemple :
 *   21 juil. 2026 · Assemblée nationale · 1re lecture : adopté ↗
 *   Sénat · 1re lecture : déposé le 22 juil. 2026
 */
function ligneEtape(etape) {
  const ligne = creer("li", { classe: "etape" + (etape.chambre === "Sénat" ? " etape-senat" : "") });

  if (etape.date) {
    ligne.append(creer("span", { classe: "date-etape", texte: dateCourte(etape.date) }));
  }

  const nom = [etape.chambre, etape.etape].filter(Boolean).join(" · ");
  ligne.append(creer("span", { classe: "nom-etape", texte: nom }));

  let resultat;
  if (etape.resultat) {
    resultat = etape.resultat;
  } else if (etape.depot) {
    resultat = `saisi le ${dateCourte(etape.depot)}`;
  } else {
    resultat = `résultat : ${NON_DISPONIBLE}`;
  }
  ligne.append(creer("span", { classe: "resultat-etape", texte: resultat }));

  if (etape.lien) {
    ligne.append(" ", lienOfficiel(etape.lien, "voir"));
  }
  return ligne;
}
