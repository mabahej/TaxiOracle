"""Run: python -m unittest discover -s tests -v (no Spark session necessary)."""
import unittest
from src.config import QUICK, FULL
from src.engineering import NUMERIC

class ProfileContract(unittest.TestCase):
    def test_profiles_chronological(self):
        for p in (QUICK,FULL):
            self.assertTrue(p.months[0]+'-01' < p.training_end < p.validation_end < p.data_end)
            self.assertTrue(p.top_zones>10)
    def test_features_are_lagged(self):
        self.assertEqual({'lag_1','lag_24','lag_168','avg_prev_24','avg_prev_168'} <= set(NUMERIC),True)
        self.assertNotIn('label',NUMERIC)
        self.assertNotIn('dropoff',','.join(NUMERIC))

if __name__=='__main__':unittest.main()
