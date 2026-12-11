/*
  Page d'un vote de l'Assemblée nationale : scrutin.html?n=<numéro> (ex. scrutin.html?n=10382).

  Elle montre le résultat, puis, groupe par groupe, le nom des députés qui ont
  voté pour, contre, se sont abstenus ou n'ont pas pris part au vote (chaque
  nom mène à la page du député), et enfin les mises au point.

  Les absents ne sont pas cités dans les données de l'Assemblée : la page
  ne les liste pas.
*/

import { chargerDeputes, chargerGroupes, chargerMeta, chargerVote } from "./donnees.js";
import { nomComplet } from "./deputes-outils.js";
import { definirGroupes, groupeAssemblee } from "./groupes.js";
import { afficherPiedDePage } from "./pied-de-page.js";
import { creer, dateLongue, lienOfficiel, NON_DISPONIBLE } from "./outils.js";
import { badgeResultat, majuscule } from "./votes.js";

const fiche = document.getElementById("fiche-scrutin");

const POSITIONS = [["p", "Pour"], ["c", "Contre"], ["a", "Abstention"], ["n", "Non-votants"]];
const SOUHAITS = { p: "voter pour", c: "voter contre", a: "s'abstenir", n: "ne pas prendre part au vote" };

async function demarrer() {
  // Le numéro ne doit contenir que des chiffres (ex. 10382).
  const numero = new URLSearchParams(location.search).get("n") || "";
  try {
    const [meta, groupes] = await Promise.all([chargerMeta(), chargerGroupes()]);
    definirGroupes(groupes);
    afficherPiedDePage(document.getElementById("pied-de-page"), meta);
  } catch (erreur) {
    console.error(erreur);
  }

  if (!/^\d+$/.test(numero)) {
    afficherIntrouvable();
    return;
  }
  try {
    const [vote, deputes] = await Promise.all([chargerVote(numero), chargerDeputes()]);
    // Les députés sont notés par le nombre de leur identifiant : 796118 → PA796118.
    const parNumero = new Map(deputes.map((depute) => [depute.id.replace(/^PA/, ""), depute]));
    afficherVote(vote, parNumero);
  } catch (erreur) {
    console.error(erreur);
    afficherIntrouvable();
  }
}

function afficherIntrouvable() {
  fiche.replaceChildren(
    creer("h2", { texte: `Vote : ${NON_DISPONIBLE}` }),
    creer("p", {}, [creer("a", { texte: "Retour au calendrier", attributs: { href: "index.html" } })]),
  );
}

function afficherVote(vote, parNumero) {
  document.title = `Scrutin n° ${vote.numero} | Calendrier citoyen des débats`;
  const delegation = new Set(vote.par_delegation.map(String));

  fiche.replaceChildren(
    creer("div", { classe: "entete-vote" }, [
      creer("span", { classe: "type-vote", texte: `Assemblée nationale · scrutin n° ${vote.numero}` }),
      badgeResultat(vote.resultat),
    ]),
    creer("h2", { classe: "titre-texte", texte: majuscule(vote.titre) }),
    creer("p", { classe: "infos-depute", texte: vote.date ? majuscule(dateLongue(vote.date)) : `Date : ${NON_DISPONIBLE}` }),
    creer("p", { classe: "decompte", texte: decompte(vote) }),
    creer("p", { classe: "lien-dossier" }, [
      vote.lien ? lienOfficiel(vote.lien, `Détail officiel du vote n° ${vote.numero}`) : null,
      vote.page_texte
        ? creer("a", { texte: "Page du texte", attributs: { href: `texte.html?id=${encodeURIComponent(vote.page_texte)}` } })
        : null,
    ]),
    creer("section", { classe: "partie-texte" }, [
      creer("h3", { texte: "Vote de chaque député" }),
      ...(vote.groupes.length
        ? vote.groupes.map((groupe) => blocGroupe(groupe, parNumero, delegation))
        : [creer("p", { classe: "non-disponible", texte: `Vote de chaque député : ${NON_DISPONIBLE}` })]),
    ]),
    misesAuPoint(vote, parNumero),
  );
}

/** « Pour : 321 · Contre : 5 · Abstentions : 138 », ou le seuil pour une motion de censure. */
function decompte(vote) {
  if (vote.pour === null || vote.contre === null) return `Décompte : ${NON_DISPONIBLE}`;
  if (vote.type === "motion de censure") {
    return vote.voix_necessaires
      ? `Votes pour : ${vote.pour} (il en fallait au moins ${vote.voix_necessaires})`
      : `Votes pour : ${vote.pour}`;
  }
  return `Pour : ${vote.pour} · Contre : ${vote.contre} · Abstentions : ${vote.abstentions ?? 0}`;
}

/** Un groupe : nom, puis les noms des députés pour chaque position. */
function blocGroupe([code, membres, noms], parNumero, delegation) {
  const groupe = code && code !== "PO0" ? groupeAssemblee(code) : { sigle: `Groupe : ${NON_DISPONIBLE}`, nom: "" };
  const pastille = creer("span", { classe: "pastille-groupe", attributs: { "aria-hidden": "true" } });
  if (groupe.couleur && /^#[0-9a-fA-F]{6}$/.test(groupe.couleur)) pastille.style.background = groupe.couleur;

  const chiffres = POSITIONS.slice(0, 3).map(([code, nom]) => `${noms[code].length} ${nom.toLowerCase()}`).join(" · ")
    + (membres ? ` · ${membres} membres` : "");

  return creer("div", { classe: "groupe-scrutin" }, [
    creer("h4", { classe: "nom-groupe" }, [
      pastille,
      creer("strong", { texte: groupe.sigle }),
      groupe.nom && groupe.nom !== groupe.sigle ? creer("span", { classe: "nom-complet", texte: ` ${groupe.nom}` }) : null,
    ]),
    creer("p", { classe: "precision-depute", texte: chiffres }),
    ...POSITIONS
      .filter(([position]) => noms[position].length > 0)
      .map(([position, titre]) => creer("div", { classe: `position-scrutin position-${position}` }, [
        creer("p", { classe: "position-depute" }, [
          creer("span", { classe: "carre-position", attributs: { "aria-hidden": "true" } }),
          creer("span", { texte: `${titre} (${noms[position].length})` }),
        ]),
        creer("ul", { classe: "noms-scrutin" }, trier(noms[position], parNumero)
          .map((numero) => ligneNom(numero, parNumero, delegation))),
      ])),
  ]);
}

/** Trie les députés par nom de famille. */
function trier(numeros, parNumero) {
  const cle = (numero) => (parNumero.get(String(numero))?.nom_tri || "").toLowerCase();
  return [...numeros].sort((a, b) => cle(a).localeCompare(cle(b), "fr"));
}

function ligneNom(numero, parNumero, delegation) {
  const depute = parNumero.get(String(numero));
  if (!depute) return creer("li", { texte: `Député : ${NON_DISPONIBLE}` });
  return creer("li", {}, [
    creer("a", { texte: nomComplet(depute), attributs: { href: `depute.html?id=${encodeURIComponent(depute.id)}` } }),
    delegation.has(String(numero)) ? creer("span", { classe: "precision-depute", texte: " (par délégation)" }) : null,
  ]);
}

/** « M. Jérôme Guedj a indiqué avoir voulu s'abstenir. » */
function misesAuPoint(vote, parNumero) {
  const entrees = Object.entries(vote.mises_au_point || {});
  if (entrees.length === 0) return null;
  return creer("section", { classe: "partie-texte" }, [
    creer("h3", { texte: "Mises au point" }),
    creer("ul", { classe: "noms-scrutin-liste" }, trier(entrees.map(([numero]) => numero), parNumero).map((numero) => {
      const depute = parNumero.get(String(numero));
      const souhait = SOUHAITS[vote.mises_au_point[numero]] || NON_DISPONIBLE;
      return creer("li", {}, depute
        ? [
          creer("a", { texte: nomComplet(depute), attributs: { href: `depute.html?id=${encodeURIComponent(depute.id)}` } }),
          creer("span", { texte: ` a indiqué avoir voulu ${souhait}.` }),
        ]
        : [creer("span", { texte: `Député : ${NON_DISPONIBLE}` })]);
    })),
  ]);
}

demarrer();
