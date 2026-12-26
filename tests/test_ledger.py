import json
import pandas as pd

X = pd.read_csv("data/transactions.csv").merge(pd.read_csv("data/ground_truth.csv"))


def test_planted_problems_are_all_flagged():
    f = pd.read_csv("outputs/flagged_transactions.csv")
    hit = set(f.txn_id[f.flag_duplicate | f.flag_threshold])
    bad = set(X.txn_id[X.anomaly_type != "none"])
    assert len(bad) == 350 and bad <= hit and len(hit - bad) == 39


def test_game_rows_are_real():
    for g in json.load(open("web/data.json")):
        m = X[(X.invoice_no == g["inv"]) & (X.amount == g["sum"]) & (X.payment_date == g["date"])]
        assert g["kind"] in set(m.anomaly_type)


def test_rate_beats_count():
    v = pd.read_csv("outputs/vendor_risk_scores.csv").merge(pd.read_csv("data/ground_truth_vendors.csv"))
    assert v[v.risk_rank <= 14].planted_risky.sum() == 14 and v.nsmallest(14, "raw_rank").planted_risky.sum() == 11
