# Démonstration Taxi Oracle — soutenance de 15 minutes

**Présentation :** `../TaxiOracle_Soutenance_15min.pdf` (16 diapositives). Notes orales dans `../presentation/Script_Oral_15min.md`.

## Répartition conseillée

- **0–2 min :** problématique, données et contexte de New York.
- **2–6 min :** pipeline Spark : lecture Parquet, nettoyage, zone×heure, lag/Window, séparation chronologique.
- **6–9 min :** trois baselines, trois modèles MLlib, MLflow et choix de Random Forest sur validation.
- **9–11 min :** résultats du test juin 2024, Top 10, limites méthodologiques.
- **11–13 min :** benchmark RAPIDS Colab T4 distinct de Spark ; vitesse/qualité.
- **13–15 min :** démonstration locale (Streamlit puis MLflow), conclusion.

## Démonstration, si les artefacts locaux sont disponibles

1. Dans le répertoire du projet sur le PC d'entraînement : `python -m streamlit run dashboard.py` ; choisir une heure de juin et montrer réel/prédit et Top 10.
2. Dans MLflow (`http://127.0.0.1:5001`) : **Model training → Experiments → TaxiOracle_quick_TLC** ; comparer les runs LinearRegression, RandomForest, GBT (validation RMSE 26,45 / 25,43 / 26,51). Séparer le run de test final (RMSE 26,14).
3. Montrer les tableaux et graphiques RAPIDS dans `02_TaxiOracle_RAPIDS_Complet.ipynb` : 11,21 s CPU vs 1,81 s GPU, avec RMSE test 26,30 vs 26,71.

**Plan de secours :** en l'absence de `outputs/` et de la base `mlflow.db`, montrer les graphiques dans `docs/assets/`, les CSV de `resultats/`, les sorties sauvegardées des notebooks et les diapositives 9–13. Ne pas annoncer une démonstration Streamlit fonctionnelle à partir de cette archive légère sans avoir régénéré les prédictions.
