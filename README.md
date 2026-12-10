# Calendrier citoyen des débats parlementaires

Un site simple pour suivre le calendrier des séances publiques de l'Assemblée nationale et le résultat des votes, avec le vote de chaque groupe politique.

Toutes les informations viennent des **données ouvertes de l'Assemblée nationale** (https://data.assemblee-nationale.fr). Chaque séance, débat et vote renvoie vers sa page sur le site officiel. Ce site n'est pas un site officiel.

## Comment ça marche

1. `scripts/recuperer_donnees.py` télécharge les fichiers de l'Assemblée dans `donnees_brutes/`.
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
