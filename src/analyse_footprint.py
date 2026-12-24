
"""Analyse indexing and query energy and estimated CO2 from the run log."""

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "results" / "run_log.csv"
OUT = ROOT / "results" / "footprint"
OUT.mkdir(parents=True, exist_ok=True)

RAM_POWER_W = 10.0
CARBON_FACTORS = {
    "2025": 344.0,
    "2024": 353.0,
}


def add_energy_columns(df):
    df = df.copy()

    # CPU energy is measured at the processor package.
    df["cpu_wh"] = df["cpu_energy_kwh"] * 1000

    # RAM energy is estimated using the protocol's fixed 10 W assumption.
    df["ram_wh"] = RAM_POWER_W * df["duration_s"] / 3600

    df["cpu_ram_wh"] = df["cpu_wh"] + df["ram_wh"]

    for year, factor in CARBON_FACTORS.items():
        df[f"cpu_co2_{year}_g"] = df["cpu_wh"] / 1000 * factor
        df[f"ram_co2_{year}_g"] = df["ram_wh"] / 1000 * factor
        df[f"cpu_ram_co2_{year}_g"] = (
            df["cpu_ram_wh"] / 1000 * factor
        )

    return df


def summarise(df, group_columns, metrics):
    rows = []

    for keys, group in df.groupby(group_columns, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)

        row = dict(zip(group_columns, keys))
        row["n_repeats"] = len(group)

        for metric in metrics:
            values = group[metric].dropna()
            row[f"{metric}_median"] = values.median()
            row[f"{metric}_min"] = values.min()
            row[f"{metric}_max"] = values.max()

        rows.append(row)

    return pd.DataFrame(rows)


def fmt(value, digits=4):
    if pd.isna(value):
        return "n/a"
    return f"{value:.{digits}f}"


def main():
    if not LOG.exists():
        raise FileNotFoundError(f"Run log not found: {LOG}")

    log = pd.read_csv(LOG)

    log = log[
        (log["status"] == "ok")
        & log["block"].isin(["A", "B", "C", "C-resume", "C-timed"])
    ].copy()

    log = add_energy_columns(log)

    # ---------------------------------------------------------
    # 1. Indexing cost: Block A and Block B index stages.
    # ---------------------------------------------------------
    indexing = log[
        (log["stage"] == "index")
        & log["block"].isin(["A", "B"])
    ].copy()

    index_groups = ["block"]

    for column in ["embed_model", "chunk_size", "overlap"]:
        if column in indexing.columns:
            index_groups.append(column)

    index_metrics = [
        "duration_s",
        "cpu_wh",
        "ram_wh",
        "cpu_ram_wh",
        "cpu_ram_co2_2025_g",
        "cpu_ram_co2_2024_g",
    ]

    index_summary = summarise(
        indexing, index_groups, index_metrics
    )

    index_summary.to_csv(
        OUT / "indexing_summary.csv",
        index=False,
        float_format="%.8f",
    )

    # ---------------------------------------------------------
    # 2. Query cost: Block C timed repeats.
    # ---------------------------------------------------------
    query = log[
        (log["block"] == "C-timed")
        & log["stage"].isin(["retrieve", "generate"])
    ].copy()

    query["cpu_wh_per_question"] = (
        query["cpu_wh"] / query["n_questions"]
    )
    query["ram_wh_per_question"] = (
        query["ram_wh"] / query["n_questions"]
    )
    query["cpu_ram_wh_per_question"] = (
        query["cpu_ram_wh"] / query["n_questions"]
    )

    for year, factor in CARBON_FACTORS.items():
        query[f"cpu_ram_co2_{year}_g_per_question"] = (
            query["cpu_ram_wh_per_question"] / 1000 * factor
        )

    query_groups = ["embed_model", "top_k", "stage"]

    query_metrics = [
        "duration_s",
        "cpu_wh_per_question",
        "ram_wh_per_question",
        "cpu_ram_wh_per_question",
        "cpu_ram_co2_2025_g_per_question",
        "cpu_ram_co2_2024_g_per_question",
    ]

    query_summary = summarise(
        query, query_groups, query_metrics
    )

    query_summary.to_csv(
        OUT / "query_summary.csv",
        index=False,
        float_format="%.8f",
    )

    # ---------------------------------------------------------
    # 3. Combined retrieval + generation cost per question.
    # ---------------------------------------------------------
    combined = query.pivot_table(
        index=["embed_model", "top_k", "repeat"],
        columns="stage",
        values=[
            "cpu_wh_per_question",
            "ram_wh_per_question",
        ],
        aggfunc="first",
    )

    combined_rows = []

    for (model, k, repeat), values in combined.iterrows():
        retrieve_cpu = values.get(
            ("cpu_wh_per_question", "retrieve"), 0
        )
        generate_cpu = values.get(
            ("cpu_wh_per_question", "generate"), 0
        )
        retrieve_ram = values.get(
            ("ram_wh_per_question", "retrieve"), 0
        )
        generate_ram = values.get(
            ("ram_wh_per_question", "generate"), 0
        )

        # No retrieval row for the none baseline means zero retrieval cost.
        retrieve_cpu = 0 if pd.isna(retrieve_cpu) else retrieve_cpu
        generate_cpu = 0 if pd.isna(generate_cpu) else generate_cpu
        retrieve_ram = 0 if pd.isna(retrieve_ram) else retrieve_ram
        generate_ram = 0 if pd.isna(generate_ram) else generate_ram

        cpu_wh = retrieve_cpu + generate_cpu
        ram_wh = retrieve_ram + generate_ram
        total_wh = cpu_wh + ram_wh

        row = {
            "embed_model": model,
            "top_k": k,
            "repeat": repeat,
            "cpu_wh_per_question": cpu_wh,
            "ram_wh_per_question": ram_wh,
            "cpu_ram_wh_per_question": total_wh,
        }

        for year, factor in CARBON_FACTORS.items():
            row[f"cpu_ram_co2_{year}_g_per_question"] = (
                total_wh / 1000 * factor
            )

        combined_rows.append(row)

    combined_df = pd.DataFrame(combined_rows)

    combined_summary = summarise(
        combined_df,
        ["embed_model", "top_k"],
        [
            "cpu_wh_per_question",
            "ram_wh_per_question",
            "cpu_ram_wh_per_question",
            "cpu_ram_co2_2025_g_per_question",
            "cpu_ram_co2_2024_g_per_question",
        ],
    )

    combined_summary.to_csv(
        OUT / "combined_query_summary.csv",
        index=False,
        float_format="%.8f",
    )

    # ---------------------------------------------------------
    # 4. Indexing versus query comparison for matching models.
    #    Block B index stage compared with Block C timed query.
    # ---------------------------------------------------------
    comparison_rows = []

    block_b = index_summary[index_summary["block"] == "B"]

    for _, index_row in block_b.iterrows():
        model = index_row["embed_model"]

        matching_query = combined_summary[
            (combined_summary["embed_model"] == model)
            & (combined_summary["top_k"] == 4)
        ]

        if matching_query.empty:
            continue

        query_row = matching_query.iloc[0]

        index_wh = index_row["cpu_ram_wh_median"]
        query_wh = query_row["cpu_ram_wh_per_question_median"]

        break_even = (
            index_wh / query_wh
            if query_wh > 0
            else float("nan")
        )

        comparison_rows.append({
            "embed_model": model,
            "index_cpu_ram_wh_per_build": index_wh,
            "index_co2_2025_g_per_build":
                index_row["cpu_ram_co2_2025_g_median"],
            "query_cpu_ram_wh_per_question": query_wh,
            "query_co2_2025_g_per_question":
                query_row["cpu_ram_co2_2025_g_per_question_median"],
            "approx_break_even_questions": break_even,
        })

    comparison = pd.DataFrame(comparison_rows)

    comparison.to_csv(
        OUT / "index_vs_query_comparison.csv",
        index=False,
        float_format="%.8f",
    )

    # ---------------------------------------------------------
    # 5. Query energy plot.
    # ---------------------------------------------------------
    if not combined_summary.empty:
        fig, ax = plt.subplots(figsize=(10, 6))

        for model in combined_summary["embed_model"].unique():
            part = combined_summary[
                combined_summary["embed_model"] == model
            ].sort_values("top_k")

            ax.plot(
                part["top_k"],
                part["cpu_ram_wh_per_question_median"] * 1000,
                marker="o",
                label=model,
            )

        ax.set_xlabel("Top-k retrieved chunks")
        ax.set_ylabel("CPU + estimated RAM energy (mWh/question)")
        ax.set_title("Query energy per question")
        ax.grid(True, alpha=0.3)
        ax.legend()
        fig.tight_layout()

        fig.savefig(
            OUT / "query_energy_per_question.png",
            dpi=200,
        )
        plt.close(fig)

    # ---------------------------------------------------------
    # 6. Write the expanded Markdown report.
    # ---------------------------------------------------------
    lines = [
        "# RAG Footprint Analysis - First Version",
        "",
        "## Executive summary",
        "",
        "This analysis separates one-time indexing energy from repeated",
        "query energy. CPU energy is measured at the processor package;",
        "RAM energy is estimated using the protocol's fixed 10 W assumption.",
        "",
        "The Block B results show that bge-large has the highest median",
        "CPU indexing energy among the four embedding models, while",
        "MiniLM has the lowest.",
        "",
        "In Block C, generation accounts for substantially more energy",
        "than retrieval in the measured query configurations. Increasing",
        "top-k for bge-small is associated with higher generation energy",
        "per question.",
        "",
        "The no-retrieval baseline has a lower measured query energy,",
        "but quality must be considered before making a system choice.",
        "",
        "## Measurement method",
        "",
        "- CPU energy is measured using processor package energy readings.",
        "- RAM energy is estimated as 10 W multiplied by stage runtime.",
        "- CPU and RAM energy are reported separately.",
        "- Combined CPU + RAM energy is an explicitly labelled estimate.",
        "- CO2 uses 344 g/kWh (2025) as the primary factor.",
        "- 353 g/kWh (2024) is included as a sensitivity comparison.",
        "- CO2 values are estimates, not direct emissions measurements.",
        "- Indexing uses the Block A and Block B index stages.",
        "- Query comparisons use four official Block C timed repeats.",
        "- Pilot, setup and quality-only runs are excluded.",
        "- Model loading is not included in the indexing-stage totals.",
        "",
        "## Indexing cost",
        "",
        "Block A varies chunk size and overlap using bge-small.",
        "Block B compares embedding models using the same chunk setup.",
        "These are separate experiments and should be interpreted separately.",
        "",
        index_summary.to_markdown(index=False),
        "",
        "## Query cost by stage",
        "",
        "The following table separates retrieval and generation.",
        "Energy is normalised per question within each timed repeat.",
        "",
        query_summary.to_markdown(index=False),
        "",
        "## Combined retrieval and generation cost per question",
        "",
        "For each setup and repeat, retrieval and generation costs are",
        "added before calculating the median across repeats. The no-retrieval",
        "baseline includes generation only.",
        "",
        combined_summary.to_markdown(index=False),
        "",
        "## One-time indexing versus repeated query cost",
        "",
        "This comparison matches each Block B embedding model with its",
        "Block C top-k=4 query configuration. The break-even value is the",
        "index-build energy divided by median query energy per question.",
        "It is an approximate energy comparison, not a quality or cost",
        "break-even result. Model loading is excluded.",
        "",
        comparison.to_markdown(index=False)
        if not comparison.empty else "No matching model configurations found.",
        "",
        "## Interpretation",
        "",
        "- Block B bge-large has the highest median CPU indexing energy.",
        "- MiniLM has the lowest median CPU indexing energy in Block B.",
        "- In Block C, generation energy is much larger than retrieval",
        "  energy for the measured configurations.",
        "- For bge-small, generation energy per question increases as",
        "  top-k increases from 1 to 10.",
        "- The no-retrieval baseline has lower query energy, but its",
        "  answer quality must be considered separately.",
        "- Indexing is a one-time corpus preparation cost, whereas query",
        "  energy is incurred repeatedly as questions are processed.",
        "",
        "## Limitations",
        "",
        "- CPU energy measures processor-package energy, not whole-laptop",
        "  energy consumption.",
        "- RAM energy is a fixed 10 W estimate, not a direct measurement.",
        "- Screen, storage, fans, charger losses and network are excluded.",
        "- GPU energy is not included in this CPU + RAM comparison.",
        "- The CO2 figures depend on the assumed German grid factor.",
        "- Block A had session variation; the protocol records a session",
        "  that was approximately 25-30% slower.",
        "- Block C timed repeats use the same 20-question sample.",
        "- Resumed full-pass runs are separate sessions, not uninterrupted",
        "  timed runs.",
        "- The indexing and query comparisons come from different blocks",
        "  and experimental stages.",
        "- Results describe this machine, software and experimental setup.",
        "- Final figures should be rerun after the dataset is frozen.",
        "",
        "## Generated files",
        "",
        "- `indexing_summary.csv`",
        "- `query_summary.csv`",
        "- `combined_query_summary.csv`",
        "- `index_vs_query_comparison.csv`",
        "- `query_energy_per_question.png`",
        "- `footprint_summary.md`",
        "",
        "This is a first analysis version and requires final validation",
        "against the frozen dataset and protocol before submission.",
    ]

    report_path = OUT / "footprint_summary.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")

    print("Footprint analysis completed.")
    print(f"Outputs written to: {OUT}")
    print(f"Indexing groups: {len(index_summary)}")
    print(f"Query stage groups: {len(query_summary)}")
    print(f"Combined query groups: {len(combined_summary)}")
    print(f"Index-query comparisons: {len(comparison)}")


if __name__ == "__main__":
    main()
