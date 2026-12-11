/*
  Page d'un député : depute.html?id=<identifiant à l'Assemblée> (ex. depute.html?id=PA796118).

  Elle montre :
  - qui est le député (circonscription, groupe, mandat, fiche officielle) ;
  - le nombre de ses votes pour, contre, abstentions ;
  - ses votes sur les textes entiers et les motions de censure ;
  - tous ses autres votes, mois par mois (repliés, chargés à l'ouverture).

  Un député absent d'un scrutin n'apparaît pas dans les données : le site
  indique alors « pas de vote enregistré », sans en dire plus.
*/

import { chargerDepute, chargerGroupes, chargerMeta, chargerScrutinsDuMois, chargerScrutinsPrincipaux } from "./donnees.js";
import { blocGroupe, circonscription, motDepute, nomComplet } from "./deputes-outils.js";
import { afficherPiedDePage } from "./pied-de-page.js";
import { creer, dateCourte, lienOfficiel, nomMois, NON_DISPONIBLE } from "./outils.js";
import { badgeResultat, majuscule } from "./votes.js";

const fiche = document.getElementById("fiche-depute");

const POSITIONS = { p: "Pour", c: "Contre", a: "Abstention", n: "Non-votant" };
const SOUHAITS = { p: "voter pour", c: "voter contre", a: "s'abstenir", n: "ne pas prendre part au vote" };

async function demarrer() {
  // L'identifiant ne doit contenir que des lettres et des chiffres (ex. PA796118).
  const identifiant = new URLSearchParams(location.search).get("id") || "";
  let groupes = {};
  try {
    const [meta, listeGroupes] = await Promise.all([chargerMeta(), chargerGroupes()]);
    groupes = listeGroupes;
    afficherPiedDePage(document.getElementById("pied-de-page"), meta);
  } catch (erreur) {
    console.error(erreur);
  }

  if (!/^[A-Z0-9]+$/.test(identifiant)) {
    afficherIntrouvable();
    return;
  }
  let depute;
  try {
    depute = await chargerDepute(identifiant);
  } catch (erreur) {
    console.error(erreur);
    afficherIntrouvable();
    return;
  }
  afficherDepute(depute, groupes);

  try {
    afficherVotesPrincipaux(depute, await chargerScrutinsPrincipaux());
  } catch (erreur) {
    console.error(erreur);
    document.getElementById("votes-principaux").replaceChildren(
      creer("p", { classe: "non-disponible", texte: `Votes : ${NON_DISPONIBLE}` }));
  }
}

function afficherIntrouvable() {
  fiche.replaceChildren(
    creer("h2", { texte: `Député : ${NON_DISPONIBLE}` }),
    creer("p", {}, [creer("a", { texte: "Retour à tous les députés", attributs: { href: "deputes.html" } })]),
  );
}

/* ---------- En-tête : qui est le député ---------- */

function afficherDepute(depute, groupes) {
  const nom = nomComplet(depute);
  document.title = `${nom} | Calendrier citoyen des débats`;
  const tous = Object.values(depute.votes).flat();

  fiche.replaceChildren(
    creer("p", {}, [creer("a", { classe: "retour", texte: "‹ Retour à tous les députés", attributs: { href: "deputes.html" } })]),
    creer("h2", { classe: "titre-texte", texte: nom }),
    creer("p", { classe: "infos-depute" }, [creer("span", { texte: circonscription(depute) })]),
    creer("p", { classe: "infos-depute" }, [blocGroupe(depute.groupe, groupes)]),
    creer("ul", { classe: "mandats-depute" }, depute.mandats.map((mandat) => ligneMandat(mandat, depute))),
    creer("p", { classe: "lien-dossier" }, [lienOfficiel(depute.lien, "Fiche sur le site de l'Assemblée nationale")]),
    decompte(tous),
    creer("section", { classe: "partie-texte" }, [
      creer("h3", { texte: "Votes sur les textes entiers et motions de censure" }),
      creer("div", { attributs: { id: "votes-principaux" } }, [creer("p", { texte: "Chargement…" })]),
    ]),
    creer("section", { classe: "partie-texte" }, [
      creer("h3", { texte: "Tous ses votes, mois par mois" }),
      ...votesParMois(depute),
    ]),
  );
}

/** « Mandat du 7 juil. 2024 à aujourd'hui » ou « … au 3 oct. 2024 · Nomination au Gouvernement » */
function ligneMandat(mandat, depute) {
  const debut = mandat.debut ? dateCourte(mandat.debut) : NON_DISPONIBLE;
  if (!mandat.fin) return creer("li", { texte: `${majuscule(motDepute(depute))} depuis le ${debut}` });
  const texte = `Mandat du ${debut} au ${dateCourte(mandat.fin)}`;
  return creer("li", { texte: mandat.cause_fin ? `${texte} · ${mandat.cause_fin}` : texte });
}

/** « 2 040 votes enregistrés : 1 200 pour · 500 contre · … » */
function decompte(votes) {
  const nombre = (code) => votes.filter((vote) => vote[1] === code).length;
  const delegation = votes.filter((vote) => vote[2] === 1).length;
  const format = (n) => n.toLocaleString("fr-FR");
  const morceaux = [
    `${format(nombre("p"))} pour`,
    `${format(nombre("c"))} contre`,
    `${format(nombre("a"))} abstention${nombre("a") > 1 ? "s" : ""}`,
    `${format(nombre("n"))} non-votant${nombre("n") > 1 ? "s" : ""}`,
  ];
  return creer("div", { classe: "decompte-depute" }, [
    creer("p", {}, [
      creer("strong", { texte: `${format(votes.length)} vote${votes.length > 1 ? "s" : ""} enregistré${votes.length > 1 ? "s" : ""}` }),
      creer("span", { texte: ` : ${morceaux.join(" · ")}` }),
    ]),
    delegation > 0 ? creer("p", { classe: "precision-depute", texte: `dont ${format(delegation)} par délégation` }) : null,
  ]);
}

/* ---------- Votes sur les textes entiers et motions de censure ---------- */

function afficherVotesPrincipaux(depute, principaux) {
  // Position du député pour chaque scrutin : { numéro : [numéro, position, délégation, mise au point] }
  const positions = new Map(Object.values(depute.votes).flat().map((vote) => [vote[0], vote]));

  // Seulement les scrutins qui ont eu lieu pendant son mandat.
  const pendantLeMandat = (date) => depute.mandats.some((mandat) =>
    (!mandat.debut || date >= mandat.debut) && (!mandat.fin || date <= mandat.fin));

  const lignes = Object.entries(principaux)
    .map(([numero, scrutin]) => ({ numero: Number(numero), ...scrutin }))
    .filter((scrutin) => scrutin.date && pendantLeMandat(scrutin.date))
    .sort((a, b) => b.numero - a.numero)
    .map((scrutin) => ligneScrutin(scrutin, positions.get(scrutin.numero)));

  document.getElementById("votes-principaux").replaceChildren(lignes.length
    ? creer("ul", { classe: "liste-votes-depute" }, lignes)
    : creer("p", { texte: "Aucun vote de ce type pendant son mandat." }));
}

/* ---------- Tous les votes, mois par mois ---------- */

function votesParMois(depute) {
  const mois = Object.keys(depute.votes).sort().reverse();
  if (mois.length === 0) return [creer("p", { texte: "Aucun vote enregistré." })];

  return mois.map((unMois) => {
    const votes = depute.votes[unMois];
    const liste = creer("ul", { classe: "liste-votes-depute" }, [creer("li", { texte: "Chargement…" })]);
    const bloc = creer("details", { classe: "mois-votes" }, [
      creer("summary", { texte: `${majuscule(nomMois(unMois))} · ${votes.length} vote${votes.length > 1 ? "s" : ""}` }),
      liste,
    ]);
    // Les titres des scrutins du mois ne sont chargés qu'à la première ouverture.
    bloc.addEventListener("toggle", async () => {
      if (!bloc.open || bloc.dataset.charge) return;
      bloc.dataset.charge = "oui";
      try {
        const scrutins = await chargerScrutinsDuMois(unMois);
        liste.replaceChildren(...votes.map((vote) =>
          ligneScrutin({ numero: vote[0], ...(scrutins[vote[0]] || {}) }, vote)));
      } catch (erreur) {
        console.error(erreur);
        liste.replaceChildren(creer("li", { classe: "non-disponible", texte: `Votes : ${NON_DISPONIBLE}` }));
      }
    });
    return bloc;
  });
}

/* ---------- Une ligne de vote ---------- */

/**
 * Date · intitulé du scrutin, puis : position du député, résultat du vote,
 * lien vers le scrutin officiel et, s'il existe, vers la page du texte.
 */
function ligneScrutin(scrutin, vote) {
  const position = vote
    ? creer("span", { classe: `position-depute position-${vote[1]}` }, [
      creer("span", { classe: "carre-position", attributs: { "aria-hidden": "true" } }),
      creer("span", { texte: POSITIONS[vote[1]] || NON_DISPONIBLE }),
    ])
    : creer("span", { classe: "position-depute position-aucune", texte: "Pas de vote enregistré" });

  const precisions = [];
  if (vote && vote[2] === 1) precisions.push("par délégation");
  if (vote && vote[3]) precisions.push(`mise au point : a indiqué avoir voulu ${SOUHAITS[vote[3]] || NON_DISPONIBLE}`);

  return creer("li", { classe: "ligne-vote-depute" }, [
    creer("p", { classe: "intitule-vote-depute" }, [
      creer("span", { classe: "date-vote-depute", texte: scrutin.date ? dateCourte(scrutin.date) : `Date : ${NON_DISPONIBLE}` }),
      creer("span", { texte: ` · ${majuscule(scrutin.titre)}` }),
    ]),
    creer("p", { classe: "details-vote-depute" }, [
      position,
      precisions.length ? creer("span", { classe: "precision-depute", texte: precisions.join(" · ") }) : null,
      creer("span", {}, [creer("span", { classe: "pour-lecteur-ecran", texte: "Résultat du vote : " }), badgeResultat(scrutin.resultat)]),
      scrutin.lien ? lienOfficiel(scrutin.lien, `Scrutin n° ${scrutin.numero}`) : null,
      creer("a", { texte: "Vote de chaque député", attributs: { href: `scrutin.html?n=${encodeURIComponent(scrutin.numero)}` } }),
      scrutin.page_texte
        ? creer("a", { texte: "Page du texte", attributs: { href: `texte.html?id=${encodeURIComponent(scrutin.page_texte)}` } })
        : null,
    ]),
  ]);
}

demarrer();
