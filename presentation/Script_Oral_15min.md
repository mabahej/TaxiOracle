# Taxi Oracle — Script oral de soutenance (15 minutes)

## Diapositive 01 — 25 s

Bonjour, je vais vous présenter Taxi Oracle, mon projet Big Data réalisé avec Apache Spark. Mon objectif n'était pas seulement de décrire les trajets des taxis jaunes à New York, mais d'anticiper l'activité pour l'heure suivante, dans chaque zone. Je présenterai les données, le traitement Spark, la comparaison des modèles, les résultats et enfin une courte démonstration de Streamlit et de MLflow.

## Diapositive 02 — 45 s

La question de départ est la suivante : peut-on prévoir le nombre de prises en charge, zone par zone, une heure avant qu'elles se produisent ? Je pars des courses effectivement enregistrées, je construis un modèle de régression, puis je classe les quartiers selon leur activité prévue. Cela peut aider à prioriser des zones, mais je reste prudent : une prise en charge enregistrée ne représente pas nécessairement toute la demande, notamment les personnes qui n'ont pas trouvé de taxi.

## Diapositive 03 — 55 s

J'ai téléchargé les six fichiers Parquet mensuels officiels de la NYC TLC, de janvier à juin 2024. Cela représente exactement 20 332 093 trajets. J'ai utilisé les DataFrames Spark pour contrôler les dates et les identifiants de zones, puis conserver 20 255 069 trajets valides, soit 99,62 %. J'ai retenu 45 zones parmi les plus actives, choisies à partir de la période d'entraînement uniquement. Le résultat est une grille de 196 560 couples zone–heure, y compris les heures sans course.

## Diapositive 04 — 1 min 00

Le projet est un pipeline complet, pas seulement un notebook de prédiction. J'ai d'abord acquis les fichiers Parquet, puis filtré les trajets avec Spark. Ensuite, j'ai agrégé les courses par zone et par heure, créé les variables historiques avec les fenêtres Spark, et comparé des modèles Spark MLlib suivis dans MLflow. Enfin, j'ai construit un dashboard Streamlit pour interpréter les résultats. Le dépôt possède des scripts Python pour la reproductibilité, et deux notebooks qui présentent la démarche : un pour Spark et un pour RAPIDS.

## Diapositive 05 — 55 s

Pour entraîner un modèle temporel, il fallait transformer une table de trajets individuels en une table où chaque ligne représente une zone et une heure. Avec Spark, j'ai fait un groupBy de la zone de départ et de l'heure pour compter les prises en charge. Ensuite, j'ai généré toutes les combinaisons zone–heure et effectué une jointure pour compléter les absences par zéro. C'est important : l'absence de trajet doit être représentée par zéro, et non par une ligne manquante. Les petites lignes affichées ici sont un schéma explicatif, pas un extrait du dataset.

## Diapositive 06 — 1 min 05

Le cœur de la prévision repose sur les variables historiques. J'ai utilisé les fonctions Window de Spark pour calculer des décalages d'une heure, de 24 heures et de 168 heures, c'est-à-dire la même heure la semaine précédente. J'ai ajouté des moyennes des 24 et 168 heures passées, ainsi que l'heure du jour et le jour de semaine. Pour prédire l'activité de l'heure H, aucune variable ne doit inclure la cible de H : c'est ce qui évite la fuite d'information et rend l'évaluation crédible.

## Diapositive 07 — 55 s

J'ai séparé les données dans l'ordre du temps. Les modèles apprennent sur janvier à avril, je compare les variantes et choisis le gagnant sur mai, puis je réserve juin pour le test final. Après initialisation des variables historiques, cela donne 123 120 observations d'entraînement, 33 480 de validation et 32 400 de test. L'important est que juin ne serve jamais à choisir le modèle. Ce protocole est plus réaliste pour une série temporelle qu'une séparation aléatoire.

## Diapositive 08 — 55 s

Avant de présenter les modèles avancés, j'ai calculé trois références : reproduire la dernière heure, la même heure de la veille ou de la semaine passée. Puis j'ai entraîné trois modèles avec Spark MLlib : la régression linéaire, Random Forest et Gradient Boosted Trees. Le pipeline MLlib intègre l'indexation des zones, l'encodage, l'assemblage et le scaling des variables. Je compare les modèles sur la même période de validation et j'utilise la RMSE pour prendre ma décision.

## Diapositive 09 — 1 min 05

Voici la comparaison sur le mois de mai. Random Forest obtient une RMSE de 25,43, contre 26,45 pour la régression linéaire et 26,51 pour Gradient Boosted Trees. Il obtient également un Recall@10 de 83,31 %. Je l'ai donc sélectionné sur la validation, avant d'ouvrir le jeu de test de juin. Je veux souligner ce point, parce que choisir le modèle sur le test reviendrait à rendre les résultats artificiellement optimistes. MLflow a conservé les métriques et les paramètres de ces trois expériences.

## Diapositive 10 — 1 min 05

Sur le jeu de test de juin, Random Forest obtient une RMSE de 26,14 prises en charge par zone–heure et une MAE de 15,98. Le WAPE est de 15,82 %. Pour les zones prioritaires, le Recall@10 est de 82,21 % : la majorité des dix zones réellement les plus actives sont retrouvées par le classement prédit. La meilleure baseline historique, la même heure une semaine avant, avait une RMSE de 35,85. L'amélioration est donc de 27,1 % de RMSE. Le DemandCapture@10 du modèle est aussi de 46,88 %, un complément au classement.

## Diapositive 11 — 55 s

Pour rendre les sorties exploitables, j'ai créé un dashboard Streamlit. On peut sélectionner une heure de juin et comparer les volumes réellement observés et prédits par zone. Cet exemple est une courbe réelle du projet pour la zone Upper East Side South : le modèle reproduit la dynamique quotidienne mais ne tombe pas exactement sur chaque pic. J'ai également prévu des graphiques d'erreurs et un classement Top 10 des zones les plus actives. L'objectif est de donner un outil de lecture, pas seulement une métrique globale.

## Diapositive 12 — 45 s

J'ai utilisé MLflow pour enregistrer les essais de modèles, leurs paramètres et leurs métriques. Dans l'expérience TaxiOracle_quick_TLC, quatre runs ont été conservés : trois sur la validation, puis un run final sur le test. Pendant la démonstration, je peux sélectionner les trois runs de validation et montrer pourquoi Random Forest a été choisi. Je fais attention à ne pas comparer sans précision le score du test avec les scores de validation, car les périodes sont différentes.

## Diapositive 13 — 1 min 05

J'ai ajouté un bonus d'accélération GPU avec RAPIDS sur Google Colab T4. J'ai exporté les caractéristiques produites par Spark, puis comparé une Random Forest scikit-learn sur CPU et une Random Forest cuML sur GPU. Sur cette exécution, l'entraînement passe de 11,21 secondes à 1,81 seconde, soit un facteur 6,20. Sur le test, la RMSE est de 26,30 en CPU et 26,71 en GPU : le GPU gagne ici en vitesse, mais pas en précision. Les deux bibliothèques n'implémentent pas forcément les arbres de manière identique, et je ne prétends pas avoir accéléré directement Spark MLlib.

## Diapositive 14 — 55 s

Il est important de préciser les limites. Premièrement, la cible correspond aux prises en charge enregistrées, pas à une demande totale que l'on pourrait mesurer directement. Deuxièmement, l'expérience est une prévision glissante à une heure : à chaque heure, je suppose disposer de l'historique réel récent. Troisièmement, j'ai étudié six mois et 45 zones avec Spark en mode local sur CPU, pas sur un cluster multinœud. Enfin, le benchmark RAPIDS reste exploratoire. Pour aller plus loin, j'ajouterais la météo, les événements urbains, d'autres périodes et des répétitions de mesures.

## Diapositive 15 — 1 min 50

Démonstration en direct, idéalement préparée avant l'arrivée du jury. D'abord, j'ouvre Streamlit, je sélectionne une heure du jeu de test, puis je montre les volumes observés et prédits ainsi que le classement des zones. Ensuite, je passe à MLflow sur le bon port, j'ouvre l'expérience TaxiOracle_quick_TLC et je compare les trois runs de validation : Random Forest est bien celui qui a la RMSE la plus basse. Enfin, j'ouvre le notebook RAPIDS, où je montre les temps d'entraînement CPU et GPU et rappelle que c'est une expérience séparée. Si une interface tombe en panne, je conserve les captures et fichiers de résultats pour ne pas perdre de temps. Aucune réexécution des modèles n'est nécessaire pendant l'oral.

## Diapositive 16 — 25 s

Pour conclure, j'ai construit et évalué un pipeline Spark complet sur plus de vingt millions de trajets, avec une sélection de modèle rigoureuse et un test séparé. Random Forest réduit l'erreur par rapport à une baseline historique et le dashboard permet d'interpréter les résultats. Le bonus RAPIDS montre un compromis intéressant entre rapidité de calcul et qualité prédictive. Merci de votre attention, je suis prête à répondre à vos questions.


## Préparer la démonstration

1. Streamlit : `conda activate taxioracle` puis `python -m streamlit run dashboard.py`.
2. MLflow : `python -m mlflow server --backend-store-uri "sqlite:///D:/downloads/TaxiOracle_Projet_Spark_Complet/TaxiOracle_Spark/mlflow.db" --host 127.0.0.1 --port 5002 --workers 1`.
3. Ouvrir le notebook RAPIDS déjà exécuté dans Colab ou présenter les résultats enregistrés.

**Attention :** ne pas relancer le calcul pendant la soutenance.

## Sources des métriques

- `resultats/spark_validation_models.csv`
- `resultats/spark_test_metrics.json`
- `rapids/resultats/rapids_validation_comparison.csv`
- `rapids/resultats/rapids_test_comparison.csv`
- `docs/RESULTATS_VERIFIES.md`
