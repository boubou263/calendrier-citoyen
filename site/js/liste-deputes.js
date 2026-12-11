/*
  Page « Députés » : la liste des députés de la législature, avec une
  recherche par nom ou par département (nom ou numéro : « Vaucluse », « 84 »).
  Les anciens députés (remplacés en cours de législature) sont masqués,
  sauf si l'on coche « Anciens députés aussi ».
  Tout se passe dans le navigateur, à partir de donnees/assemblee/deputes.json.
*/

import { chargerDeputes, chargerGroupes, chargerMeta } from "./donnees.js";
import { circonscription, nomComplet, simplifier } from "./deputes-outils.js";
import { afficherPiedDePage } from "./pied-de-page.js";
import { creer, dateCourte, NON_DISPONIBLE } from "./outils.js";

const elements = {
  recherche: document.getElementById("champ-recherche"),
  anciens: document.getElementById("anciens-deputes"),
  nombre: document.getElementById("nombre-deputes"),
  liste: document.getElementById("liste-deputes"),
};

let deputes = [];
let groupes = {};

async function demarrer() {
  try {
    const [meta, liste, listeGroupes] = await Promise.all([chargerMeta(), chargerDeputes(), chargerGroupes()]);
    afficherPiedDePage(document.getElementById("pied-de-page"), meta);
    groupes = listeGroupes;
    deputes = liste.map((depute) => ({
      ...depute,
      recherche: simplifier(`${depute.prenom} ${depute.nom} ${depute.departement || ""}`),
      // « 01 » et « 1 » désignent le même département.
      numero: (depute.num_departement || "").replace(/^0+/, "").toLowerCase(),
    }));
  } catch (erreur) {
    console.error(erreur);
    elements.liste.replaceChildren(creer("li", { classe: "non-disponible", texte: `Liste des députés : ${NON_DISPONIBLE}` }));
    return;
  }

  // La recherche est gardée dans l'adresse (…/deputes.html?q=vaucluse) pour pouvoir la partager.
  const parametres = new URLSearchParams(location.search);
  elements.recherche.value = parametres.get("q") || "";
  elements.anciens.checked = parametres.get("anciens") === "1";

  elements.recherche.addEventListener("input", () => { afficher(); memoriser(); });
  elements.anciens.addEventListener("change", () => { afficher(); memoriser(); });
  afficher();
}

function memoriser() {
  const parametres = new URLSearchParams();
  if (elements.recherche.value.trim()) parametres.set("q", elements.recherche.value.trim());
  if (elements.anciens.checked) parametres.set("anciens", "1");
  const suite = parametres.toString();
  history.replaceState(null, "", suite ? `?${suite}` : location.pathname);
}

/** Vrai si le député correspond à tous les mots tapés. */
function correspond(depute, mots) {
  return mots.every((mot) => {
    // Un nombre seul (« 84 », « 971 ») : numéro de département exact.
    if (/^\d+$/.test(mot)) return depute.numero === mot.replace(/^0+/, "");
    return depute.recherche.includes(mot) || depute.numero === mot;
  });
}

function afficher() {
  const mots = simplifier(elements.recherche.value).split(/\s+/).filter(Boolean);
  const visibles = deputes.filter((depute) =>
    (elements.anciens.checked || depute.en_fonction) && correspond(depute, mots));

  elements.nombre.textContent = visibles.length === 1 ? "1 député" : `${visibles.length} députés`;
  if (visibles.length === 0) {
    elements.liste.replaceChildren(creer("li", { classe: "aucun-texte", texte: "Aucun député ne correspond à cette recherche." }));
    return;
  }
  elements.liste.replaceChildren(...visibles.map(ligneDepute));
}

/** Une ligne : nom (lien vers sa page), circonscription, groupe, et fin de mandat éventuelle. */
function ligneDepute(depute) {
  const groupe = groupes[depute.groupe];
  const details = [
    creer("span", { texte: circonscription(depute) }),
    creer("span", { texte: groupe ? groupe.sigle : `Groupe : ${NON_DISPONIBLE}` }),
  ];
  if (!depute.en_fonction) {
    const mot = depute.civilite === "Mme" ? "Ancienne députée" : "Ancien député";
    details.push(creer("span", {
      classe: "ancien-depute",
      texte: depute.fin ? `${mot} · mandat terminé le ${dateCourte(depute.fin)}` : mot,
    }));
  }
  return creer("li", { classe: "ligne-texte" }, [
    creer("a", {
      classe: "titre-ligne-texte",
      texte: nomComplet(depute),
      attributs: { href: `depute.html?id=${encodeURIComponent(depute.id)}` },
    }),
    creer("p", { classe: "details-ligne-texte" }, details),
  ]);
}

demarrer();
