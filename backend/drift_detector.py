"""Data drift checks: KS test, PSI and Jensen-Shannon distance.

A feature counts as drifted only when the change is both statistically
significant (corrected for the number of features) and large enough to matter.
"""

import numpy as np
import pandas as pd
from scipy.spatial.distance import jensenshannon
from scipy.stats import chi2_contingency, ks_2samp


class DriftDetector:
    def __init__(self, alpha=0.05, psi_threshold=0.2, js_threshold=0.15, bins=10):
        self.alpha = alpha
        self.psi_threshold = psi_threshold
        self.js_threshold = js_threshold
        self.bins = bins

    def _shares(self, reference, current, numeric):
        """Share of rows in each bin. Bins come from the reference data only."""
        if numeric:
            edges = np.unique(np.quantile(reference, np.linspace(0, 1, self.bins + 1)))
            if len(edges) < 3:  # constant or nearly constant feature
                middle = edges[0]
                edges = np.array([-np.inf, middle, np.nextafter(middle, np.inf), np.inf])
            else:
                edges[0], edges[-1] = -np.inf, np.inf
            ref = np.histogram(reference, edges)[0]
            cur = np.histogram(current, edges)[0]
        else:
            names = sorted(set(reference) | set(current))
            ref = pd.Series(reference).value_counts().reindex(names, fill_value=0).to_numpy()
            cur = pd.Series(current).value_counts().reindex(names, fill_value=0).to_numpy()
        return ref, cur

    def check_feature(self, reference, current):
        reference, current = pd.Series(reference), pd.Series(current)
        numeric = (
            pd.api.types.is_numeric_dtype(reference)
            and pd.api.types.is_numeric_dtype(current)
            and not pd.api.types.is_bool_dtype(reference)
        )
        missing_change = float(current.isna().mean() - reference.isna().mean())
        reference, current = reference.dropna(), current.dropna()
        if reference.empty or current.empty:
            raise ValueError("each feature needs values in both datasets")
        if numeric:
            reference, current = reference.to_numpy(float), current.to_numpy(float)
            result = ks_2samp(reference, current)
            statistic, pvalue = float(result.statistic), float(result.pvalue)
        else:
            reference, current = reference.astype(str), current.astype(str)
            statistic = pvalue = None

        ref, cur = self._shares(reference, current, numeric)
        if not numeric:
            pvalue = float(chi2_contingency([ref, cur]).pvalue) if len(ref) > 1 else 1.0
        # Half a row per bin stops empty bins from giving an infinite PSI.
        p = (ref + 0.5) / (ref.sum() + 0.5 * len(ref))
        q = (cur + 0.5) / (cur.sum() + 0.5 * len(cur))
        return {
            "ks_statistic": statistic,
            "pvalue": pvalue,
            "psi": float(np.sum((q - p) * np.log(q / p))),
            "js_distance": float(jensenshannon(p, q, base=2)),
            "missing_change": missing_change,
        }

    def detect(self, reference, current):
        """Check every column. Accepts 1-D data, 2-D arrays or DataFrames."""
        reference, current = pd.DataFrame(reference), pd.DataFrame(current)
        reference.columns = [str(c) for c in reference.columns]
        current.columns = [str(c) for c in current.columns]
        missing = [c for c in reference.columns if c not in current.columns]
        if missing:
            raise ValueError(f"current data is missing columns: {missing}")

        limit = self.alpha / len(reference.columns)
        features = {}
        for name in reference.columns:
            result = self.check_feature(reference[name], current[name])
            large = result["psi"] > self.psi_threshold or result["js_distance"] > self.js_threshold
            result["drifted"] = bool(result["pvalue"] < limit and large)
            features[name] = result

        drifted = [name for name, r in features.items() if r["drifted"]]
        ks = [r["ks_statistic"] for r in features.values() if r["ks_statistic"] is not None]
        psi = max(r["psi"] for r in features.values())
        js = max(r["js_distance"] for r in features.values())
        pvalue = min(r["pvalue"] for r in features.values())
        return {
            "overall_drift_detected": bool(drifted),
            "drifted_features": drifted,
            "share_drifted": len(drifted) / len(features),
            "ks_test": {"statistic": max(ks) if ks else None, "pvalue": pvalue,
                        "drift_detected": pvalue < limit},
            "psi": {"score": psi, "drift_detected": psi > self.psi_threshold},
            "js_distance": {"score": js, "drift_detected": js > self.js_threshold},
            "features": features,
        }
