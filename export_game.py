"""Picks real rows of the ledger for the game. Writes web/data.json."""
import json
import pandas as pd


def main():
    x = pd.read_csv("data/transactions.csv").merge(pd.read_csv("data/ground_truth.csv"))
    flags = pd.read_csv("outputs/flagged_transactions.csv").set_index("txn_id")
    rows = []

    def add(r, kind):
        old = x[(x.vendor_id == r.vendor_id) & (x.txn_id < r.txn_id)].tail(4)
        if kind == "duplicate" and not (old.amount == r.amount).any():
            return False
        if len(old) < 4:
            return False
        f = flags.loc[r.txn_id] if r.txn_id in flags.index else None
        rows.append(dict(vendor=r.vendor_name, cat=r.category, inv=r.invoice_no, date=r.payment_date, sum=r.amount, by=r.approver, kind=kind,
                         flag=int(f is not None and bool(f.flag_duplicate or f.flag_threshold)),
                         old=[dict(inv=o.invoice_no, date=o.payment_date, sum=o.amount) for o in old.itertuples()]))
        return True

    for kind, want, pool in [("duplicate", 8, x[(x.anomaly_type == "duplicate") & (x.amount > 900)]), ("threshold", 8, x[x.anomaly_type == "threshold"]),
                             ("none", 9, x[(x.anomaly_type == "none") & x.amount.between(900, 40000)]), ("none", 5, x[(x.anomaly_type == "none") & x.amount.between(50000, 90000)])]:
        n = 0
        for r in pool.sample(frac=1, random_state=4).itertuples():
            n += add(r, kind)
            if n == want:
                break
    json.dump(rows, open("web/data.json", "w"))
    print(pd.Series([r["kind"] for r in rows]).value_counts().to_dict())


if __name__ == "__main__":
    main()
