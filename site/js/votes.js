/*
  Affichage des votes (scrutins publics).

  Pour rester lisible, on distingue :
  - les votes « principaux » : vote sur le texte entier, ou motion de censure.
    Ils disent si le texte est adopté ou si le Gouvernement est renversé :
    on les met en avant ;
  - les autres votes (articles, amendements…) : rangés dans une liste
    repliée, que l'on ouvre en cliquant.
*/

import { creer, lienOfficiel, NON_DISPONIBLE } from "./outils.js";
import { blocGroupes, blocGroupesReplie } from "./groupes.js";

/** Vrai pour un vote sur le texte entier ou une motion de censure. */
function estPrincipal(vote) {
  return vote.sur_l_ensemble || vote.type === "motion de censure";
}

/**
 * Un vote est-il attendu pour ce débat ? Seulement s'il porte sur un texte
 * (il a un dossier législatif). Un hommage ou des questions au Gouvernement
 * ne sont jamais votés.
 */
function debatAvecVoteAttendu(debat) {
  return Boolean(debat.dossier) && /discussion|vote/i.test(debat.type || "");
}

/**
 * Votes d'un débat. Renvoie un élément à ajouter, ou null s'il n'y a rien à afficher.
 * @param estPasse          vrai si la séance a eu lieu avant aujourd'hui
 * @param seanceAAutresVotes vrai si la séance a des votes non reliés à un débat
 */
export function blocVotesDebat(debat, estPasse, seanceAAutresVotes) {
  if (debat.votes.length > 0) {
    return blocVotes(debat.votes, "sur ce texte");
  }
  if (!estPasse || !debatAvecVoteAttendu(debat)) {
    return null;
  }
  if (seanceAAutresVotes) {
    // Le vote est peut-être parmi les « autres votes » : on y renvoie, sans rien affirmer.
    return creer("p", { classe: "vote-absent explication", texte:
      "Aucun vote n'est relié directement à ce sujet dans les données officielles : "
      + "consultez les « Autres votes de la séance » ci-dessous." });
  }
  return creer("p", { classe: "vote-absent non-disponible", texte: `Résultat du vote : ${NON_DISPONIBLE}` });
}

/**
 * Votes d'une séance qu'on ne sait pas rattacher à un débat précis.
 * Renvoie un élément, ou null s'il n'y en a pas.
 */
export function blocAutresVotesSeance(seance) {
  if (seance.autres_votes.length === 0) return null;
  return creer("section", { classe: "autres-votes-seance" }, [
    creer("h4", { texte: "Autres votes de la séance" }),
    blocVotes(seance.autres_votes, "de cette séance"),
  ]);
}

/** Votes principaux en cartes, puis les autres dans une liste repliée. */
function blocVotes(votes, precision) {
  const principaux = votes.filter(estPrincipal);
  const autres = votes.filter((v) => !estPrincipal(v));
  const bloc = creer("div", { classe: "votes" });

  for (const vote of principaux) {
    bloc.append(carteVote(vote));
  }

  if (autres.length > 0) {
    const texte = autres.length === 1
      ? `Voir l'autre vote ${precision} (article, amendement…)`
      : `Voir les ${autres.length} autres votes ${precision} (articles, amendements…)`;
    bloc.append(
      creer("details", { classe: "liste-votes" }, [
        creer("summary", { texte }),
        creer("ul", {}, autres.map(ligneVote)),
      ]),
    );
  }
  return bloc;
}

/** Carte mise en avant pour un vote principal. */
export function carteVote(vote) {
  const estMotion = vote.type === "motion de censure";
  return creer("div", { classe: "carte-vote" }, [
    creer("div", { classe: "entete-vote" }, [
      creer("span", { classe: "type-vote", texte: estMotion ? "Motion de censure" : "Vote sur le texte entier" }),
      badgeResultat(vote.resultat),
    ]),
    creer("p", { classe: "titre-vote", texte: majuscule(vote.titre) }),
    ...(estMotion ? detailMotion(vote) : [decompte(vote), barreDecompte(vote)]),
    blocGroupes(vote),
    // D'abord le vote de chaque député (sur ce site), puis le détail officiel.
    lienVoteDeputes(vote),
    creer("p", { classe: "lien-vote" }, [
      lienOfficiel(vote.lien, vote.chambre === "senat"
        ? `Voir le scrutin n° ${vote.numero} sur le site du Sénat`
        : `Détail du vote n° ${vote.numero}`),
    ]),
  ]);
}

/**
 * Lien vers la page du site qui montre le vote de chaque député
 * (Assemblée nationale seulement : la liste nom par nom du Sénat n'est pas lue).
 */
export function lienVoteDeputes(vote, balise = "p") {
  if (vote.chambre === "senat" || !vote.numero) return null;
  return creer(balise, { classe: "lien-vote-deputes" }, [
    creer("a", { texte: "Vote de chaque député", attributs: { href: `scrutin.html?n=${encodeURIComponent(vote.numero)}` } }),
  ]);
}

/**
 * Motion de censure : seuls les votes « pour » sont comptés. La motion est
 * adoptée si elle atteint la majorité absolue des députés (en général 289).
 * Si elle est adoptée, le Gouvernement doit démissionner (Constitution, art. 49 et 50).
 */
function detailMotion(vote) {
  const elements = [];
  if (vote.pour === null) {
    elements.push(creer("p", { classe: "decompte non-disponible", texte: `Décompte : ${NON_DISPONIBLE}` }));
  } else if (vote.voix_necessaires) {
    elements.push(
      creer("p", { classe: "decompte", texte: `Votes pour : ${vote.pour} (il en fallait au moins ${vote.voix_necessaires})` }),
      barreSeuil(vote.pour, vote.voix_necessaires),
    );
  } else {
    elements.push(creer("p", { classe: "decompte", texte: `Votes pour : ${vote.pour}` }));
  }

  let consequence = null;
  if (vote.resultat === "adopté") consequence = "La motion est adoptée : le Gouvernement est renversé et doit démissionner.";
  if (vote.resultat === "rejeté") consequence = "La motion est rejetée : le Gouvernement reste en place.";
  if (consequence) elements.push(creer("p", { classe: "consequence", texte: consequence }));
  return elements;
}

/** Barre de progression : votes « pour » obtenus par rapport au seuil à atteindre. */
function barreSeuil(pour, necessaires) {
  const barre = creer("div", { classe: "barre-vote barre-seuil", attributs: { "aria-hidden": "true" } });
  const part = creer("span", { classe: pour >= necessaires ? "part-pour" : "part-contre" });
  part.style.width = `${Math.min(100, (pour / necessaires) * 100)}%`;
  barre.append(part);
  return barre;
}

/** Ligne compacte pour les autres votes. */
function ligneVote(vote) {
  return creer("li", { classe: "ligne-vote" }, [
    badgeResultat(vote.resultat),
    creer("span", { classe: "titre-vote", texte: ` ${majuscule(vote.titre)} ` }),
    decompte(vote, true),
    " ",
    lienOfficiel(vote.lien, vote.chambre === "senat" ? `n° ${vote.numero} (site du Sénat)` : `n° ${vote.numero}`),
    lienVoteDeputes(vote, "span"),
    blocGroupesReplie(vote),
  ]);
}

export function badgeResultat(resultat) {
  if (resultat === "adopté") return creer("span", { classe: "badge badge-adopte", texte: "Adopté" });
  if (resultat === "rejeté") return creer("span", { classe: "badge badge-rejete", texte: "Rejeté" });
  return creer("span", { classe: "badge", texte: `Résultat : ${NON_DISPONIBLE}` });
}

/** « Pour 121 · Contre 0 · Abstentions 15 » */
function decompte(vote, compact = false) {
  if (vote.pour === null || vote.contre === null) {
    return creer("span", { classe: "decompte non-disponible", texte: `Décompte : ${NON_DISPONIBLE}` });
  }
  const abstentions = vote.abstentions ?? 0;
  const texte = compact
    ? `(${vote.pour} pour, ${vote.contre} contre, ${abstentions} abst.)`
    : `Pour : ${vote.pour} · Contre : ${vote.contre} · Abstentions : ${abstentions}`;
  return creer(compact ? "span" : "p", { classe: "decompte", texte });
}

/** Barre de couleur montrant la répartition pour / contre / abstentions. */
function barreDecompte(vote) {
  const total = (vote.pour ?? 0) + (vote.contre ?? 0) + (vote.abstentions ?? 0);
  if (vote.pour === null || vote.contre === null || total === 0) return null;
  const barre = creer("div", { classe: "barre-vote", attributs: { "aria-hidden": "true" } });
  for (const [classe, nombre] of [["pour", vote.pour], ["contre", vote.contre], ["abstention", vote.abstentions ?? 0]]) {
    if (nombre > 0) {
      const part = creer("span", { classe: `part-${classe}` });
      part.style.width = `${(nombre / total) * 100}%`;
      barre.append(part);
    }
  }
  return barre;
}

/** Met une majuscule au début : « l'ensemble… » → « L'ensemble… » */
export function majuscule(texte) {
  if (!texte) return `Intitulé : ${NON_DISPONIBLE}`;
  return texte.charAt(0).toUpperCase() + texte.slice(1);
}
