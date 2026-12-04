# Résultats expérimentaux — profil `quick`

> Les valeurs ci-dessous proviennent des sorties d’exécution locales du projet et des deux fichiers CSV issus de Google Colab. Les fichiers d’origine `outputs/summary.json`, prédictions, base MLflow et modèles entraînés doivent être régénérés localement ; ils ne sont pas publiés dans ce dépôt.

## Données et qualité

- Source : NYC TLC, taxis jaunes, janvier à juin 2024.
- 20 332 093 trajets lus ; 20 255 069 conservés ; 77 024 exclus (99,62 % conservés).
- 45 zones sélectionnées sur TRAIN uniquement ; 196 560 couples zone–heure bruts.
- Après création des variables historiques : **123 120** lignes train, **33 480** validation et **32 400** test.

## Comparaison Spark MLlib (validation, mai 2024)

| Modèle | RMSE ↓ | MAE ↓ | WAPE ↓ | Recall@10 ↑ |
|---|---:|---:|---:|---:|
| Régression linéaire | 26,45 | 16,58 | 16,07 % | 82,53 % |
| **Random Forest** | **25,43** | **15,61** | **15,14 %** | **83,31 %** |
| GBT | 26,51 | 16,65 | 16,14 % | 81,47 % |

Le modèle champion est choisi sur la **RMSE de validation**, avant le test.

## Test final Spark MLlib (juin 2024)

- **Modèle :** Random Forest.
- **RMSE :** 26,14 prises en charge / zone–heure.
- **MAE :** 15,98 prises en charge / zone–heure.
- **WAPE :** 15,82 %.
- **Recall@10 :** 82,21 %.
- **DemandCapture@10 :** 46,88 %.

Baselines test : H-1 RMSE = 37,47 ; H-24 RMSE = 49,74 ; H-168 RMSE = 35,85. La baisse de RMSE du champion par rapport à la meilleure baseline historique (H-168) est d’environ **27,1 %**.

La qualité des prédictions varie selon les heures et les quartiers. Il s’agit du volume de courses réalisées, pas de l’ensemble de la demande non satisfaite.

## Bonus RAPIDS — expérimentation séparée sur Colab T4

| Mesure | CPU scikit-learn | GPU RAPIDS cuML |
|---|---:|---:|
| Entraînement | 11,2122 s | **1,8076 s** |
| Inférence validation | 0,0563 s | 0,0372 s |
| RMSE validation | **25,3314** | 26,0545 |
| MAE validation | **15,7306** | 15,9613 |
| RMSE test | **26,2975** | 26,7115 |
| MAE test | **16,2519** | 16,3682 |

L'accélération d’entraînement mesurée est d'environ **6,20×**. La comparaison porte sur **scikit-learn CPU vs cuML GPU**, **pas** Spark MLlib CPU vs cuML GPU. Les implémentations ne sont pas identiques ; le benchmark a été réalisé sur un seul environnement et doit être répété pour quantifier la variabilité. Les données de validation ont servi à comparer les implémentations, et le test conserve un rôle d'évaluation.

Les CSV du bonus se trouvent dans `rapids/resultats/`.
