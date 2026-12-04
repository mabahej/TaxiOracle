"""Integration tests: run with an installed pyspark on compatible Java/Python."""
import unittest

try:
    from pyspark.sql import SparkSession
    from src.engineering import engineer_features
    from src.evaluate import metrics, topk_metrics
    from datetime import datetime, timedelta
    AVAILABLE = True
except ImportError:
    AVAILABLE = False

@unittest.skipUnless(AVAILABLE,'requires pyspark')
class TestSparkPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark=SparkSession.builder.master('local[1]').appName('taxi-oracle-tests').getOrCreate()
        cls.spark.sparkContext.setLogLevel('ERROR')
    @classmethod
    def tearDownClass(cls): cls.spark.stop()
    def test_lag_1_excludes_current_target(self):
        start=datetime(2024,1,1)
        rows=[(1,start+timedelta(hours=i),float(i)) for i in range(172)]
        panel=self.spark.createDataFrame(rows,['location_id','pickup_hour','label'])
        feat=engineer_features(panel).orderBy('pickup_hour').collect()
        self.assertEqual(len(feat),4)
        self.assertEqual(feat[0].label,168.0)
        self.assertEqual(feat[0].lag_1,167.0)
        self.assertEqual(feat[0].lag_168,0.0)
        self.assertAlmostEqual(feat[0].avg_prev_24,155.5)
    def test_nonnegative_metrics(self):
        d=self.spark.createDataFrame([(1,datetime(2024,1,1),4.0,4.0),
                                      (2,datetime(2024,1,1),0.0,-1.0)],
                                     ['location_id','pickup_hour','label','prediction'])
        s=metrics(d)
        self.assertAlmostEqual(s['RMSE'],0.0)
        t=topk_metrics(d,k=1)
        self.assertAlmostEqual(t['Top1_Recall'],1.0)

if __name__=='__main__':unittest.main()
