"""RQ3 analysis: retrieval depth (k) against tokens, answer time, CPU energy and answer quality.

Only reads result files, so it can run on any computer:
    python src/analyse_rq3.py                      block C (the real results)
    python src/analyse_rq3.py --block C-pilot      test on pilot 1 (planning only, not results)
    python src/analyse_rq3.py --block C-pilot2     test on pilot 2
    python src/analyse_rq3.py --error-k 3          read the 20 wrong answers at k = 3 instead of 4

Setups: bge-small, 512-token chunks, 10% overlap, k = 1, 3, 4, 5, 10, and the
no-retrieval control. k = 4 is the baseline. (The other embedding models at k = 4 are RQ2.)

Inputs
    results/generation/<block>_<model>_k<k>_r<repeat>.csv   one row per question
    results/run_log.csv                                     load, retrieve and generate rows
    results/hits/bge-small_512_10.csv                       strict hit per question and k

Outputs (results/rq3/ for block C, results/rq3/<block>/ for pilots)
    rq3_summary.csv / rq3_summary.md   one row per setup
    rq3_quality.csv                    paired bootstrap against k = 4 for EM, F1, reference inside
    rq3_timed_repeats.csv              answer time and CPU energy in timed repeats 1-4 (block C only)
    rq3_smallest_k.csv                 every k against the best k; smallest k within the limit
    rq3_error_cases.csv                20 wrong answers to read, with a category hint
    rq3_tokens_vs_quality.png, rq3_energy_vs_quality.png

Method (PROTOCOL.md sections 8 and 9)
    Quality: exact match and F1 (official SQuAD rules, from the generation files) and
    "reference inside answer" (a normalised reference answer appears inside the normalised
    generated answer), computed here from the saved answers. Each setup is compared with
    k = 4 on the same questions with a paired bootstrap (10,000 resamples, seed 42);
    p-values Holm-adjusted. Verdict: "big loss" if the whole 95% range of the F1 difference
    is more than 3 points below k = 4, "within limits" if the whole range is above that,
    otherwise "unclear".
    Cost per question: prompt tokens, answer time (from the files), and measured CPU energy
    (generate rows of run_log.csv divided by the questions answered). RAM energy is an
    estimate (10 W x time) and is reported separately. Retrieval and generation are query
    costs; they are shown in separate columns and only added in a column that says so.
    Model loading is a one-time cost and is not included per question.
    Block C energy per question is the median of 5 measurements (full pass and timed
    repeats 1 to 4), with minimum and maximum; PROTOCOL.md section 9.
    Smallest k: the best k is the retrieval setup with the highest F1; every k is compared
    with it in the same way as against k = 4, and the smallest k whose verdict is "within
    limits" is reported, together with the smallest k without a "big loss".
"""
import argparse
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scoring import normalize_answer   # same normalisation as EM and F1

MODEL = "bge-small"
KS = [1, 3, 4, 5, 10]
BASE_K = 4
SETUPS = [("none", 0)] + [(MODEL, k) for k in KS]
F1_LIMIT = 3.0        # points, fixed in PROTOCOL.md section 9
N_BOOT = 10_000
SEED = 42
N_ERRORS = 20
RES = pathlib.Path("results")
GEN = RES / "generation"


def label(model, k):
    return "no retrieval" if k == 0 else f"k = {k}"


# ---------------------------------------------------------------- loading

def load_answers(block, model, k, repeat=0):
    path = GEN / f"{block}_{model}_k{k}_r{repeat}.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path)
    df["references"] = df["references"].apply(json.loads)
    norm = df["answer"].fillna("").map(normalize_answer)
    df["ref_inside"] = [int(any(normalize_answer(r) and normalize_answer(r) in a for r in refs))
                        for refs, a in zip(df["references"], norm)]
    df["em"] = df["em"].astype(float)
    df["f1"] = df["f1"].astype(float)
    return df.set_index("qid").sort_index()


def energy_per_question(log, block, model, k, repeat=0):
    """CPU and RAM energy (Wh) and duration per question for the retrieve and generate stages.
    Resumed runs are logged as <block>-resume; their rows are added to the first part."""
    rows = log[log["block"].isin([block, block + "-resume"]) & (log["status"] == "ok")
               & (log["embed_model"] == model) & (log["top_k"] == k) & (log["repeat"] == repeat)]
    out = {}
    for stage in ["retrieve", "generate"]:
        s = rows[rows["stage"] == stage]
        n = s["n_questions"].sum()
        if s.empty or n == 0:
            out.update({f"{stage}_cpu_wh_q": np.nan, f"{stage}_ram_wh_q": np.nan,
                        f"{stage}_s_q": np.nan})
            continue
        out[f"{stage}_cpu_wh_q"] = 1000 * s["cpu_energy_kwh"].sum() / n
        out[f"{stage}_ram_wh_q"] = 1000 * s["ram_energy_kwh"].sum() / n
        out[f"{stage}_s_q"] = s["duration_s"].sum() / n
        out[f"{stage}_resumed"] = bool((s["block"] == block + "-resume").any())
    return out


# ---------------------------------------------------------------- statistics

def paired_bootstrap(x, y, rng):
    """Mean of x - y in points (x, y on a 0-1 scale), 95% range and two-sided p-value."""
    d = 100 * (np.asarray(x) - np.asarray(y))
    idx = rng.integers(0, len(d), size=(N_BOOT, len(d)))
    boot = d[idx].mean(axis=1)
    obs = d.mean()
    lo, hi = np.percentile(boot, [2.5, 97.5])
    p = (1 + np.sum(np.abs(boot - obs) >= abs(obs))) / (N_BOOT + 1)
    return obs, lo, hi, p


def mean_range(x, rng):
    x = 100 * np.asarray(x, dtype=float)
    boot = x[rng.integers(0, len(x), size=(N_BOOT, len(x)))].mean(axis=1)
    return np.percentile(boot, [2.5, 97.5])


def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    adj, running = np.empty(len(p)), 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def verdict(lo, hi):
    if hi < -F1_LIMIT:
        return "big loss"
    if lo >= -F1_LIMIT:
        return "within limits"
    return "unclear"


# ---------------------------------------------------------------- tables

def build(block):
    log = pd.read_csv(RES / "run_log.csv")
    answers = {k: load_answers(block, m, k) for m, k in SETUPS}
    missing = [label(m, k) for m, k in SETUPS if answers[k] is None]
    if missing:
        sys.exit(f"Missing generation files for block {block}: {', '.join(missing)}. "
                 f"Files present: {sorted(p.name for p in GEN.glob(block + '_*'))}")
    base = answers[BASE_K]
    for k, df in answers.items():
        if not df.index.equals(base.index):
            sys.exit(f"{label(MODEL, k)} does not have the same questions as k = 4; "
                     "is a run still incomplete?")

    rng = np.random.default_rng(SEED)
    rng_ci = np.random.default_rng(SEED + 1)
    rows = []
    for m, k in SETUPS:
        df = answers[k]
        row = {"setup": label(m, k), "model": m, "k": k, "n_questions": len(df),
               "retrieved_tokens": df["retrieved_tokens"].mean(),
               "prompt_tokens": df["prompt_tokens"].mean(),
               "generated_tokens": df["generated_tokens"].mean(),
               "answer_time_median_s": df["answer_time_s"].median(),
               "answer_time_mean_s": df["answer_time_s"].mean()}
        row.update(energy_per_question(log, block, m, k))
        row["query_cpu_wh_q_total"] = np.nansum([row["retrieve_cpu_wh_q"],
                                                 row["generate_cpu_wh_q"]])
        for metric in ["em", "f1", "ref_inside"]:
            row[f"{metric}_pct"] = 100 * df[metric].mean()
            row[f"{metric}_ci_lo"], row[f"{metric}_ci_hi"] = mean_range(df[metric], rng_ci)
            if k == BASE_K:
                row.update({f"{metric}_diff": 0.0, f"{metric}_lo": np.nan,
                            f"{metric}_hi": np.nan, f"{metric}_p": np.nan})
            else:
                obs, lo, hi, p = paired_bootstrap(df[metric], base[metric], rng)
                row.update({f"{metric}_diff": obs, f"{metric}_lo": lo, f"{metric}_hi": hi,
                            f"{metric}_p": p})
        row["verdict"] = "baseline" if k == BASE_K else verdict(row["f1_lo"], row["f1_hi"])
        rows.append(row)
    s = pd.DataFrame(rows)
    for metric in ["em", "f1", "ref_inside"]:
        mask = s[f"{metric}_p"].notna()
        s.loc[mask, f"{metric}_p_holm"] = holm(s.loc[mask, f"{metric}_p"])
    b = s[s.k == BASE_K].iloc[0]
    for c in ["prompt_tokens", "answer_time_median_s", "generate_cpu_wh_q"]:
        s[c + "_change_pct"] = 100 * (s[c] - b[c]) / b[c] if b[c] else np.nan
    return s, answers


TIMED_REPEATS = (1, 2, 3, 4)   # Stage 1: repeats 1-2; Stage 3: repeats 3-4 (PROTOCOL.md section 9)


def timed_repeats(block):
    """Block C only: the 4 timed repeats on the same 20 questions, one row per setup and repeat.
    Also checks that the answers are identical in all repeats (greedy decoding)."""
    if block != "C":
        return None
    log = pd.read_csv(RES / "run_log.csv")
    rows = []
    for m, k in SETUPS:
        first = None
        for r in TIMED_REPEATS:
            df = load_answers("C-timed", m, k, r)
            if df is None:
                print(f"Warning: timed repeat {r} missing for {label(m, k)}.")
                continue
            if first is None:
                first = df
            same = bool(df.index.equals(first.index)
                        and (df["answer"].fillna("") == first["answer"].fillna("")).all())
            e = energy_per_question(log, "C-timed", m, k, r)
            rows.append({"setup": label(m, k), "k": k, "repeat": r, "n_questions": len(df),
                         "answer_time_median_s": df["answer_time_s"].median(),
                         "generate_cpu_wh_q": e["generate_cpu_wh_q"],
                         "generate_ram_wh_q": e["generate_ram_wh_q"],
                         "answers_same_as_repeat_1": same})
    return pd.DataFrame(rows) if rows else None


def five_measurements(s, tr, block):
    """Block C only: generation energy per question as the median of 5 measurements
    (full pass + 4 timed repeats), with minimum and maximum (PROTOCOL.md section 9).
    Answer time is the median over the 4 timed repeats, which use the same 20 questions."""
    if tr is None or block != "C":
        return s
    out = []
    for _, r in s.iterrows():
        t = tr[tr.k == r.k]
        cpu = [r.generate_cpu_wh_q] + t["generate_cpu_wh_q"].tolist()
        ram = [r.generate_ram_wh_q] + t["generate_ram_wh_q"].tolist()
        cpu = [v for v in cpu if pd.notna(v)]
        ram = [v for v in ram if pd.notna(v)]
        med = float(np.median(cpu))
        out.append({"k": r.k,
                    "n_energy_measurements": len(cpu),
                    "generate_cpu_wh_q_median5": med,
                    "generate_cpu_wh_q_min5": min(cpu),
                    "generate_cpu_wh_q_max5": max(cpu),
                    "generate_cpu_spread_pct": 100 * (max(cpu) - min(cpu)) / med,
                    "generate_ram_wh_q_median5": float(np.median(ram)),
                    "timed_answer_time_median_s": t["answer_time_median_s"].median(),
                    "timed_answer_time_min_s": t["answer_time_median_s"].min(),
                    "timed_answer_time_max_s": t["answer_time_median_s"].max()})
    s = s.merge(pd.DataFrame(out), on="k", how="left")
    b = s[s.k == BASE_K].iloc[0]
    for c in ["generate_cpu_wh_q_median5", "timed_answer_time_median_s"]:
        s[c + "_change_pct"] = 100 * (s[c] - b[c]) / b[c]
    return s


def smallest_k(s, answers):
    """Smallest k whose F1 stays within the quality limit of the best k.
    The best k is the retrieval setup with the highest F1. Every k is compared with it on the
    same questions (paired bootstrap, same settings as against k = 4; Holm-adjusted p).
    'within limits': the whole 95% range of the F1 difference is above -3 points.
    'big loss': the whole range is below -3 points. Otherwise 'unclear'."""
    k_rows = s[s.k > 0]
    best_k = int(k_rows.loc[k_rows.f1_pct.idxmax(), "k"])
    best = answers[best_k]
    energy_col = ("generate_cpu_wh_q_median5" if "generate_cpu_wh_q_median5" in s.columns
                  else "generate_cpu_wh_q")
    rng = np.random.default_rng(SEED)
    rows = []
    for k in KS:
        r = s[s.k == k].iloc[0]
        if k == best_k:
            obs, lo, hi, p, v = 0.0, np.nan, np.nan, np.nan, "best k"
        else:
            obs, lo, hi, p = paired_bootstrap(answers[k]["f1"], best["f1"], rng)
            v = verdict(lo, hi)
        rows.append({"k": k, "f1_pct": r.f1_pct, "f1_diff_vs_best": obs, "f1_lo": lo,
                     "f1_hi": hi, "f1_p": p, "verdict_vs_best": v,
                     "prompt_tokens": r.prompt_tokens,
                     "generate_cpu_wh_q": r[energy_col]})
    t = pd.DataFrame(rows)
    mask = t["f1_p"].notna()
    t.loc[mask, "f1_p_holm"] = holm(t.loc[mask, "f1_p"])
    e_best = t.loc[t.k == best_k, "generate_cpu_wh_q"].iloc[0]
    t["energy_change_vs_best_pct"] = 100 * (t["generate_cpu_wh_q"] - e_best) / e_best
    ok = t[t.verdict_vs_best.isin(["best k", "within limits"])]
    not_loss = t[t.verdict_vs_best != "big loss"]
    result = {"best_k": best_k,
              "smallest_k_within_limits": int(ok.k.min()),
              "smallest_k_without_big_loss": int(not_loss.k.min())}
    return t, result


def smallest_k_markdown(t, res):
    lines = [f"\n## Smallest k within the limit of the best k\n",
             f"Best k (highest F1 among k = 1, 3, 4, 5, 10): **k = {res['best_k']}**. "
             f"Each k is compared with it on the same 200 questions (paired bootstrap, "
             f"{N_BOOT:,} resamples, seed {SEED}; limit {F1_LIMIT:.0f} F1 points).\n",
             "| k | F1 (%) | F1 diff vs best k [95% range] | Verdict vs best k | "
             "Prompt tokens | CPU Wh/question | Energy vs best k |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for _, r in t.iterrows():
        diff = ("-" if r.verdict_vs_best == "best k"
                else f"{r.f1_diff_vs_best:+.1f} [{r.f1_lo:+.1f}, {r.f1_hi:+.1f}]")
        lines.append(f"| {r.k} | {r.f1_pct:.1f} | {diff} | {r.verdict_vs_best} | "
                     f"{r.prompt_tokens:,.0f} | {r.generate_cpu_wh_q:.4f} | "
                     f"{r.energy_change_vs_best_pct:+.0f}% |")
    lines.append("")
    lines.append(f"- Smallest k **within limits** of the best k: "
                 f"**k = {res['smallest_k_within_limits']}**"
                 + (" (no smaller k is within limits; the 95% ranges are too wide to show "
                    "that a smaller k loses less than 3 F1 points)."
                    if res["smallest_k_within_limits"] == res["best_k"] else "."))
    lines.append(f"- Smallest k **without a big loss** against the best k (verdict 'unclear' "
                 f"or better): **k = {res['smallest_k_without_big_loss']}**.")
    return "\n".join(lines) + "\n"


def error_cases(answers, error_k, block):
    """20 wrong answers (reference not inside the answer) at the chosen k, seed 42.
    The category hint uses the strict hit: was the answer's position in the retrieved chunks?"""
    df = answers[error_k].copy()
    wrong = df[df["ref_inside"] == 0]
    pick = wrong.sample(n=min(N_ERRORS, len(wrong)), random_state=SEED)
    out = pick[["question", "references", "answer", "f1", "prompt_tokens"]].copy()
    out["references"] = out["references"].map(lambda r: " | ".join(dict.fromkeys(r)))
    hits_path = RES / "hits" / f"{MODEL}_512_10.csv"
    if error_k and hits_path.exists():
        hits = pd.read_csv(hits_path).set_index("qid")
        out["answer_in_retrieved_chunks"] = hits.loc[out.index, f"strict_{error_k}"].map(
            {1: "yes", 0: "no"})
        out["category_hint"] = out["answer_in_retrieved_chunks"].map(
            {"no": "retrieval miss", "yes": "generation error (answer was in the context)"})
    else:
        out["answer_in_retrieved_chunks"] = "no context"
        out["category_hint"] = "no retrieval"
    # filled in by hand after reading each case
    out["category"] = ""
    out["note"] = ""
    print(f"Error cases: {len(pick)} of {len(wrong)} wrong answers at "
          f"{label(MODEL, error_k)} ({len(df)} questions, block {block}).")
    return out.reset_index()


# ---------------------------------------------------------------- outputs

def markdown(s, block, pilot):
    def d(r, m):
        if r.k == BASE_K:
            return "baseline"
        return f"{r[m + '_diff']:+.1f} [{r[m + '_lo']:+.1f}, {r[m + '_hi']:+.1f}]"

    def num(v, fmt):
        return "n/a" if pd.isna(v) else format(v, fmt)

    five = "generate_cpu_wh_q_median5" in s.columns
    if five:
        energy_head = ["Generate CPU Wh/question, median of 5 [min, max] (measured)",
                       "CPU energy vs k = 4", "Generate RAM Wh/question, median of 5 (estimate)"]
    else:
        energy_head = ["Generate CPU Wh/question (measured)", "CPU energy vs k = 4",
                       "Generate RAM Wh/question (estimate)"]
    head = (["Setup", "Questions", "Prompt tokens", "Answer time median (s)"] + energy_head
            + ["EM (%)", "F1 (%)", "F1 diff vs k = 4 [95% range]", "Reference inside (%)",
               "Verdict (F1)"])
    lines = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    for _, r in s.iterrows():
        if five:
            energy = [f"{r.generate_cpu_wh_q_median5:.4f} [{r.generate_cpu_wh_q_min5:.4f}, "
                      f"{r.generate_cpu_wh_q_max5:.4f}]",
                      "baseline" if r.k == BASE_K
                      else f"{r.generate_cpu_wh_q_median5_change_pct:+.0f}%",
                      num(r.generate_ram_wh_q_median5, ".4f")]
        else:
            energy = [num(r.generate_cpu_wh_q, ".4f"),
                      "baseline" if r.k == BASE_K else f"{r.generate_cpu_wh_q_change_pct:+.0f}%",
                      num(r.generate_ram_wh_q, ".4f")]
        lines.append("| " + " | ".join(
            [r.setup + (" (baseline)" if r.k == BASE_K else ""), str(r.n_questions),
             f"{r.prompt_tokens:,.0f}", f"{r.answer_time_median_s:.1f}"] + energy
            + [f"{r.em_pct:.1f}", f"{r.f1_pct:.1f}", d(r, "f1"), f"{r.ref_inside_pct:.1f}",
               r.verdict]) + " |")
    note = (f"\nBlock {block}. bge-small-en-v1.5, 512-token chunks, 10% overlap, "
            "Qwen2.5-1.5B-Instruct (32-bit, greedy, at most 64 new tokens), CPU only. "
            f"Ranges: paired bootstrap against k = 4, {N_BOOT:,} resamples, seed {SEED}. "
            f"Big loss = F1 more than {F1_LIMIT:.0f} points below k = 4. CPU energy is measured "
            "(RAPL via Windows EMI) and divided by the questions answered; RAM energy is an "
            "estimate (10 W x time). Energy per question includes checkpoint writing; model "
            "loading is a one-time cost and is not included. "
            + ("Energy is the median of 5 measurements per setup (the 200-question full pass "
               "and timed repeats 1 to 4 of 20 questions each), with minimum and maximum. "
               "Answer time is the median over the 200 questions of the full pass. "
               "Retrieval energy per question is reported from blocks A and B (PROTOCOL.md "
               "section 5), because the block C retrieval stages are shorter than about one "
               "second.\n" if five else "\n"))
    if pilot:
        note = ("\n**PILOT: for planning only, not results. With 20 questions the quality "
                "differences are not reliable.**\n") + note
    return "\n".join(lines) + "\n" + note


INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
POINT, CONTROL = "#257de0", "#666666"


def plot(s, xcol, xlabel, title, path, block, pilot):
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    k_rows = s[s.k > 0].sort_values("k")
    ax.plot(k_rows[xcol], k_rows["f1_pct"], color=POINT, lw=2, alpha=0.5, zorder=2)
    for _, r in s.iterrows():
        c = CONTROL if r.k == 0 else POINT
        ax.errorbar(r[xcol], r.f1_pct, yerr=[[r.f1_pct - r.f1_ci_lo], [r.f1_ci_hi - r.f1_pct]],
                    fmt="none", ecolor=c, elinewidth=1.5, capsize=3, zorder=2.5)
        ax.scatter(r[xcol], r.f1_pct, s=70, color=c, marker="D" if r.k == 0 else "o",
                   edgecolor="white", linewidth=1.5, zorder=3)
        ax.annotate(r.setup, (r[xcol], r.f1_pct), textcoords="offset points",
                    xytext=(13, 7) if r.k == BASE_K else (9, 4), fontsize=9, color=INK,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85),
                    zorder=5)
    b = s[s.k == BASE_K].iloc[0]
    ax.scatter([b[xcol]], [b.f1_pct], s=230, facecolor="none", edgecolor=INK, lw=1.2, zorder=4)
    ax.axhline(b.f1_pct - F1_LIMIT, color=INK2, ls="--", lw=1)
    ax.annotate(f"big-loss limit (F1 {F1_LIMIT:.0f} points below k = 4)",
                (ax.get_xlim()[1], b.f1_pct - F1_LIMIT), textcoords="offset points",
                xytext=(-4, -12), ha="right", fontsize=8.5, color=INK2,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=5)
    ax.set_xlabel(xlabel, color=INK2)
    ax.set_ylabel("F1 (%)", color=INK2)
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color("#bbbbbb")
    ax.tick_params(colors=INK2)
    n = int(s.n_questions.iloc[0])
    ax.set_title(title + (f"  [PILOT, {n} questions: not results]" if pilot
                          else f"  ({n} questions)"), fontsize=11, color=INK, loc="left")
    fig.text(0.01, 0.01, "Circle = baseline k = 4; grey diamond = no-retrieval control. "
             "Error bars: 95% bootstrap range of F1.", fontsize=8.5, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--block", default="C", help="C (default), C-pilot or C-pilot2")
    ap.add_argument("--error-k", type=int, default=BASE_K, choices=[0] + KS,
                    help="k at which the 20 wrong answers are read (default 4)")
    a = ap.parse_args()
    pilot = a.block != "C"
    out = RES / "rq3" if not pilot else RES / "rq3" / a.block
    out.mkdir(parents=True, exist_ok=True)

    s, answers = build(a.block)
    tr = timed_repeats(a.block)
    if tr is not None:
        tr.to_csv(out / "rq3_timed_repeats.csv", index=False, float_format="%.6f")
        counts = tr.groupby("k")["repeat"].nunique()
        print(f"Timed repeats found per setup: {counts.to_dict()}")
        if not tr["answers_same_as_repeat_1"].all():
            print("Warning: answers differ between timed repeats:")
            print(tr[~tr["answers_same_as_repeat_1"]][["setup", "repeat"]])
    s = five_measurements(s, tr, a.block)
    s.to_csv(out / "rq3_summary.csv", index=False, float_format="%.6f")
    s[["setup", "k", "n_questions"] + [c for c in s.columns
      if c.split("_")[0] in ("em", "f1", "ref") and c != "ref_inside"]].to_csv(
        out / "rq3_quality.csv", index=False, float_format="%.4f")
    sk, sk_res = smallest_k(s, answers)
    sk.to_csv(out / "rq3_smallest_k.csv", index=False, float_format="%.4f")
    md = markdown(s, a.block, pilot) + smallest_k_markdown(sk, sk_res)
    (out / "rq3_summary.md").write_text(md, encoding="utf-8")
    error_cases(answers, a.error_k, a.block).to_csv(out / "rq3_error_cases.csv", index=False)
    plot(s, "prompt_tokens", "Prompt tokens per question (Qwen tokenizer)",
         "RQ3: prompt length against answer quality", out / "rq3_tokens_vs_quality.png",
         a.block, pilot)
    ecol = "generate_cpu_wh_q_median5" if "generate_cpu_wh_q_median5" in s.columns \
        else "generate_cpu_wh_q"
    if s[ecol].notna().all():
        plot(s, ecol, "Measured CPU energy per question, generation (Wh)"
             + (", median of 5" if ecol.endswith("median5") else ""),
             "RQ3: energy against answer quality", out / "rq3_energy_vs_quality.png",
             a.block, pilot)
    print(md)
    if tr is None and not pilot:
        print("Timed repeats (C-timed) not found yet.")
    print(f"Written to {out}/")


if __name__ == "__main__":
    main()
