"""Analyse indexing and query energy and estimated CO2 from the run log."""

from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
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
PROJECT_BLOCKS = ["A", "B", "C", "C-resume", "C-timed"]
QUERY_COUNTS = [100, 1_000, 10_000]


def add_energy_columns(df):
    df = df.copy()
    df["cpu_wh"] = pd.to_numeric(df["cpu_energy_kwh"], errors="coerce") * 1000
    df["ram_wh"] = RAM_POWER_W * pd.to_numeric(
        df["duration_s"], errors="coerce"
    ) / 3600
    df["cpu_ram_wh"] = df["cpu_wh"] + df["ram_wh"]

    for year, factor in CARBON_FACTORS.items():
        df[f"cpu_co2_{year}_g"] = df["cpu_wh"] / 1000 * factor
        df[f"ram_co2_{year}_g"] = df["ram_wh"] / 1000 * factor
        df[f"cpu_ram_co2_{year}_g"] = df["cpu_ram_wh"] / 1000 * factor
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

    raw_log = pd.read_csv(LOG)
    ok_project = raw_log[
        (raw_log["status"] == "ok")
        & raw_log["block"].isin(PROJECT_BLOCKS)
    ].copy()
    log = add_energy_columns(ok_project)

    # 1. Indexing cost: Block A and Block B index stages.
    indexing = log[
        (log["stage"] == "index") & log["block"].isin(["A", "B"])
    ].copy()
    index_groups = ["block"]
    for column in ["embed_model", "chunk_size", "overlap"]:
        if column in indexing.columns:
            index_groups.append(column)

    index_metrics = [
        "duration_s", "cpu_wh", "ram_wh", "cpu_ram_wh",
        "cpu_co2_2025_g", "cpu_ram_co2_2025_g",
        "cpu_co2_2024_g", "cpu_ram_co2_2024_g",
    ]
    index_summary = summarise(indexing, index_groups, index_metrics)
    index_summary.to_csv(
        OUT / "indexing_summary.csv", index=False, float_format="%.8f"
    )

    # 2. Query cost: Block C timed repeats, split into retrieval and generation.
    query = log[
        (log["block"] == "C-timed")
        & log["stage"].isin(["retrieve", "generate"])
    ].copy()
    query["cpu_wh_per_question"] = query["cpu_wh"] / query["n_questions"]
    query["ram_wh_per_question"] = query["ram_wh"] / query["n_questions"]
    query["cpu_ram_wh_per_question"] = (
        query["cpu_wh_per_question"] + query["ram_wh_per_question"]
    )
    for year, factor in CARBON_FACTORS.items():
        query[f"cpu_co2_{year}_g_per_question"] = (
            query["cpu_wh_per_question"] / 1000 * factor
        )
        query[f"cpu_ram_co2_{year}_g_per_question"] = (
            query["cpu_ram_wh_per_question"] / 1000 * factor
        )

    query_groups = ["embed_model", "top_k", "stage"]
    query_metrics = [
        "duration_s", "cpu_wh_per_question", "ram_wh_per_question",
        "cpu_ram_wh_per_question", "cpu_co2_2025_g_per_question",
        "cpu_ram_co2_2025_g_per_question", "cpu_co2_2024_g_per_question",
        "cpu_ram_co2_2024_g_per_question",
    ]
    query_summary = summarise(query, query_groups, query_metrics)
    query_summary.to_csv(
        OUT / "query_summary.csv", index=False, float_format="%.8f"
    )

    # 3. Combined retrieval + generation cost per question.
    combined = query.pivot_table(
        index=["embed_model", "top_k", "repeat"],
        columns="stage",
        values=["cpu_wh_per_question", "ram_wh_per_question"],
        aggfunc="first",
    )
    combined_rows = []
    for (model, k, repeat), values in combined.iterrows():
        retrieve_cpu = values.get(("cpu_wh_per_question", "retrieve"), 0)
        generate_cpu = values.get(("cpu_wh_per_question", "generate"), 0)
        retrieve_ram = values.get(("ram_wh_per_question", "retrieve"), 0)
        generate_ram = values.get(("ram_wh_per_question", "generate"), 0)

        retrieve_cpu = 0 if pd.isna(retrieve_cpu) else retrieve_cpu
        generate_cpu = 0 if pd.isna(generate_cpu) else generate_cpu
        retrieve_ram = 0 if pd.isna(retrieve_ram) else retrieve_ram
        generate_ram = 0 if pd.isna(generate_ram) else generate_ram

        cpu_wh = retrieve_cpu + generate_cpu
        ram_wh = retrieve_ram + generate_ram
        total_wh = cpu_wh + ram_wh
        row = {
            "embed_model": model, "top_k": k, "repeat": repeat,
            "cpu_wh_per_question": cpu_wh,
            "ram_wh_per_question": ram_wh,
            "cpu_ram_wh_per_question": total_wh,
        }
        for year, factor in CARBON_FACTORS.items():
            row[f"cpu_co2_{year}_g_per_question"] = cpu_wh / 1000 * factor
            row[f"cpu_ram_co2_{year}_g_per_question"] = (
                total_wh / 1000 * factor
            )
        combined_rows.append(row)

    combined_df = pd.DataFrame(combined_rows)
    combined_metrics = [
        "cpu_wh_per_question", "ram_wh_per_question",
        "cpu_ram_wh_per_question", "cpu_co2_2025_g_per_question",
        "cpu_ram_co2_2025_g_per_question", "cpu_co2_2024_g_per_question",
        "cpu_ram_co2_2024_g_per_question",
    ]
    combined_summary = summarise(
        combined_df, ["embed_model", "top_k"], combined_metrics
    )
    combined_summary.to_csv(
        OUT / "combined_query_summary.csv",
        index=False, float_format="%.8f"
    )

    # 4. One-time indexing versus per-question query cost.
    block_b = index_summary[index_summary["block"] == "B"]
    comparison_rows = []
    for _, index_row in block_b.iterrows():
        model = index_row["embed_model"]
        matching_query = combined_summary[
            (combined_summary["embed_model"] == model)
            & (combined_summary["top_k"] == 4)
        ]
        if matching_query.empty:
            continue
        query_row = matching_query.iloc[0]
        index_cpu = index_row["cpu_wh_median"]
        index_ram = index_row["ram_wh_median"]
        query_cpu = query_row["cpu_wh_per_question_median"]
        query_ram = query_row["ram_wh_per_question_median"]
        query_total = query_row["cpu_ram_wh_per_question_median"]
        comparison_rows.append({
            "embed_model": model,
            "index_cpu_wh_per_build": index_cpu,
            "index_ram_est_wh_per_build": index_ram,
            "index_cpu_ram_wh_per_build": index_cpu + index_ram,
            "index_cpu_co2_2025_g": index_row["cpu_co2_2025_g_median"],
            "index_cpu_ram_co2_2025_g":
                index_row["cpu_ram_co2_2025_g_median"],
            "query_cpu_wh_per_question": query_cpu,
            "query_ram_est_wh_per_question": query_ram,
            "query_cpu_ram_wh_per_question": query_total,
            "query_cpu_co2_2025_g_per_question":
                query_row["cpu_co2_2025_g_per_question_median"],
            "query_cpu_ram_co2_2025_g_per_question":
                query_row["cpu_ram_co2_2025_g_per_question_median"],
            "approx_break_even_questions":
                (index_cpu + index_ram) / query_total if query_total > 0 else float("nan"),
        })
    comparison = pd.DataFrame(comparison_rows)
    comparison.to_csv(
        OUT / "index_vs_query_comparison.csv",
        index=False, float_format="%.8f"
    )

    # 5. Total energy and CO2 for explicit query-volume assumptions.
    # Include one Block B index build plus the requested number of queries.
    scenarios = [
    ("bge-small", 4),
    ("bge-large", 4),
    ("bge-small", 10),
    ]
    volume_rows = []
    for model, k in scenarios:
        qrow = combined_summary[
            (combined_summary["embed_model"] == model)
            & (combined_summary["top_k"] == k)
        ]
        irow = block_b[block_b["embed_model"] == model]
        if qrow.empty or irow.empty:
            continue
        qrow = qrow.iloc[0]
        irow = irow.iloc[0]
        for n_questions in QUERY_COUNTS:
            cpu_total = (
                irow["cpu_wh_median"]
                + n_questions * qrow["cpu_wh_per_question_median"]
            )
            ram_total = (
                irow["ram_wh_median"]
                + n_questions * qrow["ram_wh_per_question_median"]
            )
            combined_total = cpu_total + ram_total
            row = {
                "embed_model": model, "top_k": k,
                "assumed_queries": n_questions,
                "includes_one_index_build": True,
                "total_cpu_wh_measured": cpu_total,
                "total_ram_wh_estimated": ram_total,
                "total_cpu_ram_wh": combined_total,
            }
            for year, factor in CARBON_FACTORS.items():
                row[f"cpu_co2_{year}_g"] = cpu_total / 1000 * factor
                row[f"cpu_ram_co2_{year}_g"] = (
                    combined_total / 1000 * factor
                )
            volume_rows.append(row)
    volume_summary = pd.DataFrame(volume_rows)
    volume_summary.to_csv(
        OUT / "query_volume_scenarios.csv",
        index=False, float_format="%.8f"
    )

    # 6. Whole-project total measured CPU energy for every successful
    # run-log row in A, B, C, C-resume and C-timed.
    project_total = {
        "included_blocks": ", ".join(PROJECT_BLOCKS),
        "successful_run_rows": len(log),
        "total_measured_cpu_energy_wh": log["cpu_wh"].sum(),
        "total_estimated_ram_energy_wh": log["ram_wh"].sum(),
        "total_cpu_ram_energy_wh": log["cpu_ram_wh"].sum(),
    }
    for year, factor in CARBON_FACTORS.items():
        project_total[f"total_cpu_co2_{year}_g"] = (
            project_total["total_measured_cpu_energy_wh"] / 1000 * factor
        )
        project_total[f"total_cpu_ram_co2_{year}_g"] = (
            project_total["total_cpu_ram_energy_wh"] / 1000 * factor
        )
    project_totals = pd.DataFrame([project_total])
    project_totals.to_csv(
        OUT / "whole_project_totals.csv",
        index=False, float_format="%.8f"
    )

    
    # 7. Cumulative energy plot: one index build at question zero,
    # followed by the median per-question CPU + estimated RAM slope.
    plot_scenarios = [
        ("bge-small", 4, "bge-small k=4"),
        ("bge-large", 4, "bge-large k=4"),
        ("bge-small", 10, "bge-small k=10"),
    ]

    fig, (ax_full, ax_zoom) = plt.subplots(
        1, 2, figsize=(14, 6)
    )

    full_x_values = [0, 100, 1_000, 10_000]
    zoom_x_values = [0, 10, 25, 50, 75, 100]

    for model, k, label in plot_scenarios:
        qrow = combined_summary[
            (combined_summary["embed_model"] == model)
            & (combined_summary["top_k"] == k)
        ]

        irow = block_b[
            block_b["embed_model"] == model
        ]

        if qrow.empty or irow.empty:
            continue

        start = irow.iloc[0]["cpu_ram_wh_median"]
        slope = qrow.iloc[0][
            "cpu_ram_wh_per_question_median"
        ]

        full_y_values = [
            start + n * slope for n in full_x_values
        ]
        zoom_y_values = [
            start + n * slope for n in zoom_x_values
        ]

        ax_full.plot(
            full_x_values,
            full_y_values,
            marker="o",
            label=label,
        )

        ax_zoom.plot(
            zoom_x_values,
            zoom_y_values,
            marker="o",
            label=label,
        )

    ax_full.set_xlabel("Number of questions")
    ax_full.set_ylabel(
        "Cumulative CPU + estimated RAM energy (Wh)"
    )
    ax_full.set_title("Full range: 0–10,000 questions")
    ax_full.grid(True, alpha=0.3)
    ax_full.legend()

    ax_zoom.set_xlabel("Number of questions")
    ax_zoom.set_ylabel(
        "Cumulative CPU + estimated RAM energy (Wh)"
    )
    ax_zoom.set_title("Break-even detail: 0–100 questions")
    ax_zoom.set_xlim(0, 100)
    ax_zoom.grid(True, alpha=0.3)
    ax_zoom.legend()

    fig.suptitle(
        "Cumulative energy: one index build plus query energy"
    )
    fig.tight_layout()
    fig.savefig(
        OUT / "cumulative_energy_vs_questions.png",
        dpi=200,
    )
    plt.close(fig)

    # 8. Existing query energy plot.
    if not combined_summary.empty:
        fig, ax = plt.subplots(figsize=(10, 6))
        for model in combined_summary["embed_model"].unique():
            part = combined_summary[
                combined_summary["embed_model"] == model
            ].sort_values("top_k")
            ax.plot(
                part["top_k"],
                part["cpu_ram_wh_per_question_median"] * 1000,
                marker="o", label=model,
            )
        ax.set_xlabel("Top-k retrieved chunks")
        ax.set_ylabel("CPU + estimated RAM energy (mWh/question)")
        ax.set_title("Query energy per question")
        ax.grid(True, alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(OUT / "query_energy_per_question.png", dpi=200)
        plt.close(fig)

    # 9. Markdown report.
    bsmall_k4 = combined_summary[
        (combined_summary["embed_model"] == "bge-small")
        & (combined_summary["top_k"] == 4)
    ]
    blarge_k4 = combined_summary[
        (combined_summary["embed_model"] == "bge-large")
        & (combined_summary["top_k"] == 4)
    ]
    if not bsmall_k4.empty and not blarge_k4.empty:
        small = bsmall_k4.iloc[0]
        large = blarge_k4.iloc[0]
        small_gen = query_summary[
            (query_summary["embed_model"] == "bge-small")
            & (query_summary["top_k"] == 4)
            & (query_summary["stage"] == "generate")
        ]
        small_ret = query_summary[
            (query_summary["embed_model"] == "bge-small")
            & (query_summary["top_k"] == 4)
            & (query_summary["stage"] == "retrieve")
        ]
        gen_cpu = small_gen.iloc[0]["cpu_wh_per_question_median"] if not small_gen.empty else float("nan")
        ret_cpu = small_ret.iloc[0]["cpu_wh_per_question_median"] if not small_ret.empty else float("nan")
    else:
        small = large = None
        gen_cpu = ret_cpu = float("nan")

    whole_cpu = project_total["total_measured_cpu_energy_wh"]
    whole_co2 = project_total["total_cpu_co2_2025_g"]
    lines = [
        "# RAG Footprint Analysis",
        "",
        "## Executive summary",
        "",
        "For bge-small at k=4, generation uses approximately "
        f"{fmt(gen_cpu, 3)} Wh of measured CPU energy per answer, while "
        f"retrieval uses approximately {fmt(ret_cpu, 4)} Wh per question. "
        "These are separate stage costs; generation is much larger.",
        "",
        "The one-time Block B index-build energy is approximately "
        "3.5 combined CPU + estimated-RAM query equivalents for bge-small "
        "and approximately 38 for bge-large at k=4. These are approximate "
        "energy break-even values, not quality or financial break-even points.",
        "",
        f"Across all {len(log)} successful run-log rows in A, B, C, "
        f"C-resume and C-timed, total measured CPU energy is "
        f"{fmt(whole_cpu, 3)} Wh and estimated CPU-only CO2 is "
        f"{fmt(whole_co2, 3)} g using the 2025 factor.",
        "",
        "## Measurement method",
        "",
        "- CPU energy is measured at the processor package.",
        "- RAM energy is estimated as 10 W multiplied by stage runtime.",
        "- CPU and estimated RAM energy are reported separately.",
        "- CPU-only CO2 is calculated from measured CPU energy.",
        "- CPU + RAM CO2 is calculated from measured CPU plus estimated RAM energy.",
        "- CO2 uses 344 g/kWh (2025) as the primary factor; 353 g/kWh (2024) is a sensitivity comparison.",
        "- CO2 values are estimates, not direct emissions measurements.",
        "- Indexing uses Block A and Block B index stages; query costs use four official Block C timed repeats.",
        "- Pilot, setup and quality-only runs are excluded from indexing/query comparisons.",
        "- Model loading is not included in the indexing-stage totals.",
        "",
        "## Indexing cost",
        "",
        index_summary.to_markdown(index=False),
        "",
        "## Query cost by stage",
        "",
        query_summary.to_markdown(index=False),
        "",
        "## Combined retrieval and generation cost per question",
        "",
        combined_summary.to_markdown(index=False),
        "",
        "## Indexing plus assumed query volumes",
        "",
        "Each row includes one index build plus the stated number of queries. "
        "CPU CO2 is based on measured CPU energy alone; CPU + RAM CO2 also "
        "includes the protocol's estimated RAM energy.",
        "",
        volume_summary.to_markdown(index=False),
        "",
        "## Whole-project energy total",
        "",
        "This total includes every successful run-log row in blocks A, B, C, "
        "C-resume and C-timed, including successful load, index, retrieve, "
        "generate and idle rows. It excludes failed/excluded rows and other blocks.",
        "",
        project_totals.to_markdown(index=False),
        "",
        "## One-time indexing versus repeated query cost",
        "",
        comparison.to_markdown(index=False)
        if not comparison.empty else "No matching model configurations found.",
        "",
        "## Interpretation",
        "",
        "- For bge-small k=4, generation CPU energy is approximately 0.17 Wh per answer, compared with approximately 0.0001 Wh for retrieval.",
        "- Increasing top-k increases query energy for bge-small.",
        "- The no-retrieval baseline has lower query energy, but answer quality must be considered separately.",
        "- Indexing is a one-time corpus preparation cost, whereas query energy is incurred repeatedly.",
        "",
        "## Limitations",
        "",
        "- CPU energy measures processor-package energy, not whole-laptop energy consumption.",
        "- RAM energy is a fixed 10 W estimate, not a direct measurement.",
        "- Screen, storage, fans, charger losses and network are excluded.",
        "- The laptop has no GPU.",
        "- The CO2 figures depend on the assumed German grid factor.",
        "- Block A had session variation; the protocol records a session approximately 25-30% slower.",
        "- Block C timed repeats use the same 20-question sample.",
        "- Resumed full-pass runs are separate sessions, not uninterrupted timed runs.",
        "- Indexing and query comparisons come from different blocks and experimental stages.",
        "- Results describe this machine, software and experimental setup.",
        "",
        "## Generated files",
        "",
        "- `indexing_summary.csv`",
        "- `query_summary.csv`",
        "- `combined_query_summary.csv`",
        "- `index_vs_query_comparison.csv`",
        "- `query_volume_scenarios.csv`",
        "- `whole_project_totals.csv`",
        "- `query_energy_per_question.png`",
        "- `cumulative_energy_vs_questions.png`",
        "- `footprint_summary.md`",
    ]
    (OUT / "footprint_summary.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    print("Footprint analysis completed.")
    print(f"Outputs written to: {OUT}")
    print(f"Successful project run rows: {len(log)}")
    print(f"Total measured CPU energy: {whole_cpu:.6f} Wh")
    print(f"Total estimated CPU-only CO2 (2025): {whole_co2:.6f} g")
    print(f"Indexing groups: {len(index_summary)}")
    print(f"Query stage groups: {len(query_summary)}")
    print(f"Combined query groups: {len(combined_summary)}")
    print(f"Index-query comparisons: {len(comparison)}")
    print(f"Query-volume scenarios: {len(volume_summary)}")


if __name__ == "__main__":
    main()
