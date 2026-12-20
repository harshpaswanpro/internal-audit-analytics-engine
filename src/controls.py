"""The four audit control tests. None of them read the ground-truth labels."""
import numpy as np
import pandas as pd
from scipy.stats import chisquare

BENFORD = np.log10(1 + 1 / np.arange(1, 10))      # expected first-digit shares


def flag_duplicates(df, window_days=7):
    """Control 1 - duplicate payments.
    A payment is flagged when an EARLIER payment to the same vendor had either
    the same amount within `window_days`, or the same invoice number."""
    d = df.sort_values(["payment_date", "txn_id"])
    prev = d.groupby(["vendor_id", "amount"])["payment_date"].shift(1)
    same_amount = (d["payment_date"] - prev).dt.days <= window_days
    same_invoice = d.duplicated(["vendor_id", "invoice_no"], keep="first")
    return (same_amount | same_invoice).reindex(df.index)


def flag_threshold(df, limit=50_000, band=0.05):
    """Control 2 - threshold avoidance (payments sitting just under the approval limit)."""
    return (df["amount"] >= limit * (1 - band)) & (df["amount"] < limit)


def flag_weekend(df):
    """Control 4 - payments posted on Saturday/Sunday."""
    return df["payment_date"].dt.dayofweek >= 5


def first_digit(amounts):
    a = np.asarray(amounts, dtype=float)
    return (a / 10 ** np.floor(np.log10(a))).astype(int)


def benford_overall(df):
    """Control 3a - Benford's Law first-digit test on the whole ledger."""
    digits = first_digit(df["amount"])
    obs = np.bincount(digits, minlength=10)[1:]
    n = obs.sum()
    chi2, p = chisquare(obs, BENFORD * n)
    mad = np.abs(obs / n - BENFORD).mean()
    table = pd.DataFrame({"digit": range(1, 10), "observed_share": obs / n,
                          "expected_share": BENFORD, "count": obs})
    return table, {"chi2": float(chi2), "p_value": float(p), "mad": float(mad), "n": int(n)}


def benford_mad_by_vendor(df):
    """Control 3b - Mean Absolute Deviation from Benford, per vendor."""
    def mad(s):
        obs = np.bincount(first_digit(s), minlength=10)[1:] / len(s)
        return np.abs(obs - BENFORD).mean()
    return df.groupby("vendor_id")["amount"].apply(mad).rename("benford_mad")


def run_all(df, limit=50_000):
    out = df.copy()
    out["flag_duplicate"] = flag_duplicates(df)
    out["flag_threshold"] = flag_threshold(df, limit)
    out["flag_weekend"] = flag_weekend(df)
    return out
