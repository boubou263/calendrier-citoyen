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

## Revenir à la version 2

La version 2 (Assemblée nationale, séances du Sénat publiées par l'Assemblée, parcours des textes), en ligne jusqu'au 11 décembre 2026, porte l'étiquette **`v2`**. On y revient de la même façon que pour la version 1, en remplaçant `v1` par `v2` dans les commandes du cas 3 :

```powershell
git read-tree -u --reset v2
```

## Revenir à la version 3

La version 3 (Assemblée nationale et Sénat, sans le Conseil des ministres), en ligne jusqu'au 11 décembre 2026, porte l'étiquette **`v3`**. Même méthode, avec `v3` :

```powershell
git read-tree -u --reset v3
```
