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
 * Charge les séances de l'Assemblée pour un mois (« 2026-12 »).
 * Renvoie une liste vide si ce mois n'a aucune séance.
 */
export async function chargerSeancesDuMois(mois, moisDisponibles) {
  if (!moisDisponibles.includes(mois)) return [];
  if (!memoire.has(mois)) {
    memoire.set(mois, await chargerJson(`${DOSSIER}/assemblee/seances-${mois}.json`));
  }
  return memoire.get(mois);
}

async function chargerJson(adresse) {
  const reponse = await fetch(adresse);
  if (!reponse.ok) {
    throw new Error(`Impossible de charger ${adresse} (erreur ${reponse.status})`);
  }
  return reponse.json();
}
