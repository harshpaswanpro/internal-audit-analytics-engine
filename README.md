# Just under the limit

15,350 payments went to 80 vendors. 350 of them have a problem. Where should an auditor look first?

**Short answer: two short tests find all 350, with 39 false alarms. To find the risky vendors, ask how often a vendor is flagged and not how many times: that finds 14 of 14, against 11 of 14.**

**[▶ Check ten payments](https://harshpaswanpro.github.io/internal-audit-analytics-engine/)** · **[See all my projects](https://harshpaswanpro.github.io/)**

[![A desk at night: a violet lamp, a payment slip and a ledger page](assets/desk.jpg)](https://harshpaswanpro.github.io/internal-audit-analytics-engine/)

It is late, and ten payments wait for your stamp. Some were paid twice. Some stop just short of a second signature. Pay, or hold?

> The ledger is **synthetic**. I built it and hid the problems, so every result can be checked.

## What I found

| Test | What it asks | Found | False alarms |
|---|---|---|---|
| Paid twice | Same vendor, same amount, within 7 days | 150 of 150 | 4 |
| Under the limit | Within 5% below the ₹50,000 approval limit | 200 of 200 | 35 |
| Weekend | Posted on a Saturday or Sunday | 463 flags, proves nothing here | |
| First digits (Benford) | Do the numbers look natural? | The whole ledger does | |

- **A pile builds up under the line.** 241 payments sit between ₹47,000 and ₹50,000. The ₹3,000 on either side hold 57 and 45.
- **Counting flags blames busy vendors.** The number of flags follows the number of payments (correlation 0.72). The rate does not (-0.18).

## How it is built

| Path | What it does |
|---|---|
| `src/generate_data.py` | Builds the ledger and keeps the answers in a separate file |
| `src/controls.py` | The four tests. They never see the answers |
| `src/risk_score.py` | Scores vendors by rate |
| `main.py` | Runs everything and draws the charts |
| `export_game.py`, `web/` | Picks real rows for the game, and the 3D desk in three.js |

```
pip install -r requirements.txt pytest
python main.py && pytest -q
npm install && npm run build
```

## Be careful

- I wrote both the problems and the tests, so 350 of 350 checks the code. It is not a promise for a real ledger.
- A payment just under a limit proves nothing. It is a reason to ask.

By Harsh Paswan.
