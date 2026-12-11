# Phase A : exploration des données (Sénat et parcours des lois)

*Exploration réalisée le 11 décembre 2026.*

## 1. Ce qui existe ailleurs (pour les phases B et C)

### Sénat (data.senat.fr, licence ouverte Etalab 2.0, mise à jour quotidienne)
- **Dossiers législatifs** (« Dosleg ») : copie de base de données PostgreSQL (`https://data.senat.fr/data/dosleg/dosleg.zip`), plus des extraits CSV.
- **Comptes rendus des séances** : copie PostgreSQL (`https://data.senat.fr/data/debats/debats.zip`), avec dates et adresses des comptes rendus depuis 2003. Texte intégral en XML (`https://data.senat.fr/data/debats/cri.zip`).
- **Non trouvé** dans les données ouvertes : l'**ordre du jour à venir** et les **résultats des scrutins** (par groupe ou non).
- Le site www.senat.fr refuse la lecture automatique de ses pages : l'agenda et les pages de scrutins n'ont pas pu être vérifiés. Contact donné par le Sénat : opendata-tech@senat.fr.

### Conseil des ministres
- **Aucune donnée ouverte structurée trouvée**, ni sur data.gouv.fr ni dans l'open data de la DILA (pas de dossier dédié). info.gouv.fr et Légifrance refusent la lecture automatique.
- Seule source : les **comptes rendus HTML de l'Élysée**, une page par Conseil (adresse du type `https://www.elysee.fr/emmanuel-macron/2026/12/09/compte-rendu-du-conseil-des-ministres-du-9-decembre-2026`). Le texte y est libre, sans lien vers les dossiers législatifs, et aucune licence de réutilisation n'est indiquée.

## 2. Séances du Sénat déjà présentes dans l'agenda de l'Assemblée

- L'organe `PO78718` est le **Sénat** (« Sénat (5ème République) »), lieu « S ».
- 166 séances, du 9 octobre 2024 au 10 décembre 2026 (165 « Confirmé », 1 « Supprimé »). Ce sont uniquement les séances où le Sénat examine un texte suivi par l'Assemblée. **Il n'y a pas de séance à venir.**
- Le point d'ordre du jour est seulement « Discussion », avec un identifiant de dossier législatif. Le **titre du texte vient du fichier des dossiers législatifs**.

## 3. Le fichier des dossiers législatifs de l'Assemblée

- Adresse : `https://data.assemblee-nationale.fr/static/openData/repository/17/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip` (~12 Mo).
- 3 530 dossiers (`json/dossierParlementaire/`) et 8 026 documents (`json/document/`).
- Pour chaque dossier :
  - `titreDossier.titre` : le titre du texte ;
  - `titreDossier.senatChemin` : **le lien vers le dossier sur le site du Sénat** (présent pour 1 039 dossiers) ;
  - `procedureParlementaire.libelle` : le type de texte (projet de loi, proposition de loi, résolution…) ;
  - `actesLegislatifs` : **toutes les étapes du parcours**, sous forme d'arbre.

### Les étapes (codes d'actes) utiles
| Code | Étape | Informations |
|---|---|---|
| `AN1-DEPOT`, `SN1-DEPOT` | Dépôt du texte | date |
| `AN1-PROCACC` | Procédure accélérée engagée par le Gouvernement | date |
| `AN1-DEBATS-SEANCE`, `SN1-DEBATS-SEANCE` | Discussion en séance | date, séance (`reunionRef`) |
| `AN1-DEBATS-DEC`, `SN1-DEBATS-DEC` | **Décision** de l'assemblée | date, résultat (« adopté », « modifié », « rejeté »…), vote |
| `AN2…`, `SN2…`, `ANNLEC…`, `ANLDEF…` | Lectures suivantes | idem |
| `CMP-…` | Commission mixte paritaire | date, « Accord » / « Désaccord » |
| `CC-SAISIE-…`, `CC-CONCLUSION` | Conseil constitutionnel | date, décision (« Conforme »…), **lien vers la décision** |
| `PROM-PUB` | **Promulgation** | date, numéro de loi, Journal officiel, **lien Légifrance** |

- 228 discussions et 223 décisions du Sénat sont reliées à une séance du Sénat (`RUSN…`). On peut donc afficher **le résultat de la séance au Sénat** (adopté, modifié, rejeté), mais **sans décompte des voix**.
- Les liens Légifrance (`http://www.legifrance.gouv.fr/WAspad/UnTexteDeJorf?numjo=…`) et Conseil constitutionnel (`http://www.conseil-constitutionnel.fr/decision/…`) sont dans un ancien format.

## 4. Vérifications faites pendant la réalisation (11 décembre 2026)

- **Liens vérifiés dans un navigateur** :
  - dossier au Sénat (`senatChemin`, passé en `https://`) : fonctionne ;
  - compte rendu d'une journée au Sénat : `https://www.senat.fr/seances/sAAAAMM/sAAAAMMJJ/` (redirige vers la page de la séance ; testé pour octobre 2024, mai 2026 et décembre 2026) ;
  - décision du Conseil constitutionnel (`urlConclusion`, passé en `https://`) : fonctionne ;
  - dossier de la 16e législature avec l'adresse de la 17e (`/dyn/17/dossiers/DLR5L16N…`) : fonctionne.
- **Légifrance** : la vérification automatique est bloquée par une protection anti-robots. Les liens sont affichés tels que donnés par l'Assemblée (passés en `https://`), à vérifier à la main.
- **Horaires du Sénat** : les 166 séances du Sénat sont toutes indiquées à 9 h 00, avec le rang « Unique » : une seule entrée par jour, sans horaire réel. Le site affiche « Horaire : information non disponible ».
- **Décision du Sénat** : un texte débattu sur plusieurs jours n'a de décision que le dernier jour (308 débats sur 442 sans décision ce jour-là). 100 débats du Sénat n'ont pas de dossier : le texte débattu n'est pas connu.
- **Ordre des étapes** : les données ne sont pas toujours dans l'ordre (promulgation avant Conseil constitutionnel) : les étapes sont triées par date.
