# Calendrier citoyen des débats parlementaires

Un site simple pour suivre le calendrier des séances publiques de l'Assemblée nationale et du Sénat, les Conseils des ministres, le parcours des textes de loi et le résultat des votes, avec le vote de chaque groupe politique.

Sources :
- les **données ouvertes de l'Assemblée nationale** (https://data.assemblee-nationale.fr) ;
- les **pages publiques du site du Sénat** (https://www.senat.fr) : ordre du jour et scrutins publics, qui ne sont pas publiés dans les données ouvertes du Sénat ;
- les **comptes rendus du Conseil des ministres** publiés sur le site de l'Élysée (https://www.elysee.fr), depuis décembre 2025.

Chaque séance, débat et vote renvoie vers sa page sur le site officiel d'origine. Ce site n'est pas un site officiel.

## Comment ça marche

1. `scripts/recuperer_donnees.py` télécharge les fichiers de l'Assemblée et les pages du Sénat et de l'Élysée dans `donnees_brutes/` (la première fois, environ 30 minutes pour les scrutins du Sénat ; ensuite, seuls les nouveaux scrutins).
2. `scripts/transformer_donnees.py` les transforme en petits fichiers JSON dans `site/donnees/`.
3. `site/` est un site statique (HTML, CSS, JavaScript) qui lit ces fichiers.

En ligne, ces étapes sont lancées chaque jour par GitHub Actions (`.github/workflows/publier-site.yml`), qui publie ensuite le site sur GitHub Pages.

## Lancer le site sur son ordinateur

Il faut Python 3. Sous Windows, double-cliquez sur `mettre-a-jour-et-lancer.bat`. Sinon :

```
python scripts/recuperer_donnees.py
python scripts/transformer_donnees.py
python -m http.server 8000 --directory site
```

Puis ouvrez http://localhost:8000.
