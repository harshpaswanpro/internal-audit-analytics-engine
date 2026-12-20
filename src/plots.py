"""All charts for the project."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAVY, RED, TEAL, GREY, AMBER = "#1f3a5f", "#c0392b", "#16a085", "#b0b7bf", "#e67e22"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "font.size": 10})


def _save(fig, path):
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def threshold_spike(df, limit, band, path):
    fig, ax = plt.subplots(figsize=(8, 4))
    lo, hi = 30_000, 70_000
    bins = np.arange(lo, hi + 1000, 1000)
    n, edges, patches = ax.hist(df.amount[(df.amount >= lo) & (df.amount < hi)], bins=bins, color=GREY, edgecolor="white")
    for left, p in zip(edges[:-1], patches):
        if limit * (1 - band) <= left < limit:
            p.set_facecolor(RED)
    ax.axvline(limit, color=NAVY, ls="--", lw=1.5)
    ax.text(limit + 400, ax.get_ylim()[1] * 0.92, "Approval limit\n50,000", color=NAVY, va="top")
    ax.set_xlabel("Payment amount"); ax.set_ylabel("Number of payments")
    ax.set_title("Payments bunch just below the approval limit")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x/1000:.0f}k"))
    _save(fig, path)


def benford(table, stats, path):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(table.digit, table.observed_share * 100, color=NAVY, label="Observed", width=0.7)
    ax.plot(table.digit, table.expected_share * 100, "o-", color=RED, label="Benford expected")
    ax.set_xticks(table.digit); ax.set_xlabel("Leading digit"); ax.set_ylabel("% of payments")
    ax.set_title("Benford's Law: first-digit distribution")
    ax.legend(frameon=False)
    ax.text(0.98, 0.62, f"n = {stats['n']:,}\nMAD = {stats['mad']:.4f}\nchi-square p = {stats['p_value']:.3f}",
            transform=ax.transAxes, ha="right", va="top", bbox=dict(boxstyle="round", fc="white", ec=GREY))
    _save(fig, path)


def detection_summary(res, path):
    """res: {'Duplicate payments': (injected, caught, false_pos), ...}"""
    fig, ax = plt.subplots(figsize=(7.5, 4))
    labels = list(res); x = np.arange(len(labels)); w = 0.25
    inj, hit, fp = (np.array([res[k][i] for k in labels]) for i in range(3))
    for off, vals, col, name in [(-w, inj, GREY, "Injected"), (0, hit, TEAL, "Detected"), (w, fp, AMBER, "Extra flags (not injected)")]:
        b = ax.bar(x + off, vals, w, color=col, label=name)
        ax.bar_label(b, padding=2)
    ax.set_xticks(x, labels); ax.set_ylabel("Payments")
    ax.set_title("Control-test detection vs. injected anomalies"); ax.legend(frameon=False)
    ax.set_ylim(0, max(inj.max(), hit.max()) * 1.2)
    _save(fig, path)


def top_vendors(v, path, k=15):
    top = v.head(k).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.5))
    left = np.zeros(len(top))
    for col, name, c in [("pts_duplicate", "Duplicate rate (40%)", RED), ("pts_threshold", "Threshold rate (40%)", AMBER),
                         ("pts_benford", "Benford deviation (10%)", NAVY), ("pts_weekend", "Weekend rate (10%)", TEAL)]:
        ax.barh(top.vendor_id, top[col], left=left, color=c, label=name); left += top[col].to_numpy()
    for y, s in enumerate(top.risk_score):
        ax.text(s + 0.8, y, f"{s:.1f}", va="center")
    ax.set_xlabel("Risk score (0-100)"); ax.set_title(f"Top {k} vendors by volume-normalised risk score")
    ax.legend(frameon=False, loc="lower right")
    _save(fig, path)


def normalisation(v, path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharex=True)
    for ax, col, title in [(axes[0], "raw_flag_count", "Raw flag count"), (axes[1], "risk_score", "Volume-normalised risk score")]:
        for risky, c, lab in [(False, GREY, "Other vendors"), (True, RED, "Planted high-risk vendors")]:
            d = v[v.planted_risky == risky]
            ax.scatter(d.n_txns, d[col], c=c, label=lab, s=35, edgecolor="white", lw=0.5)
        rho = v.n_txns.corr(v[col], method="spearman")
        ax.set_xscale("log"); ax.set_xlabel("Vendor payment volume (log scale)")
        ax.set_title(f"{title}\nSpearman vs volume = {rho:.2f}")
    axes[0].set_ylabel("Flags"); axes[1].set_ylabel("Score"); axes[1].legend(frameon=False)
    _save(fig, path)
