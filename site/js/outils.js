/*
  Petits outils communs à tout le site :
  création d'éléments de la page et mise en forme des dates en français.
*/

/**
 * Crée un élément HTML.
 * On passe toujours par `textContent` pour le texte : ainsi, un texte venant
 * des données ne peut jamais être interprété comme du code.
 *
 * Exemple : creer("a", { texte: "Voir", attributs: { href: "…" } })
 */
export function creer(balise, { classe, texte, attributs } = {}, enfants = []) {
  const element = document.createElement(balise);
  if (classe) element.className = classe;
  if (texte !== undefined && texte !== null) element.textContent = texte;
  for (const [nom, valeur] of Object.entries(attributs || {})) {
    element.setAttribute(nom, valeur);
  }
  for (const enfant of enfants) {
    if (enfant) element.append(enfant);
  }
  return element;
}

/**
 * Crée un lien vers un site officiel, ouvert dans un nouvel onglet.
 */
export function lienOfficiel(adresse, texte) {
  return creer("a", {
    texte,
    attributs: {
      href: adresse,
      target: "_blank",
      rel: "noopener noreferrer",
    },
  }, [
    // Invisible à l'écran (la flèche ↗ suffit), mais lu par les lecteurs d'écran.
    creer("span", { classe: "pour-lecteur-ecran", texte: " (site officiel, s'ouvre dans un nouvel onglet)" }),
  ]);
}

/** Texte affiché quand une information manque dans les données. */
export const NON_DISPONIBLE = "information non disponible";

/* ---------- Dates ---------- */

const NOMS_MOIS = [
  "janvier", "février", "mars", "avril", "mai", "juin",
  "juillet", "août", "septembre", "octobre", "novembre", "décembre",
];
const NOMS_JOURS = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"];

/** « 2026-12-10 » → objet Date (à midi, pour éviter les décalages d'heure). */
function versDate(jour) {
  const [annee, mois, numero] = jour.split("-").map(Number);
  return new Date(annee, mois - 1, numero, 12);
}

/** Date du jour au format « AAAA-MM-JJ », selon l'heure de l'ordinateur. */
export function aujourdhui() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** « 2026-12-10 » → « jeudi 10 décembre 2026 » */
export function dateLongue(jour) {
  const d = versDate(jour);
  const numero = d.getDate() === 1 ? "1er" : d.getDate();
  return `${NOMS_JOURS[d.getDay()]} ${numero} ${NOMS_MOIS[d.getMonth()]} ${d.getFullYear()}`;
}

/** « 2026-07-21 » → « 21 juil. 2026 » (format court, pour les listes) */
export function dateCourte(jour) {
  return versDate(jour).toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" });
}

/** « 2026-12 » → « décembre 2026 » */
export function nomMois(mois) {
  const [annee, numero] = mois.split("-").map(Number);
  return `${NOMS_MOIS[numero - 1]} ${annee}`;
}

/** Mois voisin : moisVoisin("2026-12", 1) → « 2027-01 » */
export function moisVoisin(mois, decalage) {
  const [annee, numero] = mois.split("-").map(Number);
  const d = new Date(annee, numero - 1 + decalage, 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

/**
 * Heure d'une séance : « 2026-12-10T09:00:00.000+01:00 » → « 9 h 00 ».
 * L'heure est déjà donnée à l'heure de Paris : on la lit telle quelle.
 */
export function heure(horodatage) {
  const [h, m] = horodatage.slice(11, 16).split(":");
  return `${Number(h)} h ${m}`;
}

/** Date et heure de mise à jour, affichées à l'heure de Paris. */
export function dateHeureParis(horodatage) {
  return new Date(horodatage).toLocaleString("fr-FR", {
    timeZone: "Europe/Paris",
    dateStyle: "long",
    timeStyle: "short",
  });
}

/** Tous les jours d'un mois : « 2026-12 » → ["2026-12-01", …, "2026-12-31"] */
export function joursDuMois(mois) {
  const [annee, numero] = mois.split("-").map(Number);
  const nombre = new Date(annee, numero, 0).getDate();
  return Array.from({ length: nombre }, (_, i) => `${mois}-${String(i + 1).padStart(2, "0")}`);
}

/** Position dans la semaine, du lundi (0) au dimanche (6). */
export function positionDansLaSemaine(jour) {
  return (versDate(jour).getDay() + 6) % 7;
}
