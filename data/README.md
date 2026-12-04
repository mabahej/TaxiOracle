# Données non versionnées
Les fichiers `.parquet` issus de la NYC TLC, les fichiers de géographie officiels et les exports volumineux ne sont pas inclus dans Git.

Après installation des dépendances :

```powershell
python download_data.py --profile quick
```

Cette commande récupère les **six mois de données officielles de janvier à juin 2024**, le fichier de correspondance des zones et la géométrie nécessaire à la carte.

Source : https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
