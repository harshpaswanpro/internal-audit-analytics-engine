"""Volume-normalised, weighted vendor risk score."""
import pandas as pd
from .controls import benford_mad_by_vendor

WEIGHTS = {"duplicate": 0.40, "threshold": 0.40, "benford": 0.10, "weekend": 0.10}


def _minmax(s):
    return (s - s.min()) / (s.max() - s.min()) if s.max() > s.min() else s * 0


def vendor_risk(flagged, weights=WEIGHTS):
    g = flagged.groupby("vendor_id")
    v = pd.DataFrame({
        "vendor_name": g["vendor_name"].first(),
        "n_txns": g.size(),
        "total_paid": g["amount"].sum().round(2),
        "n_duplicate": g["flag_duplicate"].sum(),
        "n_threshold": g["flag_threshold"].sum(),
        "n_weekend": g["flag_weekend"].sum(),
    })
    v["benford_mad"] = benford_mad_by_vendor(flagged)
    v["raw_flag_count"] = v.n_duplicate + v.n_threshold + v.n_weekend

    # rates (volume-normalised) -> scaled to 0-1 -> weighted
    v["duplicate_rate"] = v.n_duplicate / v.n_txns
    v["threshold_rate"] = v.n_threshold / v.n_txns
    v["weekend_rate"] = v.n_weekend / v.n_txns
    comp = pd.DataFrame({
        "duplicate": _minmax(v.duplicate_rate) * weights["duplicate"],
        "threshold": _minmax(v.threshold_rate) * weights["threshold"],
        "benford":   _minmax(v.benford_mad) * weights["benford"],
        "weekend":   _minmax(v.weekend_rate) * weights["weekend"],
    }) * 100
    v = v.join(comp.add_prefix("pts_"))
    v["risk_score"] = comp.sum(axis=1).round(1)
    v = v.sort_values("risk_score", ascending=False)
    v["risk_rank"] = range(1, len(v) + 1)
    v["raw_rank"] = v.raw_flag_count.rank(ascending=False, method="first").astype(int)
    return v.reset_index()
