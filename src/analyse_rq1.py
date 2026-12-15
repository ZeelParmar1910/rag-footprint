"""RQ1 analysis: chunk size and overlap against storage, build cost and retrieval quality.

Only reads result files, so it can run on any computer:
    python src/analyse_rq1.py

Inputs
    results/hits/bge-small_<size>_<overlap%>.csv   quality, one row per question
    results/index_info.csv                         storage (vectors + chunk text)
    results/run_log.csv                            block "A", status "ok": timed repeats
    results/retrieval_latency.csv                  block "A": latency per repeat

Outputs (results/rq1/)
    rq1_quality.csv     hit rates, paired-bootstrap 95% ranges, Holm p-values, verdicts
    rq1_resources.csv   median / min / max over the timed repeats, % change from baseline
    rq1_summary.csv     one row per setup, the columns used in the report
    rq1_summary.md      the same table in Markdown
    rq1_storage_vs_quality.png

Method (PROTOCOL.md section 9)
    Quality is deterministic, so setups are compared with the baseline (512 tokens, 10%)
    on the same questions with a paired bootstrap: 10,000 resamples, seed 42.
    Each per-question difference is -1, 0 or +1, so resampling the questions is the same
    as drawing the counts of those three values from a multinomial; we draw the counts
    directly, which is exact and fast.
    Verdict: "big loss" if the whole 95% range is more than 2 points below the baseline,
    "within limits" if the whole range is above that limit, otherwise "unclear".
    P-values (null: no difference) are Holm-adjusted across the 11 comparisons per metric.
    Resource numbers: median over repeats, min and max as the range, % change of the
    median from the baseline median. CPU energy is measured, RAM energy is an estimate
    (10 W x time); they stay in separate columns.
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

MODEL = "bge-small"
SIZES = [128, 256, 512, 1024]
OVERLAPS = [0.0, 0.1, 0.2]
BASE = (512, 0.1)
METRICS = {"strict_4": "Hit rate at 4 chunks",
           "strict_budget": "Hit rate at the 2,048-token budget"}
LIMIT_PP = 2.0          # "big loss" limit in percentage points, fixed in the protocol
N_BOOT = 10_000
SEED = 42
RES = pathlib.Path("results")
OUT = RES / "rq1"


# ---------------------------------------------------------------- quality

def load_hits(size, overlap):
    path = RES / "hits" / f"{MODEL}_{size}_{int(round(overlap * 100))}.csv"
    return pd.read_csv(path).set_index("qid").sort_index()


def paired_bootstrap(setup, base, rng):
    """Difference in hit rate (setup - baseline) in percentage points:
    observed value, 95% range and two-sided p-value for 'no difference'."""
    d = setup.to_numpy() - base.to_numpy()
    n = len(d)
    p_cat = np.array([(d == -1).sum(), (d == 0).sum(), (d == 1).sum()]) / n
    counts = rng.multinomial(n, p_cat, size=N_BOOT)
    boot = 100 * (counts[:, 2] - counts[:, 0]) / n
    obs = 100 * d.mean()
    lo, hi = np.percentile(boot, [2.5, 97.5])
    # shift the bootstrap distribution to the null (mean 0) and count as-extreme values
    p = (1 + np.sum(np.abs(boot - obs) >= abs(obs))) / (N_BOOT + 1)
    return obs, lo, hi, p


def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def verdict(lo, hi):
    if hi < -LIMIT_PP:
        return "big loss"
    if lo >= -LIMIT_PP:
        return "within limits"
    return "unclear"


def quality_table():
    rng = np.random.default_rng(SEED)
    rng_bars = np.random.default_rng(SEED + 1)   # separate stream: the paired ranges stay unchanged
    base = load_hits(*BASE)
    rows = []
    for size in SIZES:
        for ov in OVERLAPS:
            hits = load_hits(size, ov)
            if not hits.index.equals(base.index):
                raise ValueError(f"{size}/{ov}: question ids differ from the baseline")
            row = {"chunk_size": size, "overlap": ov, "n_questions": len(hits)}
            for m in METRICS:
                row[f"{m}_pct"] = 100 * hits[m].mean()
                row[f"lenient_{m.split('_', 1)[1]}_pct"] = 100 * hits["lenient_" + m.split("_", 1)[1]].mean()
                row[f"{m}_tokens"] = hits["tokens_" + m.split("_", 1)[1]].mean()
                # 95% bootstrap range of this setup's own hit rate (error bars in the plot)
                n, hit = len(hits), hits[m].sum()
                boot = 100 * rng_bars.binomial(n, hit / n, size=N_BOOT) / n
                row[f"{m}_ci_lo"], row[f"{m}_ci_hi"] = np.percentile(boot, [2.5, 97.5])
                if (size, ov) == BASE:
                    row.update({f"{m}_diff_pp": 0.0, f"{m}_lo_pp": np.nan,
                                f"{m}_hi_pp": np.nan, f"{m}_p": np.nan,
                                f"{m}_verdict": "baseline"})
                else:
                    obs, lo, hi, p = paired_bootstrap(hits[m], base[m], rng)
                    row.update({f"{m}_diff_pp": obs, f"{m}_lo_pp": lo, f"{m}_hi_pp": hi,
                                f"{m}_p": p, f"{m}_verdict": verdict(lo, hi)})
            rows.append(row)
    q = pd.DataFrame(rows)
    for m in METRICS:
        mask = q[f"{m}_p"].notna()
        q.loc[mask, f"{m}_p_holm"] = holm(q.loc[mask, f"{m}_p"])
    return q


# ---------------------------------------------------------------- storage and resources

def storage_table():
    info = pd.read_csv(RES / "index_info.csv")
    info = info[info["embed_model"] == MODEL].copy()
    info["index_mb"] = info["vectors_mb"] + info["text_mb"]
    return info[["chunk_size", "overlap", "n_chunks", "vectors_mb", "text_mb", "index_mb",
                 "truncated_fraction"]]


def resource_table():
    """Median, min, max over the timed repeats (block A, status ok)."""
    log = pd.read_csv(RES / "run_log.csv")
    log = log[(log["block"] == "A") & (log["status"] == "ok")].copy()
    if log.empty:
        return None
    log["cpu_wh"] = log["cpu_energy_kwh"] * 1000
    log["ram_wh"] = log["ram_energy_kwh"] * 1000
    keys = ["chunk_size", "overlap"]
    parts = []
    for stage, label in [("index", "build"), ("retrieve", "query")]:
        s = log[log["stage"] == stage]
        g = s.groupby(keys).agg(
            **{f"{label}_repeats": ("duration_s", "size")},
            **{f"{label}_{c}_{f}": (c, f) for c in ["duration_s", "cpu_wh", "ram_wh"]
               for f in ["median", "min", "max"]},
            **{f"{label}_peak_ram_gb_median": ("peak_ram_gb", "median")})
        parts.append(g)
    res = pd.concat(parts, axis=1).reset_index()
    res["chunk_size"] = res["chunk_size"].astype(int)

    lat = pd.read_csv(RES / "retrieval_latency.csv")
    lat = lat[(lat["block"] == "A") & (lat["embed_model"] == MODEL)]
    if not lat.empty:
        lat = lat.groupby(keys).agg(latency_median_ms=("median_ms", "median"),
                                    latency_p95_ms=("p95_ms", "median")).reset_index()
        res = res.merge(lat, on=keys, how="left")
    return res


def pct_change(df, col):
    base = df.loc[(df["chunk_size"] == BASE[0]) & (np.isclose(df["overlap"], BASE[1])), col]
    if base.empty or pd.isna(base.iloc[0]) or base.iloc[0] == 0:
        return pd.Series(np.nan, index=df.index)
    return 100 * (df[col] - base.iloc[0]) / base.iloc[0]


# ---------------------------------------------------------------- outputs

def fmt_range(med, lo, hi, nd=1):
    if pd.isna(med):
        return "pending"
    return f"{med:.{nd}f} ({lo:.{nd}f}-{hi:.{nd}f})"


def summary(q, st, res):
    s = st.merge(q, on=["chunk_size", "overlap"])
    s["index_mb_change_pct"] = pct_change(s, "index_mb")
    if res is not None:
        s = s.merge(res, on=["chunk_size", "overlap"], how="left")
        for c in ["build_duration_s_median", "build_cpu_wh_median", "query_duration_s_median",
                  "query_cpu_wh_median"]:
            s[c.replace("_median", "_change_pct")] = pct_change(s, c)
    return s.sort_values(["chunk_size", "overlap"]).reset_index(drop=True)


def markdown(s):
    def diff(r, m):
        if r[f"{m}_verdict"] == "baseline":
            return "baseline"
        return f"{r[f'{m}_diff_pp']:+.2f} [{r[f'{m}_lo_pp']:+.2f}, {r[f'{m}_hi_pp']:+.2f}]"

    has_res = "build_duration_s_median" in s
    head = ["Chunk size", "Overlap", "Chunks", "Index (MB)", "vs base",
            "Hit@4 (%)", "Diff vs base, 95% range (pp)", "Verdict",
            "Hit@budget (%)", "Diff vs base, 95% range (pp)", "Verdict"]
    if has_res:
        head += ["Build time s, median (min-max)", "Build CPU Wh (measured)", "CPU vs base",
                 "Build RAM Wh (estimate)", "Query latency median (ms)"]
    lines = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    for _, r in s.iterrows():
        cells = [f"{r.chunk_size:,}", f"{int(round(r.overlap * 100))}%", f"{int(r.n_chunks):,}",
                 f"{r.index_mb:.2f}", f"{r.index_mb_change_pct:+.0f}%",
                 f"{r.strict_4_pct:.2f}", diff(r, "strict_4"), r.strict_4_verdict,
                 f"{r.strict_budget_pct:.2f}", diff(r, "strict_budget"), r.strict_budget_verdict]
        if has_res:
            cells += [fmt_range(r.get("build_duration_s_median"), r.get("build_duration_s_min"),
                                r.get("build_duration_s_max")),
                      fmt_range(r.get("build_cpu_wh_median"), r.get("build_cpu_wh_min"),
                                r.get("build_cpu_wh_max"), 3),
                      "pending" if pd.isna(r.get("build_cpu_wh_change_pct"))
                      else f"{r.build_cpu_wh_change_pct:+.0f}%",
                      fmt_range(r.get("build_ram_wh_median"), r.get("build_ram_wh_min"),
                                r.get("build_ram_wh_max"), 3),
                      "pending" if pd.isna(r.get("latency_median_ms")) else f"{r.latency_median_ms:.1f}"]
        lines.append("| " + " | ".join(cells) + " |")
    note = ("\nStrict hit, bge-small-en-v1.5, all 10,570 SQuAD v1.1 dev questions. "
            f"Ranges: paired bootstrap, {N_BOOT:,} resamples, seed {SEED}. "
            f"Big loss = more than {LIMIT_PP:.0f} points below the baseline (512 tokens, 10%). "
            "Index size = vectors + chunk text. Time and energy: median (min-max) over 10 timed "
            "repeats. CPU energy is measured (processor counters, RAPL via Windows EMI); "
            "only RAM energy is an estimate (fixed 10 W x run time). Query latency is per question, "
            "from the 1,000-question timed sample.\n")
    return "\n".join(lines) + "\n" + note


# Categorical slots 1-3 of the reference palette (validated all-pairs for scatter);
# marker shape is a second encoding so overlap never relies on colour alone.
SERIES = {0.0: ("#257de0", "o", "0% overlap"),
          0.1: ("#f47230", "s", "10% overlap"),
          0.2: ("#00b894", "^", "20% overlap")}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def plot(s, path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharex=True)
    base = s[(s.chunk_size == BASE[0]) & np.isclose(s.overlap, BASE[1])].iloc[0]
    for ax, m in zip(axes, METRICS):
        for ov, (color, marker, label) in SERIES.items():
            d = s[np.isclose(s.overlap, ov)].sort_values("index_mb")
            ax.plot(d.index_mb, d[f"{m}_pct"], color=color, lw=2, alpha=0.5, zorder=2)
            ax.errorbar(d.index_mb, d[f"{m}_pct"],
                        yerr=[d[f"{m}_pct"] - d[f"{m}_ci_lo"], d[f"{m}_ci_hi"] - d[f"{m}_pct"]],
                        fmt="none", ecolor=color, elinewidth=1.5, capsize=3, zorder=2.5)
            ax.scatter(d.index_mb, d[f"{m}_pct"], s=60, color=color, marker=marker,
                       edgecolor="white", linewidth=1.5, label=label, zorder=3)
        # chunk-size labels, once per size, next to the 0% point; 512 sits left so the
        # baseline marker and the other lines never cover it
        for size in SIZES:
            r = s[(s.chunk_size == size) & np.isclose(s.overlap, 0.0)].iloc[0]
            dx, ha = (-10, "right") if size == 512 else (9, "left")
            ax.annotate(f"{size}", (r.index_mb, r[f"{m}_pct"]), textcoords="offset points",
                        xytext=(dx, 2 if size == 512 else -3), ha=ha,
                        va="bottom" if size == 512 else "top", fontsize=9, color=INK2)
        ax.scatter([base.index_mb], [base[f"{m}_pct"]], s=220, facecolor="none",
                   edgecolor=INK, linewidth=1.2, zorder=4, label="baseline (512, 10%)")
        limit = base[f"{m}_pct"] - LIMIT_PP
        ax.axhline(limit, color=INK2, ls="--", lw=1)
        ax.annotate(f"big-loss limit ({LIMIT_PP:.0f} points below baseline)",
                    (ax.get_xlim()[1], limit), textcoords="offset points", xytext=(-4, -12),
                    ha="right", fontsize=8.5, color=INK2)
        ax.set_title(METRICS[m], fontsize=11, color=INK, loc="left")
        ax.set_xlabel("Index size on disk, MB (vectors + chunk text)", color=INK2)
        ax.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for sp in ["top", "right"]:
            ax.spines[sp].set_visible(False)
        for sp in ["left", "bottom"]:
            ax.spines[sp].set_color("#bbbbbb")
        ax.tick_params(colors=INK2)
    axes[0].set_ylabel("Strict hit rate (%)", color=INK2)
    fig.text(0.01, 0.005, "Error bars: 95% bootstrap range of each hit rate (10,000 resamples). "
             "Index size is exact.", fontsize=8.5, color=INK2)
    axes[0].legend(frameon=False, fontsize=9, loc="lower right", title="Grey numbers: chunk size",
                   title_fontsize=8.5)
    fig.suptitle("RQ1: storage against retrieval quality, 12 chunk setups (bge-small, 10,570 questions)",
                 fontsize=12, color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    q = quality_table()
    st = storage_table()
    res = resource_table()
    s = summary(q, st, res)

    q.to_csv(OUT / "rq1_quality.csv", index=False, float_format="%.4f")
    if res is not None:
        res.to_csv(OUT / "rq1_resources.csv", index=False, float_format="%.6f")
    s.to_csv(OUT / "rq1_summary.csv", index=False, float_format="%.6f")
    (OUT / "rq1_summary.md").write_text(markdown(s), encoding="utf-8")
    plot(s, OUT / "rq1_storage_vs_quality.png")

    print(markdown(s))
    if res is None:
        print("Timed runs (block A) not in run_log.csv yet: time and energy columns are left out.")
    else:
        n = res["build_repeats"]
        print(f"Timed repeats per setup: min {n.min()}, max {n.max()} (protocol: 10).")
    print(f"Written to {OUT}/")


if __name__ == "__main__":
    main()
