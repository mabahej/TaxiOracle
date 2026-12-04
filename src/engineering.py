"""All feature generation runs in Apache Spark. No row-level Pandas ETL."""
import math
from pathlib import Path
from pyspark.sql import functions as F, Window
from pyspark.sql.types import IntegerType
from .config import RAW_DIR

LAGS = (1, 24, 168)
NUMERIC = [
    'lag_1', 'lag_24', 'lag_168', 'avg_prev_24', 'avg_prev_168',
    'hour_sin', 'hour_cos', 'weekday_sin', 'weekday_cos',
    'is_weekend', 'is_rush_hour', 'month',
]


def read_trips(spark, profile):
    paths = [RAW_DIR / f'yellow_tripdata_{m}.parquet' for m in profile.months]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        raise FileNotFoundError('Missing TLC Parquet files. Run download_data.py first:\n' + '\n'.join(missing))
    # Selecting fields avoids type differences in unrelated monetary columns across months.
    raw = spark.read.option('mergeSchema', 'false').parquet(*[str(p) for p in paths])
    raw_count = raw.count()
    required = {'tpep_pickup_datetime', 'PULocationID'}
    if not required.issubset(raw.columns):
        raise ValueError(f'Unexpected schema. Missing: {required - set(raw.columns)}')
    cols = raw.select(
        F.col('tpep_pickup_datetime').cast('timestamp').alias('pickup'),
        F.col('PULocationID').cast('int').alias('location_id'),
    )
    valid = cols.filter(
        (F.col('pickup') >= F.lit(f'{profile.months[0]}-01').cast('timestamp')) &
        (F.col('pickup') < F.lit(profile.data_end).cast('timestamp')) &
        F.col('location_id').between(1, 263)
    )
    valid_count = valid.count()
    # Identical pickup time + zone DO NOT imply duplicate trips.
    return valid, {'raw_rows': raw_count, 'valid_rows': valid_count,
                   'invalid_rows': raw_count-valid_count, 'valid_ratio': round(valid_count/max(1,raw_count), 4)}


def select_train_zones(trips, profile):
    return (trips.filter(F.col('pickup') < F.lit(profile.training_end).cast('timestamp'))
            .groupBy('location_id').count()
            .orderBy(F.desc('count'), F.asc('location_id'))
            .limit(profile.top_zones).select('location_id'))


def complete_panel(spark, trips, zones, profile):
    """Complete zone × hour domain. Zero pickups must be explicit, not missing."""
    grouped = (trips.join(F.broadcast(zones), 'location_id', 'inner')
               .withColumn('pickup_hour', F.date_trunc('hour', 'pickup'))
               .groupBy('location_id', 'pickup_hour')
               .agg(F.count('*').cast('double').alias('label')))
    start = f'{profile.months[0]}-01 00:00:00'
    # exclusive end; last hour computed by subtracting interval
    hours = (spark.range(1)
             .select(F.explode(F.sequence(
                 F.lit(start).cast('timestamp'),
                 F.expr(f"timestamp'{profile.data_end} 00:00:00' - INTERVAL 1 HOUR"),
                 F.expr('INTERVAL 1 HOUR'))).alias('pickup_hour')))
    panel = (F.broadcast(zones).crossJoin(hours)
             .join(grouped, ['location_id', 'pickup_hour'], 'left')
             .fillna({'label': 0.0}))
    return panel


def engineer_features(panel):
    """Only historical target values enter the feature vector."""
    w = Window.partitionBy('location_id').orderBy('pickup_hour')
    df = panel
    for lag in LAGS:
        df = df.withColumn(f'lag_{lag}', F.lag('label', lag).over(w))
    df = (df.withColumn('avg_prev_24', F.avg('label').over(w.rowsBetween(-24,-1)))
            .withColumn('avg_prev_168', F.avg('label').over(w.rowsBetween(-168,-1))))
    df = (df.withColumn('hour', F.hour('pickup_hour'))
            .withColumn('weekday', F.dayofweek('pickup_hour'))
            .withColumn('month', F.month('pickup_hour').cast('double')))
    df = (df.withColumn('hour_sin', F.sin(F.col('hour') * F.lit(2*math.pi/24)))
            .withColumn('hour_cos', F.cos(F.col('hour') * F.lit(2*math.pi/24)))
            .withColumn('weekday_sin', F.sin((F.col('weekday')-1) * F.lit(2*math.pi/7)))
            .withColumn('weekday_cos', F.cos((F.col('weekday')-1) * F.lit(2*math.pi/7)))
            .withColumn('is_weekend', F.when(F.col('weekday').isin(1,7),1.0).otherwise(0.0))
            .withColumn('is_rush_hour', F.when(F.col('hour').isin(7,8,9,16,17,18),1.0).otherwise(0.0)))
    # Drop ONLY the first 168 hours (not random sparse observations).
    return df.dropna(subset=['lag_1','lag_24','lag_168','avg_prev_24','avg_prev_168'])


def chronological_split(features, profile):
    tr = features.filter(F.col('pickup_hour') < F.lit(profile.training_end).cast('timestamp'))
    va = features.filter((F.col('pickup_hour') >= F.lit(profile.training_end).cast('timestamp')) &
                         (F.col('pickup_hour') < F.lit(profile.validation_end).cast('timestamp')))
    te = features.filter((F.col('pickup_hour') >= F.lit(profile.validation_end).cast('timestamp')) &
                         (F.col('pickup_hour') < F.lit(profile.data_end).cast('timestamp')))
    return tr, va, te
