# Étape 1 : exploration des données de l'Assemblée nationale

*Exploration réalisée le 10 décembre 2026, sur les fichiers téléchargés ce jour-là.*

Ce document résume ce que contiennent vraiment les données ouvertes de l'Assemblée nationale, pour savoir ce que le site pourra afficher.

## 1. Les fichiers utilisés

| Contenu | Adresse de téléchargement | Taille |
|---|---|---|
| Agenda (séances et réunions) | https://data.assemblee-nationale.fr/static/openData/repository/17/vp/reunions/Agenda.json.zip | ~9 Mo, 8 728 fichiers |
| Scrutins (votes) | https://data.assemblee-nationale.fr/static/openData/repository/17/loi/scrutins/Scrutins.json.zip | ~32 Mo, 10 395 fichiers |

- Chaque archive .zip contient **un petit fichier JSON par séance ou par vote**.
- Les fichiers sont mis à jour **au moins une fois par jour**. Les dates affichées sur data.assemblee-nationale.fr étaient celles du jour, mais aucune fréquence officielle n'est indiquée.
- ⚠️ Le téléchargement des scrutins s'est coupé une fois en cours de route. Le futur script devra **réessayer automatiquement** et vérifier que l'archive est complète.
- Les pages de data.assemblee-nationale.fr indiquent parfois « XVe législature », alors que les données sont bien celles de la **17e législature**.

## 2. L'agenda : les séances publiques

L'archive mélange plusieurs types de réunions :

| Type | Nombre | Utile pour nous ? |
|---|---|---|
| Séances (`seance_type`) | 1 224 | ✅ Oui |
| Réunions de commission | 7 307 | ❌ Pas en version 1 |
| Autres réunions | 197 | ❌ Non |

Parmi les séances :
- **1 058** ont l'organe `PO838901`. Ce sont les **séances publiques de l'Assemblée** dans l'hémicycle. C'est ce qu'on affichera.
- **166** ont l'organe `PO78718`. Leurs identifiants commencent par `RUSN` au lieu de `RUAN`, ce qui laisse penser qu'il s'agit d'autre chose (peut-être le Sénat). **Ce point est à confirmer.** En attendant, on les écarte.
- Elles vont de **juillet 2024 à janvier 2027**, donc les séances déjà programmées sont incluses.

### Ce qu'on trouve pour chaque séance

| Information | Champ | Remarque |
|---|---|---|
| Identifiant | `uid` (ex. `RUANR5L17S2027IDS31117`) | Sert à relier les votes à la séance |
| Début | `timeStampDebut` | Toujours présent |
| Fin | `timeStampFin` | **Souvent absent** (692 séances sur 1 224) → « information non disponible » |
| État | `cycleDeVie.etat` | `Confirmé` ou `Supprimé` (séance annulée) |
| Numéro et rang dans la journée | `identifiants` | ex. « Deuxième » séance du 2 décembre |
| Compte rendu | `compteRenduRef` | Présent pour les séances passées qui ont eu lieu |
| Ordre du jour | `ODJ.pointsODJ.pointODJ` | Liste des sujets débattus |

### Ce qu'on trouve pour chaque point de l'ordre du jour

| Information | Champ | Remarque |
|---|---|---|
| Intitulé | `objet` | Phrase complète, ex. « Discussion de la proposition de loi visant à… » |
| Type | `typePointODJ` | Discussion, Suite de la discussion, Questions au Gouvernement, Vote solennel… |
| État | `cycleDeVie.etat` | `Confirmé` ou `Supprimé` |
| Dossier législatif | `dossiersLegislatifsRefs.dossierRef` | Présent pour environ 1 point sur 3 |
| Procédure | `procedure` | ex. « procédure d'examen simplifiée » |

### Pièges à gérer dans le script

1. **Les séances et points supprimés.** Plus de la moitié des points sont marqués `Supprimé`, car ils ont été déplacés ou annulés. Il faut les écarter, sinon on afficherait des débats qui n'ont pas eu lieu.
   *Découvert aux étapes 3 et 4 :* 5 séances marquées `Supprimé` ont pourtant un compte rendu et des votes (par exemple celle du 15 janvier 2026 au matin). En réalité, l'Assemblée a **recréé** ces séances : chacune a une jumelle `Confirmé` avec le même compte rendu, mais les votes pointent encore vers l'ancienne. Règle retenue : on écarte la séance supprimée et on **redirige ses votes vers la séance confirmée qui a le même compte rendu**.
2. **La liste des points n'a pas toujours la même forme.** Selon le nombre de points, on reçoit une liste, un élément seul, ou rien du tout (44 séances n'ont aucun point). Le script devra uniformiser.
3. **Les intitulés sont longs.** Ils commencent par « Discussion de… » ou « Suite de la discussion de… ». On pourra les raccourcir à l'affichage, mais sans jamais en changer le sens.

## 3. Les scrutins (votes)

- **10 395 scrutins**, du 8 octobre 2024 au 10 décembre 2026.
- Types : 10 291 scrutins publics ordinaires, 81 scrutins solennels, 23 motions de censure.
- Résultat : 3 419 « adopté », 6 976 « rejeté ».

### Ce qu'on trouve pour chaque vote

| Information | Champ | Exemple |
|---|---|---|
| Numéro | `numero` | 10395 |
| Date | `dateScrutin` | 2026-12-10 |
| Séance où il a eu lieu | `seanceRef` | `RUANR5L17S2027IDS31117`, **toujours présent** ✅ |
| Ce qui est voté | `titre` | « l'ensemble de la proposition de loi visant à conforter la filière cinématographique… » |
| Résultat | `sort.code` | `adopté` / `rejeté` |
| Décompte | `syntheseVote.decompte` | pour 121, contre 0, abstentions 15 |
| Dossier législatif | `objet.dossierLegislatif.dossierRef` | Présent pour 4 569 votes sur 10 395 |
| Type de vote | `typeVote.libelleTypeVote` | scrutin public ordinaire / solennel / motion de censure |

Le fichier contient aussi le vote de chaque député (`ventilationVotes`). On ne s'en servira pas en version 1.

### Point important pour l'affichage

La grande majorité des scrutins portent sur **un amendement ou un article**. Seulement **245 votes** portent sur **l'ensemble d'un texte** (titre commençant par « l'ensemble de… »). Ce sont les votes qui disent si la loi est adoptée ou rejetée par l'Assemblée.

Proposition : pour chaque débat, **mettre en avant le vote sur l'ensemble du texte**, et proposer le détail des autres votes (articles, amendements) dans un second temps, par exemple en cliquant sur « voir tous les votes ».

⚠️ **Limite à expliquer aux citoyens.** Beaucoup de textes sont adoptés **à main levée**, et ces votes ne laissent pas de trace dans ce fichier. Seuls les **scrutins publics** y figurent. Quand aucun vote n'est trouvé pour un débat passé, il faudra donc afficher « information non disponible » et ne pas en conclure qu'il n'y a pas eu de vote.

### Vote par groupe politique (ajouté après l'étape 5)

- Chaque scrutin contient `ventilationVotes.organe.groupes.groupe` : pour chaque groupe, son code (`organeRef`), son nombre de membres et ses voix (pour, contre, abstentions, non-votants).
- Les **noms** des groupes ne sont pas dans ce fichier. On les trouve dans le fichier historique des députés et organes (`AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip`, ~14 Mo, dossier `/organe/`, `codeType` = « GP »). Il donne le nom, le sigle et une couleur officielle. Il contient aussi les groupes disparus, par exemple la première UDR (`PO847173`, de septembre 2024 à septembre 2025).
- ⚠️ Pour 14 scrutins, l'Assemblée a mis le code `PO0` à la place du vrai groupe (par exemple le scrutin n° 501 du 2 décembre 2024). On affiche alors « Répartition par groupe : information non disponible », sans deviner.

## 4. Comment relier les deux

```
Séance (uid) ◄──── seanceRef ──── Scrutin
     │                                │
     └─ point ODJ ─ dossierRef ◄── dossierRef ─┘
```

- Vote → séance : par `seanceRef`. C'est fiable, car le champ est toujours rempli.
- Vote → débat précis dans la séance : par le **dossier législatif** commun (`dossierRef`), quand il est présent des deux côtés.

## 5. Liens vers le site officiel (vérifiés)

| Pour | Adresse | Testée |
|---|---|---|
| Un vote | `https://www.assemblee-nationale.fr/dyn/17/scrutins/{numero}` | ✅ |
| Un dossier législatif | `https://www.assemblee-nationale.fr/dyn/17/dossiers/{dossierRef}` | ✅ |
| Le compte rendu d'une séance | `https://www.assemblee-nationale.fr/dyn/17/comptes-rendus/seance/{compteRenduRef}` | ✅ (redirige vers la bonne page) |
| L'agenda d'une journée, avec ancre sur la séance | `https://www2.assemblee-nationale.fr/agendas/les-agendas/{AAAA-MM-JJ}#odj-OMC_{uid}` | ✅ |

Grâce à ces adresses, chaque séance, débat et vote affiché pourra renvoyer vers sa page officielle, comme le demande le CLAUDE.md.

## 6. Conclusion

Les données permettent de faire tout ce que prévoit la version 1 :
- ✅ le calendrier des séances passées et à venir (date, heure, sujets) ;
- ✅ les résultats des votes publics, reliés à leur séance ;
- ✅ un lien officiel pour chaque élément.

Points à garder en tête pour la suite : écarter les éléments « Supprimé », gérer les heures de fin manquantes, réessayer les téléchargements, et expliquer que les votes à main levée n'apparaissent pas.
