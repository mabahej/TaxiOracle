"""Optional Spark-scale experiment. Real times only; not a Spark-vs-Pandas comparison.

Measures the same aggregation over 1, 3, 6 official monthly Parquet files.
"""
import argparse
import time
import pandas as pd
from src.config import RAW_DIR, OUT_DIR
from train import create_spark
from pyspark.sql import functions as F


def main():
    p=argparse.ArgumentParser();p.add_argument('--driver-memory',default='4g');args=p.parse_args()
    months=[f'2024-{i:02d}' for i in range(1,7)]
    spark=create_spark(args.driver_memory)
    try:
        records=[]
        for n in [1,3,6]:
            paths=[RAW_DIR/f'yellow_tripdata_{m}.parquet' for m in months[:n]]
            if not all(x.exists() for x in paths):
                raise FileNotFoundError('Download quick data before benchmarking')
            start=time.perf_counter()
            # Exactly the same operation, varying only data volume.
            df=spark.read.parquet(*[str(p) for p in paths])
            cnt=(df.select(F.col('PULocationID').alias('zone'),
                           F.date_trunc('hour','tpep_pickup_datetime').alias('hour'))
                   .groupBy('zone','hour').count().count())
            elapsed=time.perf_counter()-start
            records.append({'months':n,'zone_hour_groups':cnt,'wall_seconds':round(elapsed,2)})
            print(records[-1])
        OUT_DIR.mkdir(exist_ok=True,parents=True)
        pd.DataFrame(records).to_csv(OUT_DIR/'benchmark_spark_echelle.csv',index=False)
    finally:spark.stop()

if __name__=='__main__':main()
