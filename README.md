[README.md](https://github.com/user-attachments/files/36615079/README.md)
<h1 align="center">🔍 Internal Audit Analytics Engine</h1>

<p align="center">
  A Python audit-analytics pipeline that runs four control tests on a synthetic accounts-payable ledger
  and ranks vendors with a volume-normalised risk score.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/pandas-analysis-150458?logo=pandas&logoColor=white" alt="pandas">
  <img src="https://img.shields.io/badge/SciPy-statistics-8CAAE6?logo=scipy&logoColor=white" alt="SciPy">
  <img src="https://img.shields.io/badge/Detection%20recall-350%2F350-brightgreen" alt="Recall">
</p>

---

## 📌 Table of Contents
1. [Overview](#-overview)
2. [Key Results](#-key-results)
3. [Project Structure](#-project-structure)
4. [How It Works](#-how-it-works)
5. [Visual Results](#-visual-results)
6. [Vendor Risk Score](#-vendor-risk-score)
7. [How to Run](#-how-to-run)
8. [Limitations & Next Steps](#-limitations--next-steps)

---

## 🔎 Overview
Internal audit teams cannot manually review every payment. This project shows how analytics can
focus their effort:

1. Generate a realistic **synthetic ledger** (15,350 payments, 80 vendors) with **350 known anomalies** hidden inside.
2. Run **four control tests** that never see the answer key.
3. **Validate** the tests against the injected anomalies (recall *and* precision).
4. Roll results up into a **vendor risk score** that ranks vendors for audit follow-up without favouring high-volume vendors.

> All data is synthetic. No real company or vendor information is used.

## 🏆 Key Results

| Metric | Result |
|---|---|
| Payments / vendors | 15,350 / 80 |
| Injected anomalies | 350 (150 duplicate payments + 200 payments just under the 50,000 approval limit) |
| **Recall** | **350 / 350 (100%)** — all injected anomalies detected |
| Precision | 90% (39 extra flags, all naturally occurring look-alikes: 4 duplicates, 35 near-limit payments) |
| Benford's Law (whole ledger) | MAD 0.0026 → close conformity; small excess of digit 4 |
| Weekend postings flagged | 463 |
| Vendor ranking | 14 / 14 planted high-risk vendors in the top 14 by risk score (vs. 11 / 14 by raw flag count) |
| Volume bias | Spearman correlation with volume: **0.72** for raw flag counts → **−0.18** for the risk score |

## 📂 Project Structure

```text
internal-audit-analytics-engine/
├── data/
│   ├── transactions.csv             # Synthetic ledger (what the audit tests see)
│   ├── ground_truth.csv             # Which payments were injected (validation only)
│   └── ground_truth_vendors.csv     # Which vendors were planted as high-risk (validation only)
├── src/
│   ├── __init__.py
│   ├── generate_data.py             # Synthetic ledger + anomaly injection
│   ├── controls.py                  # The four control tests
│   ├── risk_score.py                # Volume-normalised weighted vendor score
│   └── plots.py                     # All charts
├── outputs/
│   ├── charts/
│   │   ├── threshold_spike.png
│   │   ├── benford.png
│   │   ├── detection_summary.png
│   │   ├── top_vendors.png
│   │   └── volume_normalisation.png
│   ├── flagged_transactions.csv     # Every payment flagged as duplicate / near-limit
│   ├── vendor_risk_scores.csv       # All 80 vendors, scored, ranked and tiered
│   ├── benford_table.csv            # Observed vs expected first-digit shares
│   └── summary.json                 # Machine-readable validation results
├── main.py                          # Runs the whole pipeline
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ How It Works

```mermaid
flowchart LR
    A[Synthetic ledger<br/>15,350 payments] --> B{4 control tests}
    B --> B1[Duplicate payments]
    B --> B2[Threshold avoidance]
    B --> B3[Benford's Law]
    B --> B4[Weekend postings]
    B1 & B2 & B3 & B4 --> C[Per-vendor rates<br/>flags ÷ payments]
    C --> D[Weighted risk score<br/>40 / 40 / 10 / 10]
    D --> E[Ranked vendor list<br/>for audit follow-up]
    B1 & B2 -.-> V[Validate vs.<br/>ground truth]
```

### The four control tests
| # | Test | Rule |
|---|---|---|
| 1 | **Duplicate payments** | A payment is flagged if an earlier payment to the same vendor had the same amount within 7 days, or the same invoice number. |
| 2 | **Threshold avoidance** | Amount lies within 5% below the 50,000 approval limit (47,500 – 49,999.99). |
| 3 | **Benford's Law** | Compares the first-digit distribution to the expected log distribution (chi-square + Mean Absolute Deviation), for the whole ledger and per vendor. |
| 4 | **Weekend postings** | Payments posted on a Saturday or Sunday. |

### How the data is generated
- Vendor payment volumes follow a skewed, Zipf-like pattern (the biggest vendor has ~30x the payments of the smallest).
- Legitimate amounts are log-normal with vendor-specific sizes, which naturally follows Benford's Law.
- **14 vendors** are secretly "high-risk": they receive the 150 duplicates (copies of real payments, 0–5 days later),
  and 12 of them receive the 200 just-under-limit payments. They also post slightly more on weekends.
- The ground-truth files are only used **after** the tests run, to measure how well they did.

## 📊 Visual Results

### Payments cluster just below the approval limit
![Threshold spike](outputs/charts/threshold_spike.png)

### Detection vs. injected anomalies
![Detection summary](outputs/charts/detection_summary.png)

### Benford's Law first-digit test
![Benford](outputs/charts/benford.png)

## 🎯 Vendor Risk Score

Raw flag counts are misleading: a vendor with 1,500 payments will always have more flags than one with 80.
The score therefore uses **rates** (flags ÷ payments), scales each to 0–1, and applies weights:

```text
risk_score = 100 × ( 0.40 × duplicate_rate
                   + 0.40 × threshold_rate
                   + 0.10 × Benford deviation (MAD)
                   + 0.10 × weekend_rate )          # each term min-max scaled across vendors
```

Tiers (adjustable): **High** ≥ 20, **Medium** 10–20, **Low** < 10.

![Top vendors](outputs/charts/top_vendors.png)

### Why normalise by volume?
On the left, raw flag counts rise with vendor size, so large clean vendors outrank some risky ones.
On the right, the risk score is independent of volume.

![Volume normalisation](outputs/charts/volume_normalisation.png)

## 🚀 How to Run

```bash
# 1. Clone
git clone https://github.com/harshpaswanpro/internal-audit-analytics-engine.git
cd internal-audit-analytics-engine

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run everything (data → tests → scoring → charts)
python main.py
```
The pipeline is seeded (`SEED = 42`), so results are identical on every run.

## ⚠️ Limitations & Next Steps
- **Synthetic data:** perfect recall on injected anomalies shows the tests work as designed, not that they will
  perform identically on real ledgers, where fraud is subtler and data is messier.
- **False positives:** legitimate payments can land just under a limit or repeat an amount; flags are
  *leads for review*, not conclusions. Precision here is 90%.
- **Benford per vendor** is noisy for vendors with few payments, which is why it carries only 10% weight.
- **Next steps:** split-invoice detection (several sub-limit payments to one vendor in a short window),
  fuzzy invoice matching, approver-level analysis, a Power BI / Streamlit dashboard.

---
<p align="center">Built by <a href="https://github.com/harshpaswanpro">Harsh Paswan</a></p>
