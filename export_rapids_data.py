"""Export Taxi Oracle's already-engineered Spark zone-hour features for Colab/RAPIDS.

Copy this file into the existing TaxiOracle_Spark folder and run:
    python export_rapids_data.py --profile quick

Requires the successful original Spark training run (outputs/silver_zone_hours).
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from shutil import copy2
from zipfile import ZipFile, ZIP_DEFLATED

from pyspark.sql import SparkSession

from src.config import PROFILES, OUT_DIR
from src.engineering import NUMERIC, chronological_split, engineer_features


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', choices=sorted(PROFILES), default='quick')
    parser.add_argument('--driver-memory', default='4g')
    args = parser.parse_args()

    silver = OUT_DIR / 'silver_zone_hours'
    if not silver.exists():
        raise SystemExit('Missing outputs/silver_zone_hours: run train.py first.')

    export_dir = OUT_DIR / 'rapids_export'
    export_dir.mkdir(parents=True, exist_ok=True)
    spark = (SparkSession.builder.appName('TaxiOracle-RAPIDS-FeatureExport')
             .master('local[*]')
             .config('spark.driver.memory', args.driver_memory)
             .config('spark.sql.session.timeZone', 'UTC')
             .config('spark.sql.shuffle.partitions', '12')
             .getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')

    try:
        features = engineer_features(spark.read.parquet(str(silver)))
        train, val, test = chronological_split(features, PROFILES[args.profile])
        columns = ['location_id', 'label', *NUMERIC]
        splits = {'train': train, 'validation': val, 'test': test}
        counts = {}
        paths = {}
        for name, df in splits.items():
            target = export_dir / name
            df.select(*columns).coalesce(1).write.mode('overwrite').option('header', 'true').csv(str(target))
            part_files = list(target.glob('part-*.csv'))
            if len(part_files) != 1:
                raise RuntimeError(f'Expected exactly one Spark CSV part for {name}: {part_files}')
            dest = export_dir / f'{name}.csv'
            copy2(part_files[0], dest)
            counts[name] = df.count()
            paths[name] = dest
            print(f'[OK] {dest.name}: {counts[name]:,} rows')

        meta = {
            'source': 'TaxiOracle_Spark/outputs/silver_zone_hours',
            'profile': args.profile,
            'export_utc': datetime.now(timezone.utc).isoformat(),
            'rows': counts,
            'numeric_features': NUMERIC,
            'target': 'label',
            'category': 'location_id',
            'split_dates_exclusive': {
                'training_end': PROFILES[args.profile].training_end,
                'validation_end': PROFILES[args.profile].validation_end,
                'test_end': PROFILES[args.profile].data_end,
            },
            'note': 'Spark-engineered rolling H+1 data. Contains historical lag features; no target leakage.'
        }
        metadata_path = export_dir / 'metadata.json'
        metadata_path.write_text(json.dumps(meta, indent=2), encoding='utf-8')
        result_zip = OUT_DIR / 'TaxiOracle_RAPIDS_Data.zip'
        with ZipFile(result_zip, 'w', compression=ZIP_DEFLATED, compresslevel=6) as z:
            for name, path in paths.items():
                z.write(path, f'{name}.csv')
            z.write(metadata_path, 'metadata.json')
        print(f'\n[READY] Upload this ZIP to Colab: {result_zip}')
    finally:
        spark.stop()


if __name__ == '__main__':
    main()
