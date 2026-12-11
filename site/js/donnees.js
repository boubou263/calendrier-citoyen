/*
  Chargement des fichiers de données produits par scripts/transformer_donnees.py.
  Chaque mois n'est téléchargé qu'une fois, puis gardé en mémoire.
*/

const DOSSIER = "donnees";
const memoire = new Map();

/** Charge meta.json : source, date de mise à jour, mois disponibles. */
export async function chargerMeta() {
  return chargerJson(`${DOSSIER}/meta.json`);
}

/** Charge les groupes politiques : { code : { sigle, nom, couleur, … } } */
export async function chargerGroupes() {
  return chargerJson(`${DOSSIER}/assemblee/groupes.json`);
}

/**
 * Charge les séances d'un mois (« 2026-12 ») : celles de l'Assemblée et
 * celles du Sénat publiées par l'Assemblée (champ « chambre »).
 * Renvoie une liste vide si ce mois n'a aucune séance.
 */
export async function chargerSeancesDuMois(mois, moisDisponibles) {
  if (!moisDisponibles.includes(mois)) return [];
  if (!memoire.has(mois)) {
    memoire.set(mois, await chargerJson(`${DOSSIER}/assemblee/seances-${mois}.json`));
  }
  return memoire.get(mois);
}

/** Charge la liste de tous les textes (page « Tous les textes »). */
export async function chargerTextes() {
  return chargerJson(`${DOSSIER}/assemblee/textes.json`);
}

/** Charge la liste de tous les députés (page « Députés »). */
export async function chargerDeputes() {
  return chargerJson(`${DOSSIER}/assemblee/deputes.json`);
}

/** Charge un député et tous ses votes, rangés par mois. */
export async function chargerDepute(identifiant) {
  return chargerJson(`${DOSSIER}/assemblee/deputes/${identifiant}.json`);
}

/** Charge les votes sur un texte entier et les motions de censure : { numéro : scrutin } */
export async function chargerScrutinsPrincipaux() {
  return chargerJson(`${DOSSIER}/assemblee/scrutins-principaux.json`);
}

/** Charge le vote de chaque député pour un scrutin (groupe par groupe). */
export async function chargerVote(numero) {
  return chargerJson(`${DOSSIER}/assemblee/votes/${numero}.json`);
}

/** Charge le titre, la date et le résultat des scrutins d'un mois, une seule fois. */
const scrutinsEnMemoire = new Map();
export async function chargerScrutinsDuMois(mois) {
  if (!scrutinsEnMemoire.has(mois)) {
    scrutinsEnMemoire.set(mois, await chargerJson(`${DOSSIER}/assemblee/scrutins/${mois}.json`));
  }
  return scrutinsEnMemoire.get(mois);
}

/** Charge le parcours d'un texte (un petit fichier par texte), une seule fois. */
const parcoursEnMemoire = new Map();
export async function chargerParcours(identifiantDossier) {
  if (!parcoursEnMemoire.has(identifiantDossier)) {
    parcoursEnMemoire.set(
      identifiantDossier,
      await chargerJson(`${DOSSIER}/assemblee/parcours/${identifiantDossier}.json`),
    );
  }
  return parcoursEnMemoire.get(identifiantDossier);
}

async function chargerJson(adresse) {
  const reponse = await fetch(adresse);
  if (!reponse.ok) {
    throw new Error(`Impossible de charger ${adresse} (erreur ${reponse.status})`);
  }
  return reponse.json();
}
