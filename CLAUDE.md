# Calendrier citoyen des débats parlementaires

## Objectif
Permettre à tout citoyen de suivre simplement le calendrier des débats parlementaires, pour savoir quand une décision se prend et comprendre ce qui a été voté.

## Public visé
Citoyens non spécialistes. Le site doit être clair, lisible et accessible sans connaissance préalable du fonctionnement du Parlement. Langue : français.

## Périmètre actuel (version 1)
- Source unique : l'Assemblée nationale.
- Afficher sous forme de calendrier l'ordre du jour des séances (dates, horaires, textes débattus).
- Pour chaque débat passé, indiquer simplement ce qui a été voté et le résultat, quand l'information est disponible.
- Site de consultation uniquement : pas de compte, pas de saisie utilisateur.

## Sources de données
- Open data de l'Assemblée nationale : https://data.assemblee-nationale.fr
- Toujours citer la source et la date de mise à jour des données sur le site.
- Chaque information affichée (séance, débat, texte, vote) doit comporter un lien cliquable vers la page correspondante sur le site officiel d'où elle provient (Assemblée nationale, et plus tard Sénat, Légifrance, etc.), pour que le citoyen puisse vérifier et approfondir.
- Utiliser uniquement des liens vers des sites officiels, ouverts dans un nouvel onglet.
- Ne jamais inventer ou compléter des données manquantes : afficher plutôt « information non disponible ».

## Choix techniques
- Site statique simple, hébergeable gratuitement (par exemple GitHub Pages ou Netlify), sans serveur à maintenir.
- Les données sont récupérées par un script séparé, puis enregistrées dans des fichiers que le site lit.
- Garder le code simple, bien commenté et découpé en petits modules, pour faciliter les évolutions.
- Séparer clairement : récupération des données / transformation / affichage.
- Penser à l'affichage sur mobile.

## Pistes possibles pour plus tard (sans engagement)
- Ajouter le Sénat, pour suivre tout le parcours d'une loi.
- Ajouter le Conseil des ministres, pour voir l'origine des projets de loi.
- Filtres par thème (santé, économie, environnement…).
- Alertes pour prévenir d'un débat à venir.

Organiser le code pour que ces ajouts restent faciles, sans les développer maintenant.

## Façon de travailler
- Toujours proposer un plan avant de coder une nouvelle fonctionnalité.
- Avancer par petites étapes testables.
- Expliquer les choix en termes simples : le porteur du projet débute.
- À la fin de chaque étape, une fois celle-ci testée, faire une sauvegarde Git (un commit) avec un message clair en français décrivant ce qui a été fait. Ne jamais faire de commit d'une étape non terminée ou qui ne fonctionne pas.
