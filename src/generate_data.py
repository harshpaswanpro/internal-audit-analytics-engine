"""Synthetic accounts-payable ledger with KNOWN injected anomalies.

Ground truth (which rows were injected) is written to a separate file so the
control tests never see it and can be validated honestly afterwards.
"""
import numpy as np
import pandas as pd

SEED = 42
N_VENDORS = 80
N_BASE = 15_000          # legitimate payments
N_DUPLICATES = 150       # injected duplicate payments
N_THRESHOLD = 200        # injected payments just under the approval limit
APPROVAL_LIMIT = 50_000
N_RISKY_VENDORS = 14     # vendors that receive the injected anomalies

CATEGORIES = ["Raw Materials", "Logistics", "Maintenance", "IT Services",
              "Utilities", "Consulting", "Packaging", "Facilities"]


def _cap_allocation(alloc, caps, rng):
    """Move any allocation above its cap to vendors that still have room."""
    alloc = alloc.copy()
    while True:
        over = alloc > caps
        if not over.any():
            return alloc
        excess = int((alloc[over] - caps[over]).sum())
        alloc[over] = caps[over]
        for _ in range(excess):
            room = np.where(alloc < caps)[0]
            alloc[rng.choice(room)] += 1


def generate(seed=SEED):
    rng = np.random.default_rng(seed)

    # ---- vendors with Zipf-like (very uneven) payment volumes ----
    vendor_ids = [f"V{i:03d}" for i in range(1, N_VENDORS + 1)]
    ranks = rng.permutation(N_VENDORS) + 1
    weights = 1 / ranks ** 0.7
    weights /= weights.sum()
    n_per_vendor = rng.multinomial(N_BASE, weights)
    vendors = pd.DataFrame({
        "vendor_id": vendor_ids,
        "vendor_name": [f"Vendor {i:03d}" for i in range(1, N_VENDORS + 1)],
        "category": rng.choice(CATEGORIES, N_VENDORS),
        "base_txns": n_per_vendor,
        "volume_rank": ranks,
        "mu": np.log(3500) + rng.normal(0, 0.5, N_VENDORS),   # vendor-specific typical size
    })

    # risky vendors: never the 3 biggest, need enough history to copy from
    eligible = vendors[(vendors.volume_rank > 3) & (vendors.base_txns >= 60)].index.to_numpy()
    risky_idx = rng.choice(eligible, N_RISKY_VENDORS, replace=False)
    vendors["planted_risky"] = False
    vendors.loc[risky_idx, "planted_risky"] = True

    days = pd.date_range("2025-01-01", "2025-12-31")
    weekdays, weekends = days[days.dayofweek < 5], days[days.dayofweek >= 5]
    p_weekend = np.where(vendors.planted_risky, 0.08, 0.02)

    # ---- legitimate transactions ----
    rows = []
    for i, v in vendors.iterrows():
        n = int(v.base_txns)
        amt = rng.lognormal(v.mu, 1.4, n).clip(20, 250_000)
        rnd = rng.random(n) < 0.04                      # a few round-number payments
        amt[rnd] = np.maximum(50, np.round(amt[rnd] / 50) * 50)
        is_wk = rng.random(n) < p_weekend[i]
        dates = np.where(is_wk, rng.choice(weekends, n), rng.choice(weekdays, n))
        rows.append(pd.DataFrame({
            "vendor_id": v.vendor_id, "payment_date": dates, "amount": np.round(amt, 2),
            "invoice_no": [f"INV-{v.vendor_id}-{k:05d}" for k in range(1, n + 1)],
            "truth": "none"}))
    base = pd.concat(rows, ignore_index=True)

    # ---- inject duplicates (copies of real payments, 0-5 days later) ----
    risky = vendors[vendors.planted_risky].reset_index(drop=True)
    p = rng.dirichlet(np.ones(len(risky)))
    alloc = _cap_allocation(rng.multinomial(N_DUPLICATES, p), (0.3 * risky.base_txns).astype(int).to_numpy(), rng)
    dups = []
    for v, k in zip(risky.vendor_id, alloc):
        src = base[base.vendor_id == v].sample(int(k), random_state=int(rng.integers(1e9))).copy()
        shift = pd.to_timedelta(rng.integers(0, 6, len(src)), unit="D")
        new_dates = pd.to_datetime(src.payment_date) + shift
        new_dates = new_dates.where(new_dates.dt.dayofweek < 5,               # keep on a weekday
                                    new_dates + pd.to_timedelta(7 - new_dates.dt.dayofweek, unit="D"))
        src["payment_date"] = new_dates
        same_inv = rng.random(len(src)) < 0.5                                 # half re-use the invoice no
        src["invoice_no"] = np.where(same_inv, src.invoice_no, src.invoice_no + "-R")
        src["truth"] = "duplicate"
        dups.append(src)
    dups = pd.concat(dups, ignore_index=True)

    # ---- inject payments just under the approval limit ----
    thr_vendors = risky.vendor_id.iloc[:12]                 # 12 of the 14 risky vendors
    pt = rng.dirichlet(np.ones(len(thr_vendors)))
    thr_alloc = rng.multinomial(N_THRESHOLD, pt)
    thr = []
    for v, k in zip(thr_vendors, thr_alloc):
        thr.append(pd.DataFrame({
            "vendor_id": v, "payment_date": rng.choice(weekdays, k),
            "amount": np.round(rng.uniform(0.952, 0.9998, k) * APPROVAL_LIMIT, 2),
            "invoice_no": [f"INV-{v}-T{j:04d}" for j in range(k)], "truth": "threshold"}))
    thr = pd.concat(thr, ignore_index=True)

    # ---- assemble ledger ----
    ledger = pd.concat([base, dups, thr], ignore_index=True)
    ledger["payment_date"] = pd.to_datetime(ledger.payment_date)
    ledger = ledger.sort_values("payment_date", kind="stable").reset_index(drop=True)
    ledger.insert(0, "txn_id", [f"TXN-{i:06d}" for i in range(1, len(ledger) + 1)])
    ledger = ledger.merge(vendors[["vendor_id", "vendor_name", "category"]], on="vendor_id", how="left")
    ledger["payment_method"] = rng.choice(["ACH", "Wire", "Cheque"], len(ledger), p=[.6, .25, .15])
    ledger["approver"] = rng.choice([f"APR{i:02d}" for i in range(1, 13)], len(ledger))

    truth = ledger[["txn_id", "truth"]].rename(columns={"truth": "anomaly_type"})
    ledger = ledger.drop(columns="truth")[
        ["txn_id", "vendor_id", "vendor_name", "category", "invoice_no", "payment_date",
         "amount", "payment_method", "approver"]]
    vendor_truth = vendors[["vendor_id", "planted_risky"]]
    return ledger, truth, vendor_truth


if __name__ == "__main__":
    ledger, truth, vtruth = generate()
    ledger.to_csv("data/transactions.csv", index=False)
    truth.to_csv("data/ground_truth.csv", index=False)
    vtruth.to_csv("data/ground_truth_vendors.csv", index=False)
    print(ledger.shape, truth.anomaly_type.value_counts().to_dict())
