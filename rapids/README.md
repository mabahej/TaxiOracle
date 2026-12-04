# Bonus RAPIDS — fichiers de résultats

Le notebook à présenter est maintenant **`../02_TaxiOracle_RAPIDS_Complet.ipynb`** : il réunit méthode, code de reproduction Colab T4, mesures CPU/GPU et sorties archivées.

Les CSV enregistrés lors de l’essai original sont dans `resultats/`. Des copies des deux CSV sont aussi à la racine de la remise, car les cellules de résultats historiques du notebook les lisent depuis le dossier courant.

**Reproduction :** `python export_rapids_data.py --profile quick` à la racine après `train.py` ; ensuite importer `outputs/TaxiOracle_RAPIDS_Data.zip` dans Google Colab T4.

Le gain de 6,20× concerne scikit-learn CPU vs cuML GPU sur les variables exportées par Spark ; ce n’est pas un gain Spark CPU/GPU.
