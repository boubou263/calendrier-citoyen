/*
  Point de départ du site : il charge les données, puis relie
  le calendrier, le détail du jour et le pied de page.

  L'adresse de la page garde le jour affiché (ex. …/index.html#2026-12-10),
  pour pouvoir partager un lien vers une journée précise.
*/

import { chargerGroupes, chargerMeta, chargerSeancesDuMois } from "./donnees.js";
import { definirGroupes } from "./groupes.js";
import { afficherCalendrier } from "./calendrier.js";
import { afficherJour } from "./jour.js";
import { afficherPiedDePage } from "./pied-de-page.js";
import { aujourdhui, dateLongue, moisVoisin, nomMois } from "./outils.js";

const elements = {
  titreMois: document.getElementById("titre-mois"),
  calendrier: document.getElementById("calendrier"),
  detailJour: document.getElementById("detail-jour"),
  piedDePage: document.getElementById("pied-de-page"),
  filtres: document.querySelectorAll(".filtres input[type=checkbox]"),
  precedent: document.getElementById("mois-precedent"),
  suivant: document.getElementById("mois-suivant"),
};

// État de la page : ce qui est affiché en ce moment.
const etat = {
  moisDisponibles: [],
  mois: null,
  jour: null,
  seances: [],          // toutes les séances du mois
  chambres: new Set(["assemblee", "senat", "conseil"]),  // cases cochées dans les filtres
  jourActuel: aujourdhui(),
};

/** Séances du mois à afficher, selon les cases cochées (Assemblée / Sénat / Conseil des ministres). */
function seancesVisibles() {
  return etat.seances.filter((s) => etat.chambres.has(s.chambre));
}

async function demarrer() {
  try {
    const [meta, groupes] = await Promise.all([chargerMeta(), chargerGroupes()]);
    definirGroupes(groupes);
    afficherPiedDePage(elements.piedDePage, meta);
    etat.moisDisponibles = meta.mois_disponibles;

    elements.precedent.addEventListener("click", () => changerDeMois(-1));
    elements.suivant.addEventListener("click", () => changerDeMois(1));
    for (const caseACocher of elements.filtres) {
      caseACocher.addEventListener("change", () => {
        if (caseACocher.checked) etat.chambres.add(caseACocher.value);
        else etat.chambres.delete(caseACocher.value);
        // Le jour affiché peut ne plus avoir de séance : on en choisit un autre si besoin.
        etat.jour = choisirJour(etat.jour);
        dessiner();
      });
    }
    // Si l'adresse change (lien partagé ouvert dans un onglet déjà ouvert…),
    // on affiche le jour demandé.
    window.addEventListener("hashchange", () => {
      const jour = lireJourDansAdresse();
      if (jour) afficherMois(moisLePlusProche(jour.slice(0, 7)), jour);
    });

    // Jour demandé dans l'adresse, sinon aujourd'hui.
    const jourDemande = lireJourDansAdresse();
    const jourDeDepart = jourDemande || etat.jourActuel;
    await afficherMois(moisLePlusProche(jourDeDepart.slice(0, 7)), jourDemande);
  } catch (erreur) {
    console.error(erreur);
    elements.titreMois.textContent = "Erreur";
    elements.detailJour.textContent =
      "Les données n'ont pas pu être chargées. Réessayez dans quelques instants.";
  }
}

/** Affiche un mois et choisit le jour à détailler. */
async function afficherMois(mois, jourSouhaite = null) {
  etat.mois = mois;
  etat.seances = await chargerSeancesDuMois(mois, etat.moisDisponibles);
  etat.jour = choisirJour(jourSouhaite);
  dessiner();
}

/** Choisit le jour à afficher dans le mois courant. */
function choisirJour(jourSouhaite) {
  const joursAvecSeance = [...new Set(seancesVisibles().map((s) => s.date))].sort();
  if (joursAvecSeance.length === 0) return null;
  if (jourSouhaite && joursAvecSeance.includes(jourSouhaite)) return jourSouhaite;
  // Par défaut : la prochaine séance à partir d'aujourd'hui, sinon la dernière du mois.
  return joursAvecSeance.find((j) => j >= etat.jourActuel)
    || joursAvecSeance[joursAvecSeance.length - 1];
}

function choisirJourCourant(jour) {
  etat.jour = jour;
  dessiner({ focusSurJourChoisi: true });
  // Sur mobile, le détail est sous le calendrier : on le fait apparaître.
  if (window.matchMedia("(max-width: 900px)").matches) {
    const sansAnimation = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    elements.detailJour.scrollIntoView({ behavior: sansAnimation ? "auto" : "smooth", block: "start" });
  }
}

function changerDeMois(decalage) {
  afficherMois(moisVoisin(etat.mois, decalage));
}

/** Redessine toute la page à partir de l'état. */
function dessiner({ focusSurJourChoisi = false } = {}) {
  elements.titreMois.textContent = nomMois(etat.mois);
  elements.precedent.disabled = etat.mois <= etat.moisDisponibles[0];
  elements.suivant.disabled = etat.mois >= etat.moisDisponibles[etat.moisDisponibles.length - 1];

  afficherCalendrier(elements.calendrier, {
    mois: etat.mois,
    seances: seancesVisibles(),
    jourChoisi: etat.jour,
    jourActuel: etat.jourActuel,
    quandOnChoisit: choisirJourCourant,
    focusSurJourChoisi,
  });
  afficherJour(elements.detailJour, {
    jour: etat.jour,
    mois: etat.mois,
    seances: seancesVisibles(),
    jourActuel: etat.jourActuel,
  });

  // Met à jour l'adresse sans ajouter d'entrée dans l'historique du navigateur.
  history.replaceState(null, "", `#${etat.jour || etat.mois}`);

  annoncer();
}

/** Phrase courte lue par les lecteurs d'écran pour dire ce qui vient de s'afficher. */
function annoncer() {
  const annonce = document.getElementById("annonce");
  if (!etat.jour) {
    annonce.textContent = `${nomMois(etat.mois)} : aucune séance publique.`;
    return;
  }
  const nombre = seancesVisibles().filter((s) => s.date === etat.jour).length;
  annonce.textContent = `${dateLongue(etat.jour)} : ${nombre === 1 ? "1 séance affichée" : `${nombre} séances affichées`}.`;
}

/** Lit « #2026-12-10 » ou « #2026-12 » dans l'adresse de la page. */
function lireJourDansAdresse() {
  const valeur = location.hash.slice(1);
  if (/^\d{4}-\d{2}-\d{2}$/.test(valeur)) return valeur;
  if (/^\d{4}-\d{2}$/.test(valeur)) return `${valeur}-01`;
  return null;
}

/** Ramène un mois dans la période couverte par les données. */
function moisLePlusProche(mois) {
  const premier = etat.moisDisponibles[0];
  const dernier = etat.moisDisponibles[etat.moisDisponibles.length - 1];
  if (mois < premier) return premier;
  if (mois > dernier) return dernier;
  return mois;
}

demarrer();
