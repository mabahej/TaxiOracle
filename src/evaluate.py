"""Spark-only evaluation, including geographically meaningful top-k metrics."""
from pyspark.ml.evaluation import RegressionEvaluator
from pyspark.sql import functions as F, Window


def nonnegative(df, source='prediction'):
    return df.withColumn('prediction', F.greatest(F.lit(0.0), F.col(source).cast('double')))


def metrics(df):
    d = nonnegative(df)
    rmse = RegressionEvaluator(labelCol='label', predictionCol='prediction', metricName='rmse').evaluate(d)
    mae = RegressionEvaluator(labelCol='label', predictionCol='prediction', metricName='mae').evaluate(d)
    s = d.agg(F.sum(F.abs(F.col('prediction')-F.col('label'))).alias('err'),
              F.sum('label').alias('volume'),
              F.avg(F.col('prediction')-F.col('label')).alias('bias')).first()
    return {'RMSE': float(rmse), 'MAE': float(mae),
            'WAPE': float(s.err/max(s.volume, 1.0)), 'Bias': float(s.bias)}


def topk_metrics(df, k=10):
    d = nonnegative(df)
    predw = Window.partitionBy('pickup_hour').orderBy(F.desc('prediction'), F.asc('location_id'))
    actw = Window.partitionBy('pickup_hour').orderBy(F.desc('label'), F.asc('location_id'))
    ranked = (d.withColumn('rank_pred', F.row_number().over(predw))
              .withColumn('rank_actual', F.row_number().over(actw)))
    hourly = (ranked.groupBy('pickup_hour').agg(
        (F.sum(F.when((F.col('rank_pred') <= k) & (F.col('rank_actual') <= k), 1).otherwise(0))/F.lit(k)).alias('recall_at_k'),
        (F.sum(F.when(F.col('rank_pred') <= k, F.col('label')).otherwise(0.0)) /
         F.greatest(F.sum('label'), F.lit(1.0))).alias('demand_capture_at_k')))
    result = hourly.agg(F.avg('recall_at_k').alias('recall'),
                        F.avg('demand_capture_at_k').alias('capture')).first()
    return {f'Top{k}_Recall':float(result.recall), f'Top{k}_DemandCapture':float(result.capture)}


def baseline_scores(df):
    outcome = {}
    for name, feature in [('Naive_H1', 'lag_1'), ('Seasonal_H24','lag_24'), ('Weekly_H168','lag_168')]:
        base = df.withColumn('prediction', F.col(feature))
        outcome[name] = metrics(base)
    return outcome
