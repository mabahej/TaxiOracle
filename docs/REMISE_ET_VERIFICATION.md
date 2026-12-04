# Remise finale — vérification et reproductibilité

## Quatre fichiers de premier niveau

1. `01_TaxiOracle_Spark_Complet.ipynb` : **67 cellules**, 26 de code déjà exécutées dans le fichier fourni par l'étudiante, aucune erreur sauvegardée ; **l'entraînement MLlib n'a pas été relancé dans le notebook**, les métriques du test sont les résultats archivés de la première expérience.
2. `02_TaxiOracle_RAPIDS_Complet.ipynb` : reproduction Colab GPU **non exécutée dans cette remise** + résultats d'une exécution réelle antérieure sauvegardés (5 cellules exécutées avec tableaux/graphiques) et deux CSV à la racine.
3. `TaxiOracle_Soutenance_15min.pdf` : 16 diapositives, support de soutenance.
4. `dataset.txt` : lien vers données officielles TLC.

## Ce qui est inclus à titre complémentaire

Scripts PySpark/Python, modules `src/`, sources des graphiques, notes orales, PowerPoint modifiable, tests et petits résultats CSV/JSON. Les données TLC brutes, les modèles entraînés, les prédictions détaillées, le ZIP exporté pour Colab et la base locale `mlflow.db` ne sont pas fournis dans cette archive ; ces éléments se régénèrent avec les scripts du dépôt.

## Contrôles possibles

```powershell
python -m unittest discover -s tests -v
```

Les tests nécessitent les dépendances Python déclarées dans `requirements.txt` ; le notebook Spark nécessite en plus les Parquet officiels et un environnement Java/Hadoop compatible, tandis que le notebook RAPIDS de reproduction nécessite Colab GPU.

## Rigueur méthodologique

- Aucune expérimentation `full` revendiquée.
- Aucun gain RAPIDS attribué à Spark.
- Pas de métriques calculées sur le test pour sélectionner le meilleur modèle.
- Les tableaux et graphiques d'exécution archivés sont distingués des nouvelles exécutions.
