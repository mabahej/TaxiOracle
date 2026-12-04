# Taxi Oracle — Rendu final Apache Spark / MLlib / RAPIDS

**Projet de prévision H+1 de l'activité des taxis jaunes de New York**  
**Technologies :** PySpark, Spark MLlib, MLflow, Streamlit et RAPIDS cuML (bonus).

## Les 4 fichiers à ouvrir en premier

| Livrable | Description |
|---|---|
| **`01_TaxiOracle_Spark_Complet.ipynb`** | Notebook principal **chronologique en français**, code Spark/MLlib visible et **26 cellules de code avec sorties enregistrées** : acquisition, nettoyage, agrégations, fenêtres temporelles, modèles, MLflow, évaluation. |
| **`02_TaxiOracle_RAPIDS_Complet.ipynb`** | Un seul notebook RAPIDS : code reproductible pour Colab T4 **et** mesures CPU/GPU historiques avec tableaux et graphiques effectivement enregistrés, présentés comme tels. |
| **`TaxiOracle_Soutenance_15min.pdf`** | Présentation de **16 diapositives**, environ 15 minutes avec démonstration. |
| **`dataset.txt`** | Source officielle du dataset NYC TLC, période, méthode de téléchargement. |

Le dépôt conserve également le **code source** (`train.py`, `download_data.py`, `src/`, `dashboard.py`, etc.), les **résultats CSV/JSON**, les tests, les graphiques et le PowerPoint modifiable dans `presentation/`.

## Résultats effectivement mesurés

| Indicateur | Valeur |
|---|---:|
| Trajets bruts (janvier–juin 2024) | 20 332 093 |
| Trajets valides | 20 255 069 (99,62 %) |
| Zones retenues (sur train uniquement) | 45 |
| Observations zone-heure (zéros inclus) | 196 560 |
| Validation, meilleur Spark MLlib | Random Forest (RMSE 25,43) |
| Test final, juin 2024 | RMSE 26,14 ; MAE 15,98 |
| Qualité du classement Top 10 | Recall@10 82,21 % |
| Gain de RMSE test vs meilleure baseline historique | 27,1 % |
| RAPIDS T4 vs scikit-learn CPU, temps d'entraînement | 6,20× plus rapide (un essai, comparaison distincte) |

Les chiffres sont issus du profil **`quick` réellement exécuté**, pas du profil `full` qui n'a pas été testé. **Le benchmark RAPIDS ne mesure pas une accélération de Spark MLlib.**

## Comment lire les deux notebooks

**Spark :** ouvrir `01_TaxiOracle_Spark_Complet.ipynb` dans VS Code/Jupyter avec le kernel Conda `taxioracle`, depuis **le dossier contenant ce README**. Les sorties sauvegardées permettent de lire le rendu sans réentraînement. Les Parquet bruts ne sont pas joints : si l'on souhaite refaire les transformations, la cellule de téléchargement les récupère depuis la source TLC. Le réentraînement MLlib est **désactivé par défaut** (`REENTRAINER_DEPUIS_LE_NOTEBOOK = False`), pour ne pas déclencher un calcul long à l'ouverture. Pour reproduire les runs MLflow et les prédictions détaillées, exécuter le pipeline d'entraînement.

**RAPIDS :** le code d'installation et d'entraînement CPU/GPU se lance dans **Google Colab avec GPU NVIDIA T4**. Il faut au préalable générer `outputs/TaxiOracle_RAPIDS_Data.zip` avec `export_rapids_data.py` après le pipeline Spark, puis téléverser ce ZIP dans Colab. Les **cinq cellules de résultats historiques réellement exécutées** sont conservées plus bas dans le notebook et utilisent les deux CSV inclus à la racine. Elles peuvent être consultées sans GPU.

## Reproduction du projet sur Windows + Conda

Depuis un terminal dans **ce dossier** :

```powershell
conda create -n taxioracle python=3.12 -y
conda activate taxioracle
conda install -c conda-forge openjdk=17 -y
python -m pip install -r requirements.txt

# Télécharger les 6 fichiers Parquet et les données de référence
python download_data.py --profile quick

# Spark + MLlib + métriques + expérience MLflow
python train.py --profile quick --driver-memory 4g

# Dashboard (nécessite les prédictions créées par train.py)
python -m streamlit run dashboard.py
```

Sur Windows, PySpark peut avoir besoin des outils Hadoop (`winutils.exe`, `hadoop.dll`) correspondant à la version Hadoop utilisée. Si disponibles localement, configurer `HADOOP_HOME` et ajouter son dossier `bin` au `PATH` avant le démarrage du kernel. Ce dépôt ne fournit **pas** ces exécutables.

### MLflow et le dashboard

Après l'entraînement, dans un autre terminal activant `taxioracle` :

```powershell
python check_mlflow.py
.\start_mlflow.ps1
```

Ouvrir `http://127.0.0.1:5001`, puis **Model training → Experiments → TaxiOracle_quick_TLC** (3 runs de validation et 1 run de test). La base `mlflow.db`, les données brutes, les modèles entraînés et les prédictions détaillées sont **exclus** de l'archive pour garder une remise légère. Les résultats mesurés sont néanmoins archivés dans `resultats/` et `rapids/resultats/`.

### RAPIDS sur Colab

```powershell
python export_rapids_data.py --profile quick
```

Ouvrir `02_TaxiOracle_RAPIDS_Complet.ipynb` sur https://colab.research.google.com avec GPU T4 et importer `outputs/TaxiOracle_RAPIDS_Data.zip`.

## Organisation secondaire

- `src/` : configuration, ingénierie Spark, évaluations.
- `train.py` : pipeline d'entraînement complet Spark MLlib et suivi MLflow.
- `dashboard.py` : application Streamlit interactive (exécution locale à partir des sorties réelles).
- `download_data.py`, `export_rapids_data.py` : acquisition et export des données.
- `resultats/` : métriques Spark mesurées ; `rapids/resultats/` et les deux CSV à la racine : mesures CPU/GPU.
- `docs/` : méthode, métriques vérifiées, démonstration, graphiques issus du projet.
- `presentation/` : PowerPoint modifiable et notes orales de la soutenance.
- `tests/` : tests de cohérence du code.

## Périmètre et limites

- L'expérience utilise **Spark en local sur CPU** (`local[*]`), pas un cluster multi-nœuds.
- Prévisions **glissantes H+1**, avec les heures historiques **réellement observées** disponibles avant l'heure cible. Pas de prévision autonome sur 24 heures.
- Les données mesurent des **courses réalisées**, pas la demande passagers non satisfaite.
- Les mesures RAPIDS proviennent d'**une expérience distincte** (scikit-learn CPU / cuML GPU) sur Colab T4 ; l'accélération d'entraînement ne couvre pas toute la chaîne Spark.
- Les cellules RAPIDS Colab fournissent le **code de reproduction**, mais ne sont pas présentées comme nouvellement exécutées dans ce dossier. Les résultats enregistrés dans le notebook proviennent du compte rendu d'origine.

Projet pédagogique. Sources : [NYC TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), [Apache Spark](https://spark.apache.org/), [MLflow](https://mlflow.org/), [RAPIDS](https://rapids.ai/).
