# Comment revenir à la version 1

La version 1 du site (calendrier de l'Assemblée nationale, résultats des votes, vote de chaque groupe politique), mise en ligne le 11 décembre 2026, porte l'étiquette Git **`v1`**. Cette étiquette est enregistrée sur l'ordinateur et sur GitHub : elle ne peut pas être perdue par une modification ultérieure.

Toutes les commandes ci-dessous se tapent dans PowerShell, depuis le dossier du projet.

## Cas 1 : les nouveautés sont encore en cours (branche `phase-a`)

Le site en ligne ne publie que la branche `master`. Tant que `phase-a` n'a pas été fusionnée dans `master`, **le site en ligne est toujours la version 1** : il n'y a rien à restaurer.

Pour revenir à la version 1 sur l'ordinateur :

```powershell
git switch master
```

Pour abandonner définitivement les travaux en cours (à ne faire que si l'on est sûr) :

```powershell
git branch -D phase-a
```

## Cas 2 : simplement regarder la version 1, sans rien changer

```powershell
git switch --detach v1
```

Puis, pour revenir à la version actuelle :

```powershell
git switch master
```

## Cas 3 : remettre la version 1 en ligne après une fusion

Cette méthode remet tous les fichiers exactement comme dans la version 1, **sans effacer l'historique** : les nouveautés restent dans l'historique de Git et pourront être reprises plus tard.

```powershell
git switch master
```
```powershell
git read-tree -u --reset v1
```
```powershell
git commit -m "Retour à la version 1"
```
```powershell
git push
```

Quelques minutes après le `git push`, GitHub republie automatiquement le site dans sa version 1, avec les données du jour.

*Méthode testée le 11 décembre 2026 sur une copie du projet : après restauration, les fichiers étaient strictement identiques à la version 1.*

## Les étiquettes de version

Chaque grande version du site porte une étiquette :

| Étiquette | Version |
|---|---|
| `v1` | Assemblée nationale seule (calendrier, votes, votes par groupe) |
| `v2` | Assemblée nationale et Sénat complet (séances, ordre du jour, scrutins du Sénat, parcours des textes) |
| `v3` | Assemblée nationale, Sénat et Conseil des ministres |
| `v4` | Avec en plus une page par texte de loi (parcours, votes, journées de débat) |
| `v5` | Avec en plus la page « Tous les textes » (recherche par mot) et les onglets Calendrier / Tous les textes |
| `v6` | Avec en plus l'onglet « Députés » : recherche d'un député et ses votes, scrutin par scrutin |
| `v7` | Avec en plus une page par vote de l'Assemblée montrant le vote de chaque député, reliée au calendrier, aux textes et aux députés |

Pour revenir à une version, on utilise la même méthode que pour la version 1 (cas 3), en remplaçant `v1` par l'étiquette voulue, par exemple :

```powershell
git read-tree -u --reset v2
```

*Les étiquettes ont été renumérotées le 11 décembre 2026 : une étiquette par grande version.*
