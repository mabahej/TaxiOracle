# Taxi Oracle — Note méthodologique et bilan expérimental

## Résumé

Nous étudions la faisabilité de la **prévision de la demande réalisée de taxis jaunes à New York à horizon d'une heure**, à la résolution des zones de la NYC Taxi & Limousine Commission (TLC). L'objectif est double : minimiser l'erreur sur les volumes horaires et classer utilement les zones selon leur activité future. Le projet mobilise la préparation de données volumineuses sous Apache Spark, des pipelines MLlib, une comparaison à trois modèles naïfs, une validation chronologique et le suivi d'expériences MLflow. Une application Streamlit propose une exploration cartographique des prédictions sur un jeu de test entièrement futur par rapport aux données de calibration.

## 1. Données et problématique

**Source** : NYC TLC, courses de taxis jaunes (Parquet mensuels) ; chaque ligne représente une course enregistrée. Nous conservons seulement `tpep_pickup_datetime` et `PULocationID` à l'ingestion pour limiter les E/S et éviter les variables indisponibles au moment de la prévision (montant, heure de dépose, temps de trajet). Les dates hors période, dates nulles et identifiants de zones hors `[1,263]` sont écartés. Le taux de rejet et le volume initial sont consignés dans `outputs/summary.json`.

**Cible :** `y(z,t) = nombre de prises en charge enregistrées dans la zone z pendant l'heure t`. La cible est un **compte discret**, non pas un volume garanti de demandes. Les courses jaune taxi ne couvrent ni toutes les plateformes ni la demande non satisfaite.

**Choix de périmètre :** retenir les zones les plus actives **sur train seulement** (top 45 / top 100), afin de rendre les calculs locaux raisonnables. Le modèle n'est donc pas représentatif de toute la ville.

## 2. ETL Spark et panel temporel

1. Lecture répartie des Parquet avec Spark.
2. Sélection des champs, filtrage des dates et lieux invalides.
3. Classement des zones sur les seuls mois train.
4. Agrégation par zone et heure (`groupBy`, `count`).
5. **Complétion de toutes les combinaisons zone×heure** par calendrier horaire et `crossJoin`, puis `leftJoin` ; absence de courses = **0**, pas valeur manquante.
6. Fenêtres Spark (`Window.partitionBy('location_id').orderBy('pickup_hour')`) pour créer des retards et moyennes du passé.

Cette représentation évite l'erreur classique consistant à apprendre seulement sur les heures ayant au moins une course. Les 168 premières heures de chaque zone sont supprimées car le retard hebdomadaire ne serait pas observable.

## 3. Variables prédictives

- **Mémoire courte** : compte H-1 ; compte H-24.
- **Saisonnalité** : compte H-168, moyennes glissantes des 24 et 168 heures qui **excluent explicitement l'heure cible**.
- **Calendrier** : heure cyclique (sin/cos), jour de semaine cyclique, mois, weekend, heures de pointe.
- **Géographie** : identifiant de zone encodé par `StringIndexer` puis `OneHotEncoder`.

Aucune statistique de l'heure cible ni variable issue du futur n'entre dans le vecteur. Les features retards du jeu de test utilisent les volumes précédemment observés, conformément au scénario opérationnel de prévision actualisée heure par heure.

## 4. Protocoles expérimental et anti-fuite

**Quick :** train jan–avr 2024 ; validation mai 2024 ; test juin 2024.

**Full :** train jan–oct 2024 ; validation nov–déc 2024 ; test jan–mars 2025.

Le panel temporel est construit dans l'ordre des heures ; le choix des zones est appris uniquement sur train. Le `StandardScaler` et l'encodage catégoriel sont ajustés dans le `Pipeline` Spark **sur train uniquement**, puis réutilisés tels quels sur val/test. Sélection du modèle par **RMSE validation** (jamais test).

**Baselines :** y(H-1), y(H-24), y(H-168). Ce sont des références difficiles à battre sur des séries fortement périodiques ; leur présence évite de surestimer l'apport du ML.

**Modèles MLlib :** régression linéaire régularisée, forêt aléatoire, gradient-boosted trees. Hyperparamètres constants et publiés dans `train.py`. Pas de revendication de recherche exhaustive de paramètres ; une validation croisée temporelle plus complète constitue une extension.

## 5. Métriques et interprétation

Pour N couples zone–heure :

- `MAE = (1/N) Σ |y - ŷ|` ; lisible en **courses par zone et par heure**.
- `RMSE = sqrt((1/N) Σ (y - ŷ)²)` ; pénalise fortement les pics mal anticipés.
- `WAPE = Σ|y-ŷ| / Σy` ; à interpréter avec les zones à très forte activité.
- `Recall@10` : pour chaque heure, fraction des 10 zones les plus actives retrouvée parmi les 10 zones prédites ; moyenne sur les heures test.
- `DemandCapture@10` : part des courses réellement enregistrées qui se trouvent dans les 10 zones prédites ; moyenne par heure.

L'erreur est évaluée après tronquage des prévisions négatives à zéro, car une quantité de courses ne peut pas être négative. La prévision conserve le statut de **comptage estimé** : ce n'est pas un système d'optimisation de dispatching ni une preuve d'amélioration économique.

## 6. MLflow et reproductibilité

Chaque modèle produit un run MLflow comprenant : profil, intervalle temporel, nombre de zones, valeurs de métriques validation, durée de fit/validation, et identifiant du run. Le modèle choisi est exporté au format PipelineModel Spark ; les métriques test sont enregistrées séparément. Le backend MLflow est une base **SQLite locale**, compatible avec les versions récentes.

## 7. Analyse des résultats enregistrés

1. Lire `outputs/summary.json` : nombres exacts de trajets valides, d'heures-zones et scores.
2. Tester si le meilleur MLlib dépasse les trois baselines en **RMSE test** ; discuter ouvertement si ce n'est pas le cas.
3. Sur Streamlit, comparer matin/soir, semaine/weekend, aéroports et zones centrales sans attribuer de causalité non démontrée.
4. Étudier les plus grandes sous-estimations (fêtes, événements, accidents, météo absente des features), ainsi que la différence entre zones.
5. Comparer temps de préparation Spark et temps d'entraînement ; un benchmark Spark vs Pandas exige **la même tâche et le même matériel**, pas seulement des durées sans contrôle.

## 8. Limites et perspectives

- **Biais de couverture** : activité enregistrée des yellow taxis ≠ demande totale de mobilité.
- **Distribution** : 45 ou 100 zones seulement ; les zones rares ne sont pas modélisées.
- **Facteurs manquants** : météo, événements, travaux, vols, transports en commun.
- **Validation** : une seule fenêtre validation et un seul holdout ; risque de saisonnalité.
- **Heures d'été** : transitions DST non corrigées dans le calendrier local.
- **Prévision à une heure** : ne pas présenter les courbes comme une prédiction multi-jours à partir d'une origine unique.
- **Nombre de taxis nécessaire** : le système prédit des **courses observées**, pas la flotte optimale.

### Références

- NYC TLC Trip Record Data : https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
- NYC TLC zone maps / lookup : https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip
- Apache Spark MLlib Pipelines : https://spark.apache.org/docs/latest/ml-pipeline.html
- MLflow documentation : https://mlflow.org/docs/latest/
