# Exploration : le Conseil des ministres (phase C)

*Exploration faite le 11 décembre 2026.*

## Source retenue : le site de l'Élysée

- Chaque Conseil des ministres a une page de compte rendu sur www.elysee.fr, par exemple :
  `https://www.elysee.fr/emmanuel-macron/2026/12/09/compte-rendu-du-conseil-des-ministres-du-9-decembre-2026`
- **Licence** : les mentions légales (`/informations-legales-editoriales`) indiquent que, sauf mention contraire, « les contenus de ce site sont proposés sous licence ouverte ». Les photos et vidéos sont exclues, mais on n'en utilise pas.
- **robots.txt** : seule la recherche (`/recherche`) est interdite aux programmes. Les pages de compte rendu sont autorisées.
- **Accès par script** : testé depuis l'ordinateur, réponse en moins d'une seconde (code 200, ou 404 pour une page qui n'existe pas).

## Contenu d'une page de compte rendu

- La date, dans les métadonnées de la page (`"datePublished": "2026-12-09"`).
- Un **sommaire**, rangé par rubrique (`<h2>`) : PROJET(S) DE LOI, ORDONNANCE(S), DÉCRET(S), COMMUNICATION, MESURES D'ORDRE INDIVIDUEL. Sous chaque rubrique, la liste des sujets (`<li>`), écrits avec majuscules et accents normaux.
- Le texte complet de chaque sujet (titres en majuscules, sans accents), et un PDF.

## Le problème : retrouver la liste des comptes rendus

- Le site n'a ni fichier de données, ni flux RSS, ni plan du site lisible (le plan du site renvoie une erreur 403).
- La liste filtrée « Conseil des ministres » de la page des actualités passe par un service de recherche externe (Algolia), appelé par le navigateur. On ne l'utilise pas : ce n'est pas une adresse prévue pour la réutilisation, et elle peut changer à tout moment.
- Cette liste filtrée ne remonte qu'à **décembre 2025** (37 comptes rendus) : les comptes rendus plus anciens ne portent pas l'étiquette « Conseil des ministres ».
- La page `/toutes-les-actualites`, lisible par un script, montre les 30 dernières publications de l'Élysée. Un nouveau compte rendu y reste plusieurs jours : la mise à jour quotidienne peut donc le repérer.
- **Deviner l'adresse ne marche pas assez bien.** Les adresses varient : avec ou sans jour de la semaine (`du-mercredi-22-juillet-2026`), « 1er » ou « 1 », et parfois une date d'adresse différente de la date du Conseil (`2025/12/18/…-du-17-decembre-2025`). Essai sur les mercredis de juillet 2024 à novembre 2025 : 25 comptes rendus trouvés, 50 mercredis sans résultat, dont tout l'automne 2024 alors que des Conseils ont bien eu lieu.

## Autres sources regardées

- **info.gouv.fr** (site du Gouvernement, licence Etalab) : la page « Comptes rendus du Conseil des ministres » n'affiche aucun résultat, et son flux RSS ne contient aucun compte rendu.
- **vie-publique.fr** : site en maintenance au moment de l'exploration.

## Relier aux textes du Parlement

Un compte rendu nomme un projet de loi par son titre, sans numéro ni identifiant commun avec l'Assemblée. On ne le relie donc pas à un dossier législatif : ce serait deviner.
