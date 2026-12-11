# Phase B : ce que publie le site du Sénat (exploration)

*Recherche faite le 11 décembre 2026, dans un navigateur et par un petit script. Une question a aussi été envoyée par mail à opendata-tech@senat.fr le même jour.*

## Résumé

- **data.senat.fr ne contient ni l'ordre du jour ni les scrutins.** Seules les bases Sénateurs, Dosleg, Ameli, Questions, Comptes rendus, Dispositifs des textes et Dotation d'action parlementaire y sont publiées.
- **Ces deux informations existent sur www.senat.fr**, sous forme de pages web bien structurées, avec des adresses régulières.
- Le fichier `robots.txt` du Sénat **autorise** la lecture de ces pages : seuls `/recherche/`, `/basile/`, `/cgi-bin/` et quelques pages isolées sont interdits.
- **Un script peut lire ces pages** : un test en Python, avec un nom de programme honnête, a reçu la réponse 200 pour les deux pages. Il reste à vérifier que c'est aussi le cas depuis les serveurs de GitHub.
- Aucune licence de réutilisation n'est indiquée sur ces pages, contrairement à data.senat.fr (Licence ouverte). C'est la question posée par mail.

## Ordre du jour : `https://www.senat.fr/ordre-du-jour/ordre-du-jour.html`

- Il contient les **séances à venir**, sur environ 6 semaines : le 11 décembre 2026, la page allait jusqu'au 22 janvier 2027. Il indique aussi les périodes de suspension et la date de mise à jour de la page.
- Il y a un bloc par jour (`div.accordion-item`), dont le titre a un identifiant de la forme `mardi_15_decembre_2026`.
- Dans chaque jour, il y a une ligne par horaire (`li.timeline-item`) :
  - l'horaire est dans `h3.timeline-title`, par exemple « À 9 h 30 » ;
  - le contenu est dans `div.timeline-body` : le texte inscrit, avec un lien vers son dossier (`https://www.senat.fr/dossier-legislatif/ppl26-032.html`), ou les questions orales, les débats, etc.
- La page propose aussi des PDF : ordre du jour des prochaines séances, calendrier de la session, textes que le Gouvernement prévoit d'inscrire.
- **Limite** : seules les séances à venir y figurent. Le passé est déjà couvert par les comptes rendus.

## Scrutins publics

- Une liste par session : `https://www.senat.fr/scrutin-public/scr2026.html`, pour la session 2026-2027. Les listes existent depuis 2006.
- Une page par scrutin : `https://www.senat.fr/scrutin-public/2026/scr2026-258.html`. On y trouve :
  - la date de la séance, l'objet (par exemple « sur l'ensemble de la proposition de loi… ») et le résultat (« Rejeté », « Adopté ») ;
  - le nombre de votants, de suffrages exprimés, de voix pour, contre et d'abstentions, et le nombre de sénateurs qui n'ont pas pris part au vote ;
  - **l'analyse par groupe politique** : nom du groupe, nombre de membres, puis pour, contre, abstentions et non-participants ;
  - un lien vers le dossier législatif sur senat.fr.
- Il y a eu 260 scrutins depuis octobre 2026. Une fois publié, un scrutin ne change plus : il suffit de télécharger chaque page une seule fois et de la garder.

## Correspondance avec les données de l'Assemblée

- Un dossier du Sénat est identifié par son adresse (`/dossier-legislatif/ppl25-284.html`). Les dossiers de l'Assemblée donnent la même adresse (`senatChemin`) pour les textes examinés par les deux assemblées. On peut donc relier un scrutin du Sénat au parcours d'un texte sans rien deviner.
