# Exploration : comment a voté mon député

*Exploration faite le 11 décembre 2026, sur les fichiers déjà téléchargés.*

## Les données existent déjà

Aucun nouveau téléchargement n'est nécessaire.

- **Votes de chaque député** (`scrutins.zip`) : chaque scrutin donne, groupe par groupe, la liste nominative des députés qui ont voté **pour**, **contre**, qui se sont **abstenus**, ou qui sont **non-votants** (avec une raison, par ex. `PSE` = président de séance). Chaque nom est un identifiant (`acteurRef`, ex. `PA796118`), avec l'indication d'un vote **par délégation** (un député vote pour un collègue absent qui lui a confié son vote).
  - 10 418 scrutins, 1,5 million de positions de vote, dont 230 000 par délégation.
  - Un député absent n'est pas cité : la liste ne contient que les députés qui ont pris part au vote (et les non-votants). Le site affichera « pas de vote enregistré », sans en dire plus.
- **Mises au point** : après certains scrutins, des députés font savoir qu'ils voulaient voter autrement. L'Assemblée les publie à part (`miseAuPoint`) ; elles ne changent pas le résultat.
- **Députés** (`organes.zip`, dossier `acteur`) : civilité, prénom, nom, et pour chaque mandat de député : département, numéro de circonscription, dates de début et de fin.
  - 658 députés ont siégé pendant la 17e législature, dont 574 sont en fonction (les autres ont été remplacés : démission, nomination au Gouvernement, décès…).
  - 107 départements et collectivités.

## Poids des données

- Un député vote en moyenne dans environ 2 200 scrutins (jusqu'à 10 418). Une liste « numéro du scrutin + position » pèse de 25 à 125 Ko par député : chaque fichier est chargé seulement quand on ouvre la page de ce député.
- Les titres des scrutins ne sont pas répétés dans chaque fichier : ils sont déjà dans les fichiers par mois du calendrier.

## Liens officiels

- Fiche d'un député : `https://www.assemblee-nationale.fr/dyn/deputes/PA796118` (vérifié : « Mme Bénédicte Auzanot - Vaucluse (2e circonscription) »).
- Détail d'un scrutin : lien déjà utilisé par le site (`/dyn/17/scrutins/<numéro>`), qui donne aussi la liste nominative.
- Il n'existe pas de page officielle « tous les votes d'un député » à une adresse stable (`/dyn/deputes/<id>/votes` renvoie une erreur 404).
- On n'affiche pas de photo : les photos des députés ne sont pas dans les données ouvertes.

## Réalisation

- `scripts/transformation/deputes.py` produit :
  - `deputes.json` : les 658 députés (574 en fonction), avec circonscription et groupe ;
  - `deputes/<identifiant>.json` : un député et tous ses votes, par mois (de 2 à 135 Ko) ;
  - `scrutins/<AAAA-MM>.json` : titre, date et résultat des scrutins du mois, chargés à l'ouverture d'un mois ;
  - `scrutins-principaux.json` : les 280 votes sur un texte entier et motions de censure.
- Contrôle : pour chaque scrutin, la liste nominative donne exactement le même nombre de pour, contre et abstentions que le décompte officiel (0 écart).
- Vérifié sur assemblee-nationale.fr : scrutin 10227 (Mme Auzanot : abstention), scrutin 10382 (Mme Auzanot : pour ; M. Guedj : pour, avec une mise au point « s'abstenir »).
- Pas de taux de présence : une absence à un scrutin ne dit pas pourquoi le député était absent.

## Page d'un vote (vote de chaque député)

- `votes/<numéro>.json` : pour chaque scrutin de l'Assemblée, les députés groupe par groupe et position par position, les votes par délégation et les mises au point (10 418 fichiers, de 4 à 7 Ko).
- Page `scrutin.html?n=<numéro>`, avec un lien « Vote de chaque député » depuis le calendrier, la page d'un texte et la page d'un député. Pas de lien pour les votes du Sénat : leur liste nom par nom n'est pas lue.
- Vérifié sur assemblee-nationale.fr, groupe par groupe et position par position (nombre de noms et longueur totale des noms identiques) : scrutins 10382 et 10227.
