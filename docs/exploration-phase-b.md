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

## Réalisation (11 décembre 2026)

- **Encodage** : les pages sont en UTF-8. Les pages de scrutin écrivent pourtant les accents en code HTML (`R&eacute;sultat`). Le repère de contrôle d'une page de scrutin est donc « Analyse par groupes », un texte sans accent.
- **Liens de la liste des scrutins** : ils sont relatifs (`2026/scr2026-260.html`).
- **Fichier JSON du scrutin** : chaque page cite `scr2026-258.json`. Ce fichier ne donne que le vote de chaque sénateur (matricule, vote, siège), sans les totaux par groupe. On garde donc la page HTML, qui affiche les chiffres tels que publiés par le Sénat.
- **Contrôle des groupes** : la somme des voix des groupes doit être égale aux totaux du scrutin. Sinon, la répartition par groupe est affichée « information non disponible ».
- **Vitesse** : le site du Sénat répond en quelques secondes par page, soit environ 10 scrutins par minute avec la pause d'une seconde. Le premier téléchargement de la législature prend donc environ 2 heures. Ensuite, seuls les nouveaux scrutins sont téléchargés.
- **Textes inconnus de l'Assemblée** : pour un texte que l'Assemblée n'a pas examiné, son nom est repris de l'objet du vote, tel que le Sénat l'écrit (« … de la proposition de loi visant à … »).
- **Vérifications** :
  - les scrutins n° 1 (10 octobre 2024), n° 120 (1er décembre 2024), n° 258 et n° 260 (10 décembre 2026) ont été comparés à leur page sur le site du Sénat : les chiffres et les groupes sont identiques ;
  - l'ordre du jour des 14 et 15 décembre 2026 a aussi été comparé à la page du Sénat : les horaires, les textes et les liens sont identiques.
