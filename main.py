"""Run the whole Internal Audit Analytics pipeline.   python main.py"""
import json
from pathlib import Path
import pandas as pd

from src.generate_data import generate, APPROVAL_LIMIT
from src import controls, risk_score, plots

OUT = Path("outputs"); (OUT / "charts").mkdir(parents=True, exist_ok=True)
Path("data").mkdir(exist_ok=True)

# 1. Data ---------------------------------------------------------------
ledger, truth, vendor_truth = generate()
ledger.to_csv("data/transactions.csv", index=False)
truth.to_csv("data/ground_truth.csv", index=False)
vendor_truth.to_csv("data/ground_truth_vendors.csv", index=False)
print(f"Ledger: {len(ledger):,} payments, {ledger.vendor_id.nunique()} vendors")

# 2. Control tests (never see the ground truth) -------------------------
flagged = controls.run_all(ledger, APPROVAL_LIMIT)
benford_table, benford_stats = controls.benford_overall(ledger)

# 3. Validation against the injected anomalies --------------------------
chk = flagged.merge(truth, on="txn_id")
summary = {"transactions": len(ledger), "vendors": int(ledger.vendor_id.nunique()),
           "injected_total": int((chk.anomaly_type != "none").sum())}
det = {}
for name, flag, label in [("Duplicate payments", "flag_duplicate", "duplicate"),
                          ("Threshold avoidance", "flag_threshold", "threshold")]:
    injected = int((chk.anomaly_type == label).sum())
    caught = int((chk[flag] & (chk.anomaly_type == label)).sum())
    extra = int(chk[flag].sum()) - caught
    det[name] = (injected, caught, extra)
    summary[label] = {"injected": injected, "detected": caught, "extra_flags": extra,
                      "recall": round(caught / injected, 3),
                      "precision": round(caught / (caught + extra), 3)}
tp = sum(d[1] for d in det.values()); fp = sum(d[2] for d in det.values())
summary["combined"] = {"injected": summary["injected_total"], "detected": tp, "extra_flags": fp,
                       "recall": round(tp / summary["injected_total"], 3), "precision": round(tp / (tp + fp), 3)}
summary["weekend_flags"] = int(flagged.flag_weekend.sum())
summary["benford_overall"] = {k: round(v, 4) if isinstance(v, float) else v for k, v in benford_stats.items()}

# 4. Vendor risk score --------------------------------------------------
vendors = risk_score.vendor_risk(flagged).merge(vendor_truth, on="vendor_id")
vendors["risk_tier"] = pd.cut(vendors.risk_score, [-1, 10, 20, 101], labels=["Low", "Medium", "High"])
planted = int(vendor_truth.planted_risky.sum())
by_raw = vendors.sort_values("raw_rank")
summary["vendor_ranking"] = {
    "planted_high_risk_vendors": planted,
    f"planted_in_top_{planted}_by_score": int(vendors.head(planted).planted_risky.sum()),
    f"planted_in_top_{planted}_by_raw_count": int(by_raw.head(planted).planted_risky.sum()),
    "spearman_volume_vs_raw_flags": round(vendors.n_txns.corr(vendors.raw_flag_count, method="spearman"), 2),
    "spearman_volume_vs_score": round(vendors.n_txns.corr(vendors.risk_score, method="spearman"), 2),
    "tier_counts": vendors.risk_tier.value_counts().to_dict()}

# 5. Save tables --------------------------------------------------------
cols = ["txn_id", "vendor_id", "vendor_name", "invoice_no", "payment_date", "amount",
        "flag_duplicate", "flag_threshold", "flag_weekend"]
flagged.loc[flagged.flag_duplicate | flagged.flag_threshold, cols].to_csv(OUT / "flagged_transactions.csv", index=False)
vendors.drop(columns="planted_risky").to_csv(OUT / "vendor_risk_scores.csv", index=False)
benford_table.to_csv(OUT / "benford_table.csv", index=False)
json.dump(summary, open(OUT / "summary.json", "w"), indent=2, default=str)

# 6. Charts -------------------------------------------------------------
plots.threshold_spike(ledger, APPROVAL_LIMIT, 0.05, OUT / "charts/threshold_spike.png")
plots.benford(benford_table, benford_stats, OUT / "charts/benford.png")
plots.detection_summary(det, OUT / "charts/detection_summary.png")
plots.top_vendors(vendors, OUT / "charts/top_vendors.png")
plots.normalisation(vendors, OUT / "charts/volume_normalisation.png")

print(json.dumps(summary, indent=2, default=str))
