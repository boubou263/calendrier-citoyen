/*
  Affichage du vote de chaque groupe politique pour un scrutin.

  Assemblée nationale : chaque vote contient une liste compacte
      [code du groupe, pour, contre, abstentions, nombre de membres]
  Les noms et couleurs des groupes viennent de groupes.json.

  Sénat : la liste « groupes_senat » donne directement le nom du groupe
      [nom du groupe, pour, contre, abstentions, nombre de membres]
  Le Sénat ne fournit pas de couleur : la pastille reste grise.

  La barre de chaque groupe est calculée sur le nombre de membres du groupe :
  on voit ainsi aussi la part des députés qui n'ont pas pris part au vote.
*/

import { creer, NON_DISPONIBLE } from "./outils.js";

let groupesConnus = {};

/** Enregistre la liste des groupes (appelé une fois au démarrage). */
export function definirGroupes(groupes) {
  groupesConnus = groupes || {};
}

/** Bloc « Comment ont voté les groupes » pour un vote. */
export function blocGroupes(vote) {
  const bloc = creer("div", { classe: "vote-groupes" }, [
    creer("p", { classe: "titre-groupes", texte: "Comment ont voté les groupes politiques" }),
  ]);

  const lignes = vote.chambre === "senat"
    ? (vote.groupes_senat || []).map(([nom, ...chiffres]) => [{ sigle: nom, nom }, ...chiffres])
    : (vote.groupes || []).map(([code, ...chiffres]) => [groupeAssemblee(code), ...chiffres]);

  if (lignes.length === 0) {
    bloc.append(creer("p", { classe: "non-disponible", texte: `Répartition par groupe : ${NON_DISPONIBLE}` }));
    return bloc;
  }

  bloc.append(legende(), creer("ul", { classe: "liste-groupes" }, lignes.map(ligneGroupe)));
  return bloc;
}

/** Version repliée, pour les votes secondaires (articles, amendements…). */
export function blocGroupesReplie(vote) {
  return creer("details", { classe: "groupes-replies" }, [
    creer("summary", { texte: "Voir par groupe" }),
    blocGroupes(vote),
  ]);
}

/** Nom, sigle et couleur d'un groupe de l'Assemblée, d'après groupes.json. */
export function groupeAssemblee(code) {
  const groupe = groupesConnus[code];
  return {
    sigle: groupe?.sigle || code,
    nom: groupe?.nom || `nom du groupe : ${NON_DISPONIBLE}`,
    couleur: groupe?.couleur,
  };
}

function legende() {
  const element = (classe, texte) => creer("span", { classe: "element-legende" }, [
    creer("span", { classe: `carre ${classe}`, attributs: { "aria-hidden": "true" } }),
    texte,
  ]);
  return creer("p", { classe: "legende-groupes" }, [
    element("part-pour", "pour"),
    element("part-contre", "contre"),
    element("part-abstention", "abstention"),
    element("part-absent", "n'ont pas pris part au vote"),
  ]);
}

function ligneGroupe([groupe, pour, contre, abstentions, membres]) {
  const { sigle, nom } = groupe;

  const pastille = creer("span", { classe: "pastille-groupe", attributs: { "aria-hidden": "true" } });
  if (groupe?.couleur && /^#[0-9a-fA-F]{6}$/.test(groupe.couleur)) {
    pastille.style.background = groupe.couleur;
  }

  const chiffres = pour === null || contre === null
    ? `Décompte : ${NON_DISPONIBLE}`
    : `${pour} pour · ${contre} contre · ${abstentions ?? 0} abst.`
      + (membres ? ` · ${membres} membres` : "");

  return creer("li", { classe: "ligne-groupe" }, [
    creer("div", { classe: "entete-groupe" }, [
      creer("span", { classe: "nom-groupe" }, [
        pastille,
        creer("strong", { texte: sigle }),
        // Certains groupes ont un nom identique à leur sigle : on ne le répète pas.
        nom !== sigle ? creer("span", { classe: "nom-complet", texte: ` ${nom}` }) : null,
      ]),
      creer("span", { classe: "chiffres-groupe", texte: chiffres }),
    ]),
    barreGroupe(pour, contre, abstentions, membres),
  ]);
}

/** Barre pour / contre / abstention / n'ont pas voté, sur le total des membres. */
function barreGroupe(pour, contre, abstentions, membres) {
  if (pour === null || contre === null) return null;
  const exprimes = pour + contre + (abstentions ?? 0);
  const total = Math.max(membres ?? 0, exprimes);
  if (total === 0) return null;

  const barre = creer("div", { classe: "barre-vote barre-groupe", attributs: { "aria-hidden": "true" } });
  for (const [classe, nombre] of [
    ["pour", pour], ["contre", contre], ["abstention", abstentions ?? 0], ["absent", total - exprimes],
  ]) {
    if (nombre > 0) {
      const part = creer("span", { classe: `part-${classe}` });
      part.style.width = `${(nombre / total) * 100}%`;
      barre.append(part);
    }
  }
  return barre;
}
