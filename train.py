"""Train, validate and report Taxi Oracle Spark MLlib models.

python train.py --profile quick
python train.py --profile full --driver-memory 8g
"""
import argparse
import json
import os
import time
from datetime import datetime
from pathlib import Path
from pyspark.sql import SparkSession, functions as F
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer, OneHotEncoder, VectorAssembler, StandardScaler
from pyspark.ml.regression import LinearRegression, RandomForestRegressor, GBTRegressor
import mlflow
from src.config import PROFILES, OUT_DIR, REF_DIR, PROJECT_ROOT
from src.engineering import read_trips, select_train_zones, complete_panel, engineer_features, chronological_split, NUMERIC
from src.evaluate import metrics, topk_metrics, baseline_scores, nonnegative


def create_spark(memory='4g'):
    spark = (SparkSession.builder.appName('TaxiOracle-NYC-MLlib')
             .master('local[*]')
             .config('spark.driver.memory', memory)
             .config('spark.sql.session.timeZone', 'UTC')
             .config('spark.sql.shuffle.partitions', '12')
             .config('spark.sql.adaptive.enabled', 'true')
             .config('spark.driver.maxResultSize', '1g')
             .getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')
    return spark


def stages(estimator):
    return [StringIndexer(inputCol='location_id', outputCol='zone_index', handleInvalid='keep'),
            OneHotEncoder(inputCols=['zone_index'], outputCols=['zone_ohe'], handleInvalid='keep'),
            VectorAssembler(inputCols=NUMERIC+['zone_ohe'], outputCol='raw_features'),
            StandardScaler(inputCol='raw_features', outputCol='features', withMean=False),
            estimator]


def model_specs(profile):
    return {
        'LinearRegression': LinearRegression(labelCol='label', featuresCol='features',
                        maxIter=65, regParam=0.15, elasticNetParam=0.0),
        'RandomForest': RandomForestRegressor(labelCol='label', featuresCol='features',
                        numTrees=profile.trees, maxDepth=8, maxBins=64, seed=42),
        'GradientBoostedTrees': GBTRegressor(labelCol='label', featuresCol='features',
                        maxIter=profile.gbt_iters, maxDepth=5, maxBins=64,
                        stepSize=0.1, seed=42),
    }


def write_csv(df, dest:Path):
    """Output remains a Spark CSV directory with part-*.csv files."""
    df.coalesce(1).write.mode('overwrite').option('header',True).csv(str(dest))


def run(profile_name='quick', driver_memory='4g'):
    profile = PROFILES[profile_name]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    spark = create_spark(driver_memory)
    try:
        print('\n=== TAXI ORACLE | NYC TLC | Spark', spark.version,'===')
        raw, q = read_trips(spark, profile)
        print('Contrôle qualité:', q)
        if q['valid_rows']==0: raise RuntimeError('No valid rides in selected range')
        zones = select_train_zones(raw, profile).cache()
        zone_count = zones.count()
        print('Zones retenues sur TRAIN uniquement:', zone_count)
        if zone_count < 10: raise RuntimeError('Too few valid zones; verify dataset')
        panel = complete_panel(spark, raw, zones, profile).cache()
        print('Panel zone x heure (zéros inclus):', panel.count())
        # Parquet intermediate tables for reproducibility and performance.
        silver = OUT_DIR / 'silver_zone_hours'
        panel.write.mode('overwrite').parquet(str(silver))
        panel.unpersist()
        features = engineer_features(spark.read.parquet(str(silver)))
        tr, va, te = chronological_split(features, profile)
        tr, va, te = tr.cache(),va.cache(),te.cache()
        sizes = {'train':tr.count(),'validation':va.count(),'test':te.count()}
        print('Découpage chronologique:', sizes)
        if min(sizes.values()) <= 0: raise RuntimeError('One of train/validation/test is empty')
        # Baselines do not see any test data until final evaluation.
        baselines = baseline_scores(va)
        print('Baselines validation:', baselines)
        tracking = f"sqlite:///{(PROJECT_ROOT/'mlflow.db').as_posix()}"
        mlflow.set_tracking_uri(tracking)
        mlflow.set_experiment(f'TaxiOracle_{profile.name}_TLC')
        records = []
        champion = None
        winner = None
        for name, estimator in model_specs(profile).items():
            print(f'\n[TRAIN] {name}')
            start = time.perf_counter()
            with mlflow.start_run(run_name=f'{profile.name}_{name}') as r:
                mlflow.log_params({'dataset':'NYC TLC Yellow Taxi', 'profile':profile.name,
                    'model':name, 'training_end': profile.training_end,
                    'validation_end':profile.validation_end, 'top_zones':zone_count,
                    'num_features':len(NUMERIC)+zone_count,
                    'train_records':sizes['train']})
                fit = Pipeline(stages=stages(estimator)).fit(tr)
                val_pred = nonnegative(fit.transform(va)).select('location_id','pickup_hour','label','prediction')
                score = metrics(val_pred)
                score.update(topk_metrics(val_pred, k=10))
                duration = time.perf_counter()-start
                mlflow.log_metrics({f'val_{k}':v for k,v in score.items()})
                mlflow.log_metric('fit_and_validation_seconds',duration)
                print(name, score, f'{duration:.1f}s')
                records.append({'model':name, **score, 'seconds':round(duration,1), 'run_id':r.info.run_id})
                # Comparison and hyperparameter choice are strictly validation-only.
                if champion is None or score['RMSE'] < champion['RMSE']:
                    champion = {'model':name, **score}
                    winner = fit
        import pandas as pd
        pd.DataFrame(records).sort_values('RMSE').to_csv(OUT_DIR/'validation_models.csv',index=False)
        pd.DataFrame([{'model':k,**v} for k,v in baselines.items()]).to_csv(OUT_DIR/'validation_baselines.csv',index=False)
        # Only the selected ML model accesses the official chronological test.
        print('\n[TEST FINAL] Modèle sélectionné:', champion['model'])
        test_pred = nonnegative(winner.transform(te))
        result_test = metrics(test_pred)
        result_test.update(topk_metrics(test_pred,k=10))
        baseline_test = baseline_scores(te)
        print('Test ML:', result_test)
        print('Test baselines:', baseline_test)
        write_csv(test_pred.select('pickup_hour','location_id','label','prediction',
                    'lag_1','lag_24','lag_168','hour','weekday'),
                  OUT_DIR/'predictions_test')
        pd.DataFrame([{'model':k,**v} for k,v in baseline_test.items()]).to_csv(OUT_DIR/'test_baselines.csv',index=False)
        # Robust performance by borough is calculated in the dashboard from real ground truth.
        model_path = OUT_DIR/'champion_spark_pipeline'
        winner.write().overwrite().save(str(model_path))
        summary = {'project':'Taxi Oracle','generated_utc':datetime.utcnow().isoformat()+'Z',
                   'profile':profile.name, 'spark':spark.version,'months':list(profile.months),
                   'quality':q, 'panel_hours':sizes,'zones':zone_count,
                   'time_splits':{'train_end_exclusive':profile.training_end,
                                  'validation_end_exclusive':profile.validation_end,
                                  'test_end_exclusive':profile.data_end},
                   'validation_models':records, 'validation_baselines':baselines,
                   'selected_model':champion['model'],'test_metrics':result_test,
                   'test_baselines':baseline_test,
                   'selected_beats_best_test_baseline':
                     result_test['RMSE']<min(v['RMSE'] for v in baseline_test.values()),
                   'caveat':'observed pickups, not latent passenger demand; 1-hour-ahead rolling evaluation with observed historical lags'}
        (OUT_DIR/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
        with mlflow.start_run(run_name=f'{profile.name}_FINAL_HOLDOUT'):
            mlflow.log_param('selected_model',champion['model'])
            mlflow.log_param('selection_metric','validation_RMSE')
            mlflow.log_metrics({f'test_{k}':v for k,v in result_test.items()})
            mlflow.log_artifact(str(OUT_DIR/'summary.json'))
        print('\n[OK] Résultats créés dans outputs/ ; tableau de bord : streamlit run dashboard.py')
        return summary
    finally:
        spark.stop()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--profile',choices=PROFILES,default='quick')
    parser.add_argument('--driver-memory',default='4g')
    args=parser.parse_args()
    run(args.profile,args.driver_memory)
