/*
  Page « Tous les textes » : la liste des textes de loi suivis par le site,
  du plus récemment actif au plus ancien, avec :
  - une recherche par mot dans le titre (sans tenir compte des accents ni
    des majuscules : « securite » trouve « Sécurité ») ;
  - une case pour ne garder que les lois promulguées.
  Tout se passe dans le navigateur, à partir de donnees/assemblee/textes.json.
*/

import { chargerMeta, chargerTextes } from "./donnees.js";
import { afficherPiedDePage } from "./pied-de-page.js";
import { aujourdhui, creer, dateCourte, NON_DISPONIBLE } from "./outils.js";

const elements = {
  recherche: document.getElementById("champ-recherche"),
  promulgues: document.getElementById("promulgues-seulement"),
  nombre: document.getElementById("nombre-textes"),
  liste: document.getElementById("liste-textes"),
};

const NOMS_CHAMBRES = { assemblee: "Assemblée nationale", senat: "Sénat" };

let textes = [];
const jourActuel = aujourdhui();

/** « Sécurité  SOCIALE » → « securite sociale » : pour comparer sans accents ni majuscules. */
function simplifier(texte) {
  return (texte || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

async function demarrer() {
  try {
    const [meta, liste] = await Promise.all([chargerMeta(), chargerTextes()]);
    afficherPiedDePage(document.getElementById("pied-de-page"), meta);
    textes = liste.map((texte) => ({ ...texte, recherche: simplifier(texte.titre) }));
  } catch (erreur) {
    console.error(erreur);
    elements.liste.replaceChildren(creer("li", { classe: "non-disponible", texte: `Liste des textes : ${NON_DISPONIBLE}` }));
    return;
  }

  // La recherche est gardée dans l'adresse (…/textes.html?q=logement) pour pouvoir la partager.
  const parametres = new URLSearchParams(location.search);
  elements.recherche.value = parametres.get("q") || "";
  elements.promulgues.checked = parametres.get("promulgues") === "1";

  elements.recherche.addEventListener("input", () => { afficher(); memoriser(); });
  elements.promulgues.addEventListener("change", () => { afficher(); memoriser(); });
  afficher();
}

function memoriser() {
  const parametres = new URLSearchParams();
  if (elements.recherche.value.trim()) parametres.set("q", elements.recherche.value.trim());
  if (elements.promulgues.checked) parametres.set("promulgues", "1");
  const suite = parametres.toString();
  history.replaceState(null, "", suite ? `?${suite}` : location.pathname);
}

function afficher() {
  // Tous les mots tapés doivent se trouver dans le titre, dans n'importe quel ordre.
  const mots = simplifier(elements.recherche.value).split(/\s+/).filter(Boolean);
  const visibles = textes.filter((texte) =>
    (!elements.promulgues.checked || texte.promulgation)
    && mots.every((mot) => texte.recherche.includes(mot)));

  elements.nombre.textContent = visibles.length === 1 ? "1 texte" : `${visibles.length} textes`;
  if (visibles.length === 0) {
    elements.liste.replaceChildren(creer("li", { classe: "aucun-texte", texte: "Aucun texte ne correspond à cette recherche." }));
    return;
  }
  elements.liste.replaceChildren(...visibles.map(ligneTexte));
}

/** Une ligne : titre (lien vers la page du texte), dernière étape, promulgation, débat à venir. */
function ligneTexte(texte) {
  const ligne = creer("li", { classe: "ligne-texte" }, [
    creer("a", {
      classe: "titre-ligne-texte",
      texte: texte.titre || `Titre : ${NON_DISPONIBLE}`,
      attributs: { href: `texte.html?id=${encodeURIComponent(texte.id)}` },
    }),
  ]);

  const details = [];
  if (texte.promulgation) {
    details.push(creer("span", { classe: "promulgue", texte: `Promulgué le ${dateCourte(texte.promulgation)}` }));
  } else if (texte.derniere_etape) {
    details.push(creer("span", { texte: decrireEtape(texte.derniere_etape) }));
  }
  const debat = texte.dernier_debat;
  if (debat && debat.date >= jourActuel) {
    details.push(creer("span", {
      classe: "debat-a-venir",
      texte: `Débat prévu le ${dateCourte(debat.date)} · ${NOMS_CHAMBRES[debat.chambre] || ""}`,
    }));
  }
  if (details.length > 0) ligne.append(creer("p", { classe: "details-ligne-texte" }, details));
  return ligne;
}

/** « 24 nov. 2026 · Sénat · Texte de la commission mixte paritaire : adopté » */
function decrireEtape(etape) {
  const morceaux = [dateCourte(etape.date), etape.chambre, etape.etape].filter(Boolean).join(" · ");
  if (etape.resultat) return `${morceaux} : ${etape.resultat}`;
  if (etape.depot_seulement) return `${morceaux} : déposé`;
  return morceaux;
}

demarrer();
