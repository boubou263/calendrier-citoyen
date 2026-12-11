/*
  Petits outils communs aux pages « Députés » et « Député ».
*/

import { creer, NON_DISPONIBLE } from "./outils.js";

/** « Mme Bénédicte Auzanot » */
export function nomComplet(depute) {
  return [depute.civilite, depute.prenom, depute.nom].filter(Boolean).join(" ");
}

/** « Vaucluse (84) · 2e circonscription » */
export function circonscription(depute) {
  if (!depute.departement) return `Circonscription : ${NON_DISPONIBLE}`;
  const lieu = depute.num_departement ? `${depute.departement} (${depute.num_departement})` : depute.departement;
  if (!depute.circonscription) return lieu;
  const numero = Number(depute.circonscription);
  return `${lieu} · ${numero === 1 ? "1re" : `${numero}e`} circonscription`;
}

/** « députée » ou « député », selon la civilité donnée par l'Assemblée. */
export function motDepute(depute) {
  return depute.civilite === "Mme" ? "députée" : "député";
}

/** Pastille de couleur + sigle + nom du groupe (ou « information non disponible »). */
export function blocGroupe(code, groupes) {
  const groupe = groupes[code];
  if (!groupe) return creer("span", { texte: `Groupe : ${NON_DISPONIBLE}` });
  const pastille = creer("span", { classe: "pastille-groupe", attributs: { "aria-hidden": "true" } });
  if (groupe.couleur) pastille.style.background = groupe.couleur;
  return creer("span", { classe: "groupe-depute" }, [
    pastille,
    creer("strong", { texte: groupe.sigle || "" }),
    creer("span", { texte: groupe.nom && groupe.nom !== groupe.sigle ? ` ${groupe.nom}` : "" }),
  ]);
}

/** « Sécurité  SOCIALE » → « securite sociale » : pour comparer sans accents ni majuscules. */
export function simplifier(texte) {
  return (texte || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}
