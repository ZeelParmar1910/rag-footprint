
"""RQ2 analysis: embedding models, resources and quality.

Reads experiment result files only. Does not run experiments.
"""

import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# ---------------------------------------------------------------------
# Configuration

MODELS = ["minilm", "bge-small", "bge-base", "bge-large"]
BASELINE = "bge-small"

CHUNK_SIZE = 512
OVERLAP = 0.1

LIMIT_PP = 2.0
F1_LIMIT_PP = 3.0

N_BOOT = 10_000
SEED = 42

RES = pathlib.Path("results")
OUT = RES / "rq2"


# ---------------------------------------------------------------------
# Shared statistical functions

def holm(pvals):
    """Holm correction for multiple comparisons."""

    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    m = len(p)

    adjusted = np.empty(m)
    running = 0.0

    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adjusted[i] = min(1.0, running)

    return adjusted


def paired_bootstrap_binary(setup, base, rng):
    """Paired bootstrap difference for binary outcomes, in percentage points."""

    differences = (
        setup.to_numpy(dtype=float)
        - base.to_numpy(dtype=float)
    )

    n = len(differences)

    probabilities = np.array([
        (differences == -1).sum(),
        (differences == 0).sum(),
        (differences == 1).sum(),
    ]) / n

    counts = rng.multinomial(n, probabilities, size=N_BOOT)

    boot = 100 * (counts[:, 2] - counts[:, 0]) / n
    observed = 100 * differences.mean()

    lo, hi = np.percentile(boot, [2.5, 97.5])

    p = (
        1 + np.sum(np.abs(boot - observed) >= abs(observed))
    ) / (N_BOOT + 1)

    return observed, lo, hi, p


def paired_bootstrap_values(setup, base, rng):
    """Paired bootstrap difference for continuous or binary scores."""

    differences = (
        setup.to_numpy(dtype=float)
        - base.to_numpy(dtype=float)
    )

    n = len(differences)
    observed = 100 * differences.mean()

    boot = np.empty(N_BOOT)
    batch_size = 500

    for start in range(0, N_BOOT, batch_size):
        end = min(start + batch_size, N_BOOT)

        indices = rng.integers(
            0, n, size=(end - start, n)
        )

        boot[start:end] = (
            100 * differences[indices].mean(axis=1)
        )

    lo, hi = np.percentile(boot, [2.5, 97.5])

    p = (
        1 + np.sum(np.abs(boot - observed) >= abs(observed))
    ) / (N_BOOT + 1)

    return observed, lo, hi, p


def bootstrap_mean_ci(values, rng):
    """Percentile bootstrap CI for an individual model's mean."""

    values = np.asarray(values, dtype=float)
    n = len(values)

    boot = np.empty(N_BOOT)
    batch_size = 500

    for start in range(0, N_BOOT, batch_size):
        end = min(start + batch_size, N_BOOT)

        indices = rng.integers(
            0, n, size=(end - start, n)
        )

        boot[start:end] = 100 * values[indices].mean(axis=1)

    lo, hi = np.percentile(boot, [2.5, 97.5])

    return lo, hi


def verdict(lo, hi, limit_pp=LIMIT_PP):
    """Judge whether a quality loss exceeds the pre-agreed limit."""

    if hi < -limit_pp:
        return "big loss"

    if lo >= -limit_pp:
        return "within limits"

    return "unclear"


# ---------------------------------------------------------------------
# Retrieval quality: Block B

def load_hits(model):
    path = RES / "hits" / f"{model}_512_10.csv"

    if not path.exists():
        raise FileNotFoundError(f"Missing hit file: {path}")

    return pd.read_csv(path).set_index("qid").sort_index()


def quality_table():
    rng = np.random.default_rng(SEED)
    ci_rng = np.random.default_rng(SEED + 10)

    hits = {model: load_hits(model) for model in MODELS}
    base = hits[BASELINE]

    for model in MODELS:
        if not hits[model].index.equals(base.index):
            raise ValueError(
                f"Question IDs differ between {model} and {BASELINE}"
            )

    rows = []

    for model in MODELS:
        data = hits[model]

        hit_values = data["strict_4"].to_numpy(dtype=float)
        hit_ci_low, hit_ci_high = bootstrap_mean_ci(
            hit_values, ci_rng
        )

        row = {
            "embed_model": model,
            "n_questions": len(data),
            "hit_rate_at_4_pct": 100 * hit_values.mean(),
            "hit_ci_low_pct": hit_ci_low,
            "hit_ci_high_pct": hit_ci_high,
        }

        if model == BASELINE:
            row.update({
                "diff_pp": 0.0,
                "ci_low_pp": np.nan,
                "ci_high_pp": np.nan,
                "p_value": np.nan,
                "verdict": "baseline",
            })
        else:
            obs, lo, hi, p = paired_bootstrap_binary(
                data["strict_4"],
                base["strict_4"],
                rng,
            )

            row.update({
                "diff_pp": obs,
                "ci_low_pp": lo,
                "ci_high_pp": hi,
                "p_value": p,
                "verdict": verdict(lo, hi, LIMIT_PP),
            })

        rows.append(row)

    result = pd.DataFrame(rows)

    mask = result["p_value"].notna()

    result.loc[mask, "p_holm"] = holm(
        result.loc[mask, "p_value"]
    )

    return result


# ---------------------------------------------------------------------
# Index metadata

def metadata_table():
    path = RES / "index_info.csv"

    if not path.exists():
        raise FileNotFoundError(f"Missing metadata file: {path}")

    info = pd.read_csv(path)

    info = info[
        (info["chunk_size"] == CHUNK_SIZE)
        & np.isclose(info["overlap"], OVERLAP)
    ].copy()

    if info["embed_model"].duplicated().any():
        raise ValueError(
            "Duplicate model metadata for RQ2 configuration"
        )

    info = info.set_index("embed_model")

    missing = set(MODELS) - set(info.index)

    if missing:
        raise ValueError(
            f"Missing index metadata: {sorted(missing)}"
        )

    info = info.loc[MODELS].reset_index()

    info["index_mb"] = (
        info["vectors_mb"] + info["text_mb"]
    )

    return info[[
        "embed_model",
        "revision",
        "dim",
        "model_mb",
        "vectors_mb",
        "text_mb",
        "index_mb",
        "n_chunks",
    ]]


# ---------------------------------------------------------------------
# Resource column definitions

def stage_columns(prefix):
    return [
        f"{prefix}_repeats",

        f"{prefix}_time_median_s",
        f"{prefix}_time_min_s",
        f"{prefix}_time_max_s",

        f"{prefix}_cpu_wh_median",
        f"{prefix}_cpu_wh_min",
        f"{prefix}_cpu_wh_max",

        f"{prefix}_ram_wh_median",
        f"{prefix}_ram_wh_min",
        f"{prefix}_ram_wh_max",

        f"{prefix}_peak_ram_gb_median",
        f"{prefix}_peak_ram_gb_min",
        f"{prefix}_peak_ram_gb_max",
    ]


def empty_resource_table():
    """Return all expected resource columns, initially missing."""

    columns = (
        ["embed_model"]
        + stage_columns("build")
        + stage_columns("retrieve")
        + [
            "latency_repeats",
            "latency_median_ms",
            "latency_p95_ms",
        ]
    )

    return pd.DataFrame({
        "embed_model": MODELS
    }).reindex(columns=columns)


# ---------------------------------------------------------------------
# Block B resource analysis

def stage_resource_table(log, stage, prefix):
    """Summarise successful Block B repeats for one stage."""

    columns = ["embed_model"] + stage_columns(prefix)

    data = log[
        (log["stage"] == stage)
        & (log["status"] == "ok")
    ].copy()

    if data.empty:
        return pd.DataFrame(columns=columns)

    # Convert kWh to Wh.
    data["cpu_wh"] = (
        pd.to_numeric(data["cpu_energy_kwh"], errors="coerce")
        * 1000
    )

    data["ram_wh"] = (
        pd.to_numeric(data["ram_energy_kwh"], errors="coerce")
        * 1000
    )

    for col in ["duration_s", "peak_ram_gb"]:
        data[col] = pd.to_numeric(
            data[col], errors="coerce"
        )

    result = data.groupby("embed_model").agg(
        **{
            f"{prefix}_repeats": ("repeat", "nunique"),

            f"{prefix}_time_median_s": ("duration_s", "median"),
            f"{prefix}_time_min_s": ("duration_s", "min"),
            f"{prefix}_time_max_s": ("duration_s", "max"),

            f"{prefix}_cpu_wh_median": ("cpu_wh", "median"),
            f"{prefix}_cpu_wh_min": ("cpu_wh", "min"),
            f"{prefix}_cpu_wh_max": ("cpu_wh", "max"),

            f"{prefix}_ram_wh_median": ("ram_wh", "median"),
            f"{prefix}_ram_wh_min": ("ram_wh", "min"),
            f"{prefix}_ram_wh_max": ("ram_wh", "max"),

            f"{prefix}_peak_ram_gb_median": (
                "peak_ram_gb", "median"
            ),
            f"{prefix}_peak_ram_gb_min": (
                "peak_ram_gb", "min"
            ),
            f"{prefix}_peak_ram_gb_max": (
                "peak_ram_gb", "max"
            ),
        }
    ).reset_index()

    return result


def latency_table(log):
    """Summarise Block B retrieval latency for successful repeats."""

    columns = [
        "embed_model",
        "latency_repeats",
        "latency_median_ms",
        "latency_p95_ms",
    ]

    path = RES / "retrieval_latency.csv"

    if not path.exists():
        return pd.DataFrame(columns=columns)

    latency = pd.read_csv(path)

    latency = latency[
        (latency["block"] == "B")
        & (latency["chunk_size"] == CHUNK_SIZE)
        & np.isclose(latency["overlap"], OVERLAP)
    ].copy()

    # Only include retrieval repeats with successful run-log records.
    valid = log[
        (log["block"] == "B")
        & (log["stage"] == "retrieve")
        & (log["status"] == "ok")
    ][["embed_model", "repeat"]].drop_duplicates()

    if latency.empty or valid.empty:
        return pd.DataFrame(columns=columns)

    latency["repeat"] = latency["repeat"].astype(str)
    valid["repeat"] = valid["repeat"].astype(str)

    latency = latency.merge(
        valid,
        on=["embed_model", "repeat"],
        how="inner",
    )

    if latency.empty:
        return pd.DataFrame(columns=columns)

    result = latency.groupby("embed_model").agg(
        latency_repeats=("repeat", "nunique"),
        latency_median_ms=("median_ms", "median"),
        latency_p95_ms=("p95_ms", "median"),
    ).reset_index()

    return result


def resource_table():
    """Read Block B only; never mix pilot or Block A measurements."""

    path = RES / "run_log.csv"

    if not path.exists():
        return empty_resource_table()

    log = pd.read_csv(path)

    log = log[
        (log["block"] == "B")
        & (log["status"] == "ok")
        & (log["embed_model"].isin(MODELS))
    ].copy()

    result = pd.DataFrame({
        "embed_model": MODELS
    })

    build = stage_resource_table(log, "index", "build")
    retrieve = stage_resource_table(log, "retrieve", "retrieve")
    latency = latency_table(log)

    for part in [build, retrieve, latency]:
        result = result.merge(
            part,
            on="embed_model",
            how="left",
            validate="one_to_one",
        )

    return result


# ---------------------------------------------------------------------
# Block C generation quality

def generation_table():
    """Analyse official Block C, k=4 generation results only."""

    generation_dir = RES / "generation"

    paths = {
        model: generation_dir / f"C_{model}_k4_r0.csv"
        for model in MODELS
    }

    missing = [
        model for model, path in paths.items()
        if not path.exists()
    ]

    columns = [
        "embed_model",
        "generation_n_questions",
        "em_pct",
        "em_ci_low_pct",
        "em_ci_high_pct",
        "em_diff_pp",
        "em_ci_low_pp",
        "em_ci_high_pp",
        "em_p_value",
        "em_p_holm",
        "f1_pct",
        "f1_ci_low_pct",
        "f1_ci_high_pct",
        "f1_diff_pp",
        "f1_ci_low_pp",
        "f1_ci_high_pp",
        "f1_p_value",
        "f1_p_holm",
        "f1_verdict",
        "generation_status",
    ]

    if missing:
        print(
            "\nBlock C generation results pending for:",
            ", ".join(missing),
        )

        return pd.DataFrame({
            "embed_model": MODELS,
            "generation_status": ["pending"] * len(MODELS),
        }).reindex(columns=columns)

    data = {}

    for model, path in paths.items():
        frame = pd.read_csv(path)

        required = {"qid", "em", "f1"}
        absent = required - set(frame.columns)

        if absent:
            raise ValueError(
                f"{path} is missing columns: {sorted(absent)}"
            )

        if frame["qid"].duplicated().any():
            raise ValueError(
                f"Duplicate question IDs in {path}"
            )

        frame = frame.set_index("qid").sort_index()

        frame["em"] = pd.to_numeric(
            frame["em"], errors="raise"
        )
        frame["f1"] = pd.to_numeric(
            frame["f1"], errors="raise"
        )

        if frame[["em", "f1"]].isna().any().any():
            raise ValueError(
                f"Missing EM or F1 values in {path}"
            )

        if not frame["em"].between(0, 1).all():
            raise ValueError(f"EM values outside [0, 1] in {path}")

        if not frame["f1"].between(0, 1).all():
            raise ValueError(f"F1 values outside [0, 1] in {path}")

        data[model] = frame

    base = data[BASELINE]

    for model in MODELS:
        if not data[model].index.equals(base.index):
            raise ValueError(
                f"Question IDs differ between {model} "
                f"and {BASELINE} generation results"
            )

    rows = []
    comparison_models = []
    em_p_values = []
    f1_p_values = []

    rng = np.random.default_rng(SEED + 1)
    ci_rng = np.random.default_rng(SEED + 11)

    for model in MODELS:
        frame = data[model]

        em_values = frame["em"].to_numpy(dtype=float)
        f1_values = frame["f1"].to_numpy(dtype=float)

        em_ci_low, em_ci_high = bootstrap_mean_ci(
            em_values, ci_rng
        )
        f1_ci_low, f1_ci_high = bootstrap_mean_ci(
            f1_values, ci_rng
        )

        row = {
            "embed_model": model,
            "generation_n_questions": len(frame),
            "em_pct": 100 * em_values.mean(),
            "em_ci_low_pct": em_ci_low,
            "em_ci_high_pct": em_ci_high,
            "f1_pct": 100 * f1_values.mean(),
            "f1_ci_low_pct": f1_ci_low,
            "f1_ci_high_pct": f1_ci_high,
            "generation_status": "complete",
        }

        if model == BASELINE:
            row.update({
                "em_diff_pp": 0.0,
                "em_ci_low_pp": np.nan,
                "em_ci_high_pp": np.nan,
                "em_p_value": np.nan,

                "f1_diff_pp": 0.0,
                "f1_ci_low_pp": np.nan,
                "f1_ci_high_pp": np.nan,
                "f1_p_value": np.nan,

                "f1_verdict": "baseline",
            })
        else:
            em_result = paired_bootstrap_values(
                frame["em"], base["em"], rng
            )
            f1_result = paired_bootstrap_values(
                frame["f1"], base["f1"], rng
            )

            em_diff, em_lo, em_hi, em_p = em_result
            f1_diff, f1_lo, f1_hi, f1_p = f1_result

            row.update({
                "em_diff_pp": em_diff,
                "em_ci_low_pp": em_lo,
                "em_ci_high_pp": em_hi,
                "em_p_value": em_p,

                "f1_diff_pp": f1_diff,
                "f1_ci_low_pp": f1_lo,
                "f1_ci_high_pp": f1_hi,
                "f1_p_value": f1_p,

                "f1_verdict": verdict(
                    f1_lo, f1_hi, F1_LIMIT_PP
                ),
            })

            comparison_models.append(model)
            em_p_values.append(em_p)
            f1_p_values.append(f1_p)

        rows.append(row)

    result = pd.DataFrame(rows)

    # Holm correction separately for EM and F1 comparisons.
    for metric, p_values in [
        ("em", em_p_values),
        ("f1", f1_p_values),
    ]:
        if p_values:
            adjusted = holm(p_values)

            for model, p_adjusted in zip(
                comparison_models, adjusted
            ):
                result.loc[
                    result["embed_model"] == model,
                    f"{metric}_p_holm",
                ] = p_adjusted

    return result


# ---------------------------------------------------------------------
# Model size versus quality plot

def quality_plot(metadata, quality, generation):
    """Plot model size against quality, with bootstrap error bars."""

    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    plot_data = metadata.merge(
        quality, on="embed_model", validate="one_to_one"
    )

    metrics = [
        (
            "hit_rate_at_4_pct",
            "hit_ci_low_pct",
            "hit_ci_high_pct",
            "Retrieval hit rate at 4",
        ),
        (
            "em_pct",
            "em_ci_low_pct",
            "em_ci_high_pct",
            "Generation exact match",
        ),
        (
            "f1_pct",
            "f1_ci_low_pct",
            "f1_ci_high_pct",
            "Generation F1",
        ),
    ]

    for ax, (metric, low_col, high_col, title) in zip(
        axes, metrics
    ):
        if metric == "hit_rate_at_4_pct":
            current = plot_data
        else:
            current = metadata.merge(
                generation, on="embed_model", how="left"
            )

            if current["generation_status"].ne("complete").any():
                ax.set_title(title)
                ax.text(
                    0.5, 0.5,
                    "Block C results pending",
                    ha="center",
                    va="center",
                    transform=ax.transAxes,
                )
                ax.set_xlabel("Embedding model size (MB)")
                ax.set_ylabel("Score (%)")
                continue

        for _, row in current.iterrows():
            model = row["embed_model"]
            x = row["model_mb"]
            y = row[metric]
            low = row[low_col]
            high = row[high_col]

            if pd.isna(y) or pd.isna(low) or pd.isna(high):
                continue

            marker = "*" if model == BASELINE else "o"

            ax.errorbar(
                x,
                y,
                yerr=[
                    [max(0, y - low)],
                    [max(0, high - y)],
                ],
                fmt=marker,
                markersize=12 if model == BASELINE else 7,
                capsize=4,
                label=model,
            )

            ax.annotate(
                model,
                (x, y),
                xytext=(5, 5),
                textcoords="offset points",
                fontsize=8,
            )

        ax.set_title(title)
        ax.set_xlabel("Embedding model size (MB)")
        ax.set_ylabel("Score (%)")
        ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()

    if handles:
        fig.legend(
            handles,
            labels,
            loc="lower center",
            ncol=len(labels),
        )

    fig.suptitle(
        "RQ2: Embedding model size versus quality"
    )

    fig.tight_layout(rect=[0, 0.12, 1, 0.93])

    path = OUT / "rq2_model_size_vs_quality.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)

    print(f"\nQuality plot written to: {path}")


# ---------------------------------------------------------------------
# Main output

def main():
    OUT.mkdir(parents=True, exist_ok=True)

    print("Calculating retrieval quality...")
    quality = quality_table()

    print("Reading index metadata...")
    metadata = metadata_table()

    print("Reading Block B resource measurements...")
    resources = resource_table()

    print("Calculating Block C generation quality...")
    generation = generation_table()

    # Combine quality, metadata, resource and generation measurements.
    summary = metadata.merge(
        quality,
        on="embed_model",
        validate="one_to_one",
    )

    summary = summary.merge(
        resources,
        on="embed_model",
        how="left",
        validate="one_to_one",
    )

    summary = summary.merge(
        generation,
        on="embed_model",
        how="left",
        validate="one_to_one",
    )

    # Save individual and combined tables.
    quality.to_csv(
        OUT / "rq2_quality.csv",
        index=False,
        float_format="%.6f",
    )

    resources.to_csv(
        OUT / "rq2_resources.csv",
        index=False,
        float_format="%.6f",
    )

    generation.to_csv(
        OUT / "rq2_generation.csv",
        index=False,
        float_format="%.6f",
    )

    summary.to_csv(
        OUT / "rq2_summary.csv",
        index=False,
        float_format="%.6f",
    )

    # Generate model-size-versus-quality plot.
    quality_plot(metadata, quality, generation)

    # Console summary.
    display_columns = [
        "embed_model",
        "dim",
        "model_mb",
        "index_mb",

        "build_repeats",
        "build_time_median_s",
        "build_cpu_wh_median",
        "build_ram_wh_median",
        "build_peak_ram_gb_median",

        "retrieve_repeats",
        "retrieve_time_median_s",
        "retrieve_cpu_wh_median",
        "retrieve_ram_wh_median",
        "retrieve_peak_ram_gb_median",

        "latency_repeats",
        "latency_median_ms",
        "latency_p95_ms",

        "hit_rate_at_4_pct",
        "diff_pp",
        "verdict",

        "generation_n_questions",
        "em_pct",
        "em_diff_pp",
        "f1_pct",
        "f1_diff_pp",
        "f1_verdict",
    ]

    display = summary[display_columns].copy()

    print("\nRQ2: Embedding model comparison")
    print(display.astype(object).where(display.notna(), "pending").to_string(index=False))

    print("\nModel revision hashes from index_info.csv:")
    print(metadata[["embed_model", "revision"]].to_string(index=False))

    print("\nFiles written to:")
    print(OUT)

    if resources.filter(regex="_repeats$").isna().all().all():
        print("\nBlock B timed results are pending.")
    else:
        print(
            "\nBlock B resource summaries include available "
            "successful repeats."
        )

    if generation["generation_status"].eq("pending").any():
        print("\nBlock C generation results are pending.")
    else:
        print("\nBlock C generation analysis is complete.")


if __name__ == "__main__":
    main()
