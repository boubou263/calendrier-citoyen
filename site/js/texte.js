/*
  Page d'un texte de loi : texte.html?id=<identifiant du dossier à l'Assemblée>
  (ex. texte.html?id=DLR5L17N55223).

  Elle rassemble ce que le site sait du texte :
  - son titre et les liens vers ses dossiers officiels ;
  - son parcours (lectures, commission mixte paritaire, promulgation…) ;
  - les votes sur le texte entier, avec le vote de chaque groupe ;
  - les journées où il a été débattu, avec un lien vers le calendrier.
*/

import { chargerGroupes, chargerMeta, chargerParcours } from "./donnees.js";
import { definirGroupes } from "./groupes.js";
import { listeEtapes } from "./parcours.js";
import { afficherPiedDePage } from "./pied-de-page.js";
import { creer, dateLongue, lienOfficiel, NON_DISPONIBLE } from "./outils.js";
import { carteVote } from "./votes.js";

const fiche = document.getElementById("fiche-texte");

const NOMS_CHAMBRES = { assemblee: "Assemblée nationale", senat: "Sénat" };

async function demarrer() {
  // L'identifiant ne doit contenir que des lettres et des chiffres (ex. DLR5L17N55223).
  const identifiant = new URLSearchParams(location.search).get("id") || "";
  try {
    const [meta, groupes] = await Promise.all([chargerMeta(), chargerGroupes()]);
    definirGroupes(groupes);
    afficherPiedDePage(document.getElementById("pied-de-page"), meta);
  } catch (erreur) {
    console.error(erreur);
  }

  if (!/^[A-Z0-9]+$/.test(identifiant)) {
    afficherIntrouvable();
    return;
  }
  try {
    afficherTexte(await chargerParcours(identifiant));
  } catch (erreur) {
    console.error(erreur);
    afficherIntrouvable();
  }
}

function afficherIntrouvable() {
  fiche.replaceChildren(
    creer("h2", { texte: `Texte : ${NON_DISPONIBLE}` }),
    creer("p", {}, [creer("a", { texte: "Retour au calendrier", attributs: { href: "index.html" } })]),
  );
}

function afficherTexte(texte) {
  document.title = `${texte.titre} | Calendrier citoyen des débats`;

  fiche.replaceChildren(
    creer("p", {}, [creer("a", { classe: "retour", texte: "‹ Retour à tous les textes", attributs: { href: "textes.html" } })]),
    creer("h2", { classe: "titre-texte", texte: texte.titre || `Titre : ${NON_DISPONIBLE}` }),
    creer("p", { classe: "lien-dossier" }, [
      texte.lien_assemblee ? lienOfficiel(texte.lien_assemblee, "Dossier à l'Assemblée nationale") : null,
      texte.lien_senat ? lienOfficiel(texte.lien_senat, "Dossier au Sénat") : null,
    ]),

    creer("section", { classe: "partie-texte" }, [
      creer("h3", { texte: "Parcours" }),
      texte.etapes.length > 0
        ? listeEtapes(texte.etapes)
        : creer("p", { classe: "non-disponible", texte: `Parcours : ${NON_DISPONIBLE}` }),
    ]),

    creer("section", { classe: "partie-texte" }, [
      creer("h3", { texte: "Votes sur le texte entier" }),
      texte.votes.length > 0
        ? creer("div", { classe: "votes-texte" }, texte.votes.map(voteDuTexte))
        : creer("p", { classe: "non-disponible", texte: `Vote par scrutin public : ${NON_DISPONIBLE}` }),
    ]),

    creer("section", { classe: "partie-texte" }, [
      creer("h3", { texte: "Journées de débat" }),
      texte.debats.length > 0
        ? creer("ul", { classe: "journees-debat" }, texte.debats.map(journeeDeDebat))
        : creer("p", { classe: "non-disponible", texte: `Débats : ${NON_DISPONIBLE}` }),
    ]),
  );
}

/** Un vote, précédé de sa date et de l'assemblée qui a voté. */
function voteDuTexte(vote) {
  return creer("div", { classe: "vote-texte" }, [
    creer("p", { classe: "quand-vote" }, [
      creer("span", {
        classe: "chambre" + (vote.chambre === "senat" ? " chambre-senat" : ""),
        texte: NOMS_CHAMBRES[vote.chambre] || NOMS_CHAMBRES.assemblee,
      }),
      ` ${dateLongue(vote.date)}`,
    ]),
    carteVote(vote),
  ]);
}

/** Une journée de débat : lien vers ce jour dans le calendrier. */
function journeeDeDebat(debat) {
  const ou = NOMS_CHAMBRES[debat.chambre] || NOMS_CHAMBRES.assemblee;
  const seance = debat.seance ? ` · ${debat.seance} séance` : "";
  return creer("li", { classe: debat.chambre === "senat" ? "journee-senat" : "" }, [
    creer("a", { texte: dateLongue(debat.date), attributs: { href: `index.html#${debat.date}` } }),
    ` · ${ou}${seance}`,
  ]);
}

demarrer();
