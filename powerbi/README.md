# Tableau de bord Power BI

Quatre pages : Campagne, Contrôles, Pays, Écarts F-H. Les données viennent de `sorties/powerbi/`, écrit par `python pipeline.py`.

| | |
|---|---|
| ![Page Campagne](../docs/images/power_bi_campagne.png) | ![Page Contrôles](../docs/images/power_bi_controles.png) |
| ![Page Pays](../docs/images/power_bi_pays.png) | ![Page Écarts F-H](../docs/images/power_bi_ecarts_fh.png) |

## Ouvrir

1. Lancer `python pipeline.py` à la racine du projet.
2. Ouvrir `RevueRemuneration.pbip` avec Power BI Desktop.
3. Accueil > Transformer les données > Modifier les paramètres : mettre dans `DossierExports` le chemin complet du dossier `sorties\powerbi`, sans barre à la fin.
4. Actualiser.

## Modèle

Un schéma en étoile :

```
dim_pays  ──<  fait_salaries  >──  dim_poste        une ligne par salarié à charger
    └─────<  fait_anomalies                         une ligne par anomalie
augmentation_testee                                 sans relation : la valeur choisie sur la page Pays
```

Les pourcentages sont des mesures (total divisé par total), jamais une moyenne de pourcentages : une moyenne donnerait le même poids à une équipe de 5 personnes qu'à une équipe de 12.

| Mesure | Ce qu'elle fait |
|---|---|
| Consommation du budget | augmentations proposées / budget, pour ce qui est affiché |
| Managers au-dessus du budget | parcourt les managers un par un et compte ceux qui dépassent 100 % |
| Effet du change | pour chaque pays, masse salariale au taux de la campagne moins la même au taux de l'an dernier |
| Équivalent local | augmentation à donner dans chaque pays pour le même gain réel qu'en France |
| Écart avec les propositions | (salaire moyen des hommes - celui des femmes) / celui des hommes, vide sous 3 femmes ou 3 hommes |
| Coût pour repasser sous 5 % | recalcule l'écart pays par pays et poste par poste, puis additionne |

L'écart femmes-hommes n'est affiché que par pays, grade et métier. Un écart global mélangerait des postes différents.

---

# Power BI dashboard

Four pages: Campagne (budget tracking), Contrôles (data checks), Pays (country comparison), Écarts F-H (gender pay gap). Data comes from `sorties/powerbi/`, written by `python pipeline.py`.

To open it: run `python pipeline.py`, open `RevueRemuneration.pbip` in Power BI Desktop, set the `DossierExports` parameter to the full path of `sorties\powerbi` (Home > Transform data > Edit parameters), then refresh.

The model is a star schema: two fact tables (employees ready to upload, issues found) and two dimensions (country, job). Percentages are measures (total over total), never an average of percentages.
