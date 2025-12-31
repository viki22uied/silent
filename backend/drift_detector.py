import numpy as np
from scipy.stats import ks_2samp
from scipy.spatial.distance import jensenshannon

class DriftDetector:
    """Detects data drift using KS test, PSI, JS distance"""
    
    def __init__(self, threshold=0.05):
        self.threshold = threshold
    
    def ks_test(self, reference, current):
        """Kolmogorov-Smirnov test"""
        statistic, pvalue = ks_2samp(reference, current)
        return {
            'method': 'KS Test',
            'statistic': float(statistic),
            'pvalue': float(pvalue),
            'drift_detected': bool(pvalue < self.threshold)
        }
    
    def psi(self, reference, current, bins=10):
        """Population Stability Index"""
        ref_hist, edges = np.histogram(reference, bins=bins)
        cur_hist, _ = np.histogram(current, bins=edges)
        
        ref_pct = ref_hist / ref_hist.sum()
        cur_pct = cur_hist / cur_hist.sum()
        
        psi_score = sum(cur_pct[i] * np.log(cur_pct[i] / (ref_pct[i] + 1e-10)) 
                       for i in range(len(ref_pct)))
        
        return {
            'method': 'PSI',
            'score': float(psi_score),
            'drift_detected': bool(psi_score > 0.1)
        }
    
    def js_distance(self, reference, current, bins=10):
        """Jensen-Shannon distance"""
        ref_hist, edges = np.histogram(reference, bins=bins)
        cur_hist, _ = np.histogram(current, bins=edges)
        
        ref_pct = ref_hist / ref_hist.sum()
        cur_pct = cur_hist / cur_hist.sum()
        
        js = jensenshannon(ref_pct, cur_pct)
        
        return {
            'method': 'JS Distance',
            'score': float(js),
            'drift_detected': bool(js > 0.15)
        }
    
    def detect(self, reference, current):
        """Run all drift tests"""
        ks = self.ks_test(reference, current)
        psi = self.psi(reference, current)
        js = self.js_distance(reference, current)
        
        overall_drift = ks['drift_detected'] or psi['drift_detected'] or js['drift_detected']
        
        return {
            'overall_drift_detected': bool(overall_drift),
            'ks_test': ks,
            'psi': psi,
            'js_distance': js
        }
