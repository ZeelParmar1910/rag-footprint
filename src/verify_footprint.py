from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GRID_2025 = 344.0
GRID_2024 = 353.0
MEASURED_BLOCKS = {"A", "B", "C", "C-timed", "C-resume"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def num(v: str | None) -> float | None:
    if v is None or v.strip() == "":
        return None
    try:
        return float(v)
    except ValueError:
        return None


def median(values: list[float]) -> float:
    values = sorted(values)
    n = len(values)
    if not n:
        return float("nan")
    m = n // 2
    return values[m] if n % 2 else (values[m - 1] + values[m]) / 2


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def clean(v: float) -> str:
    return f"{v:.9f}" if math.isfinite(v) else ""


def setup_label(r: dict[str, str]) -> str:
    if r.get("block") == "A":
        return f"chunk={r.get('chunk_size')}, overlap={r.get('overlap')}"
    return f"model={r.get('embed_model')}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="results/run_log.csv")
    parser.add_argument("--output-dir", default="results/footprint_check")
    args = parser.parse_args()
    source = Path(args.input)
    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    rows = read_csv(source)
    ok = [r for r in rows if (r.get("status") or "").lower() == "ok"]

                                                                                
    idx_groups = defaultdict(list)
    for r in ok:
        if r.get("block") in {"A", "B"} and r.get("stage") == "index":
            key = (r.get("block", ""), r.get("chunk_size", ""), r.get("overlap", ""), r.get("embed_model", ""))
            idx_groups[key].append(r)
    indexing = []
    for key, group in sorted(idx_groups.items()):
        cpu = [num(r.get("cpu_energy_kwh")) for r in group]
        ram = [num(r.get("ram_energy_kwh")) for r in group]
        cpu = [x for x in cpu if x is not None]
        ram = [x for x in ram if x is not None]
        indexing.append({
            "block": key[0], "chunk_size": key[1], "overlap": key[2], "embed_model": key[3],
            "n_ok_repeats": len(group), "cpu_energy_kwh_median_measured": clean(median(cpu)),
            "ram_energy_kwh_median_estimated": clean(median(ram)),
            "combined_energy_kwh_estimated": clean(median(cpu) + median(ram)),
        })
    write_csv(outdir / "indexing_energy.csv", indexing, list(indexing[0].keys()) if indexing else ["block"])

                                                                                   
                                                                                        
    retrieval_groups = defaultdict(list)
    for r in ok:
        if r.get("block") in MEASURED_BLOCKS and r.get("stage") == "retrieve":
            key = (r.get("block", ""), r.get("chunk_size", ""), r.get("overlap", ""), r.get("embed_model", ""), r.get("top_k", ""))
            retrieval_groups[key].append(r)
    query_rows = []
    for key, group in sorted(retrieval_groups.items()):
        cpu_per_q, ram_per_q = [], []
        for r in group:
            nq = num(r.get("n_questions"))
            cpu, ram = num(r.get("cpu_energy_kwh")), num(r.get("ram_energy_kwh"))
            if nq and cpu is not None and ram is not None:
                cpu_per_q.append(cpu / nq)
                ram_per_q.append(ram / nq)
        query_rows.append({
            "stage": "retrieve", "block": key[0], "chunk_size": key[1], "overlap": key[2],
            "embed_model": key[3], "top_k": key[4], "n_runs": len(group),
            "cpu_kwh_per_question_median_measured": clean(median(cpu_per_q)),
            "ram_kwh_per_question_median_estimated": clean(median(ram_per_q)),
        })

                                                                                 
    gen_full_groups = defaultdict(list)
    for r in ok:
        if r.get("block") in {"C", "C-resume"} and r.get("stage") == "generate":
            gen_full_groups[(r.get("embed_model", ""), r.get("top_k", ""))].append(r)
    for key, group in sorted(gen_full_groups.items()):
        nq = sum(num(r.get("n_questions")) or 0 for r in group)
        cpu = sum(num(r.get("cpu_energy_kwh")) or 0 for r in group)
        ram = sum(num(r.get("ram_energy_kwh")) or 0 for r in group)
        query_rows.append({
            "stage": "generate_full_pass", "block": "C+C-resume", "chunk_size": "512", "overlap": "0.1",
            "embed_model": key[0], "top_k": key[1], "n_runs": len(group),
            "cpu_kwh_per_question_median_measured": clean(cpu / nq if nq else float("nan")),
            "ram_kwh_per_question_median_estimated": clean(ram / nq if nq else float("nan")),
        })

                                                                         
    gen_timed_groups = defaultdict(list)
    for r in ok:
        if r.get("block") == "C-timed" and r.get("stage") == "generate":
            gen_timed_groups[(r.get("embed_model", ""), r.get("top_k", ""))].append(r)
    for key, group in sorted(gen_timed_groups.items()):
        cpu = [(num(r.get("cpu_energy_kwh")) or 0) / (num(r.get("n_questions")) or 1) for r in group]
        ram = [(num(r.get("ram_energy_kwh")) or 0) / (num(r.get("n_questions")) or 1) for r in group]
        query_rows.append({
            "stage": "generate_timed", "block": "C-timed", "chunk_size": "512", "overlap": "0.1",
            "embed_model": key[0], "top_k": key[1], "n_runs": len(group),
            "cpu_kwh_per_question_median_measured": clean(median(cpu)),
            "ram_kwh_per_question_median_estimated": clean(median(ram)),
        })
    write_csv(outdir / "query_energy_per_question.csv", query_rows, [
        "stage", "block", "chunk_size", "overlap", "embed_model", "top_k", "n_runs",
        "cpu_kwh_per_question_median_measured", "ram_kwh_per_question_median_estimated",
    ])

                                                                                    
                                                                                      
    model_index = {}
    for r in indexing:
        if r["block"] == "B" and r["chunk_size"] == "512" and r["overlap"] == "0.1":
            model_index[r["embed_model"]] = r
    def timed_retrieval(model: str, k: str) -> tuple[float, float]:
        matches = [r for r in query_rows if r["stage"] == "retrieve" and r["block"] == "C-timed" and r["embed_model"] == model and str(r["top_k"]) == k]
        if not matches:
            return float("nan"), float("nan")
        return num(matches[0]["cpu_kwh_per_question_median_measured"]) or float("nan"), num(matches[0]["ram_kwh_per_question_median_estimated"]) or float("nan")
    def timed_generation(model: str, k: str) -> tuple[float, float]:
        matches = [r for r in query_rows if r["stage"] == "generate_timed" and r["embed_model"] == model and str(r["top_k"]) == k]
        if not matches:
            return float("nan"), float("nan")
        return num(matches[0]["cpu_kwh_per_question_median_measured"]) or float("nan"), num(matches[0]["ram_kwh_per_question_median_estimated"]) or float("nan")

    comparisons = []
    selected = [("baseline", "bge-small", "4"), ("bge-base", "bge-base", "4"), ("bge-large", "bge-large", "4"), ("minilm", "minilm", "4"), ("bge-small k=10", "bge-small", "10")]
    for label, model, k in selected:
        idx = model_index.get(model)
        if not idx:
            continue
        idx_cpu = num(idx["cpu_energy_kwh_median_measured"]) or float("nan")
        idx_ram = num(idx["ram_energy_kwh_median_estimated"]) or float("nan")
        ret_cpu, ret_ram = timed_retrieval(model, k)
        gen_cpu, gen_ram = timed_generation(model, k)
        q_cpu, q_ram = ret_cpu + gen_cpu, ret_ram + gen_ram
        q_total = q_cpu + q_ram
        idx_total = idx_cpu + idx_ram
        comparisons.append({
            "comparison": label, "embed_model": model, "top_k": k,
            "index_cpu_kwh_measured": clean(idx_cpu), "index_ram_kwh_estimated": clean(idx_ram),
            "retrieval_cpu_kwh_per_question_measured": clean(ret_cpu), "retrieval_ram_kwh_per_question_estimated": clean(ret_ram),
            "generation_cpu_kwh_per_question_measured": clean(gen_cpu), "generation_ram_kwh_per_question_estimated": clean(gen_ram),
            "query_cpu_kwh_per_question_measured": clean(q_cpu), "query_ram_kwh_per_question_estimated": clean(q_ram),
            "break_even_questions_cpu_only": clean(idx_cpu / q_cpu if q_cpu > 0 else float("nan")),
            "break_even_questions_cpu_plus_estimated_ram": clean(idx_total / q_total if q_total > 0 else float("nan")),
        })
    write_csv(outdir / "break_even.csv", comparisons, list(comparisons[0].keys()) if comparisons else ["comparison"])

    scenario_rows = []
    for c in comparisons:
        idx_cpu = num(c["index_cpu_kwh_measured"]) or 0
        idx_ram = num(c["index_ram_kwh_estimated"]) or 0
        q_cpu = num(c["query_cpu_kwh_per_question_measured"]) or 0
        q_ram = num(c["query_ram_kwh_per_question_estimated"]) or 0
        for n in (100, 1000, 10000):
            cpu_total = idx_cpu + n * q_cpu
            ram_total = idx_ram + n * q_ram
            scenario_rows.append({
                "comparison": c["comparison"], "assumed_queries": n,
                "index_cpu_kwh_measured": clean(idx_cpu), "query_cpu_kwh_measured": clean(n * q_cpu),
                "total_cpu_kwh_measured": clean(cpu_total), "index_ram_kwh_estimated": clean(idx_ram),
                "query_ram_kwh_estimated": clean(n * q_ram), "total_ram_kwh_estimated": clean(ram_total),
                "total_energy_kwh_including_ram_estimate": clean(cpu_total + ram_total),
                "co2_2025_g_estimate_344_g_per_kwh": clean((cpu_total + ram_total) * GRID_2025),
                "co2_2024_g_sensitivity_estimate_353_g_per_kwh": clean((cpu_total + ram_total) * GRID_2024),
            })
    write_csv(outdir / "query_scenarios.csv", scenario_rows, list(scenario_rows[0].keys()) if scenario_rows else ["comparison"])

                                                                                            
    project_rows = [r for r in ok if r.get("block") in MEASURED_BLOCKS]
    total_cpu = sum(num(r.get("cpu_energy_kwh")) or 0 for r in project_rows)
    total_ram = sum(num(r.get("ram_energy_kwh")) or 0 for r in project_rows)
    totals = [{
        "ok_measured_rows_A_B_C_Ctimed_Cresume": len(project_rows),
        "total_cpu_energy_kwh_measured": clean(total_cpu),
        "total_ram_energy_kwh_estimated": clean(total_ram),
        "total_energy_kwh_including_ram_estimate": clean(total_cpu + total_ram),
        "co2_2025_g_estimate_344_g_per_kwh": clean((total_cpu + total_ram) * GRID_2025),
        "co2_2024_g_sensitivity_estimate_353_g_per_kwh": clean((total_cpu + total_ram) * GRID_2024),
    }]
    write_csv(outdir / "project_totals.csv", totals, list(totals[0].keys()))

                                                                                      
    fig, ax = plt.subplots(figsize=(9, 5.5))
    x = list(range(0, 10001, 100))
    for label in ("baseline", "bge-large", "bge-small k=10"):
        c = next((z for z in comparisons if z["comparison"] == label), None)
        if not c:
            continue
        start = (num(c["index_cpu_kwh_measured"]) or 0) + (num(c["index_ram_kwh_estimated"]) or 0)
        perq = (num(c["query_cpu_kwh_per_question_measured"]) or 0) + (num(c["query_ram_kwh_per_question_estimated"]) or 0)
        ax.plot(x, [start + n * perq for n in x], label=label)
    ax.set_xlabel("Assumed answered questions")
    ax.set_ylabel("Cumulative energy (kWh; RAM component estimated)")
    ax.set_title("One-time index build plus per-question query energy")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(outdir / "index_vs_query_energy.png", dpi=180)
    plt.close(fig)

                                                      
    md = [
        "# Footprint analysis",
        "",
        f"Source: `{source.as_posix()}`. Only `status=ok` rows are used. CPU energy is measured; RAM energy is estimated using the protocol's fixed 10 W assumption. All CO2 values are estimates.",
        "",
        "## Indexing energy",
        "",
        "`indexing_energy.csv` reports median one-time index-stage energy for every A/B setup, with measured CPU and estimated RAM in separate columns.",
        "",
        "## Query energy per question",
        "",
        "`query_energy_per_question.csv` keeps retrieval and generation separate. It includes block-C full-pass energy (C + C-resume divided by 200 questions) and the median of the four C-timed generation repeats. C-timed retrieval rows are reported separately from A/B retrieval rows because the question samples differ.",
        "",
        "## Break-even and query scenarios",
        "",
        "`break_even.csv` compares the block-B index build for each embedding model at the baseline chunking setup with timed block-C query energy. Break-even is reported both CPU-only and including estimated RAM. `query_scenarios.csv` states the assumed query counts (100, 1,000 and 10,000) and adds index and query energy explicitly.",
        "",
        "## CO2 estimates",
        "",
        "CO2 estimate = total energy × 344 g/kWh (UBA 2025). Sensitivity estimate = total energy × 353 g/kWh (2024). RAM energy remains an estimate; CPU energy is measured.",
        "",
        "## Whole-project measured blocks",
        "",
        f"Across {len(project_rows)} successful rows in A, B, C, C-timed and C-resume, measured CPU energy is **{total_cpu:.9f} kWh**. RAM energy is **{total_ram:.9f} kWh (estimate)**. Combined energy is **{total_cpu + total_ram:.9f} kWh (RAM component estimated)**. CO2 is **{(total_cpu + total_ram) * GRID_2025:.3f} g estimate** at 344 g/kWh and **{(total_cpu + total_ram) * GRID_2024:.3f} g estimate** at 353 g/kWh.",
        "",
        "## Plot",
        "",
        "![Index build plus per-query energy](index_vs_query_energy.png)",
        "",
        "## Scope notes",
        "",
        "- Indexing uses stage `index` only; model loading is not folded into the index-build figure.",
        "- Full-pass generation energy sums the first and resumed 100-question portions; it is divided by 200.",
        "- Timed per-question generation and retrieval use the four C-timed repeats, with each run divided by its logged `n_questions` before taking the median.",
        "- Break-even and scenarios use CPU measured + RAM estimated. They exclude unmeasured laptop components and should not be read as whole-device energy.",
        "",
    ]
    (outdir / "footprint_summary.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote footprint outputs to {outdir}")


if __name__ == "__main__":
    main()
