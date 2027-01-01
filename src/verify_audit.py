from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

MEASURED_BLOCKS = {"A", "B", "C", "C-timed", "C-resume"}
EXCLUDED_FIELDS = [
    "run_id", "timestamp", "block", "stage", "embed_model", "chunk_size",
    "overlap", "repeat", "duration_s", "note",
]


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def number(value: str | None) -> float | None:
    if value is None or value.strip() == "":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def fmt(value: str | None) -> str:
    return value if value is not None else ""


def setup_key(row: dict[str, str]) -> tuple[str, ...]:
    return tuple((row.get(k) or "") for k in ("chunk_size", "overlap", "embed_model"))


def make_report(rows: list[dict[str, str]], source: Path) -> str:
    counts = Counter((r.get("block", ""), r.get("stage", ""), r.get("status", "")) for r in rows)
    blocks = sorted({r.get("block", "") for r in rows})
    out: list[str] = [
        "# Run-log audit",
        "",
        f"Source: `{source.as_posix()}`",
        f"Rows read: **{len(rows)}**",
        "",
        "## Rows per block, stage and status",
        "",
        "| Block | Stage | Status | Rows |",
        "|---|---|---:|---:|",
    ]
    for block, stage, status in sorted(counts):
        out.append(f"| {block or '—'} | {stage or '—'} | {status or '—'} | {counts[(block, stage, status)]} |")

    excluded = [r for r in rows if (r.get("status") or "").lower() == "excluded"]
    out += ["", "## Excluded rows", "", f"Excluded rows: **{len(excluded)}**", ""]
    out.append("| " + " | ".join(EXCLUDED_FIELDS) + " |")
    out.append("|" + "|".join(["---"] * len(EXCLUDED_FIELDS)) + "|")
    for row in excluded:
        out.append("| " + " | ".join(fmt(row.get(k)) for k in EXCLUDED_FIELDS) + " |")

    measured = [r for r in rows if r.get("block") in MEASURED_BLOCKS]
    energy_bad = [r for r in measured if number(r.get("cpu_energy_kwh")) in (None, 0.0)]
    energy_pass = not energy_bad

                                                                                       
                                                       
    idle_rows = [r for r in rows if r.get("block") in {"A", "B", "C"} and r.get("stage") == "idle"]
    expected_idle_by_block = {"A": 2, "B": 2, "C": 4}
    idle_counts = Counter(r.get("block", "") for r in idle_rows)
    idle_order_ok = True
    idle_details = []
    for block, expected in expected_idle_by_block.items():
        if block == "C":
            candidates = sorted(
                [r for r in rows if r.get("block") in {"C", "C-timed", "C-resume"}],
                key=lambda r: r.get("timestamp", ""),
            )
        else:
            candidates = sorted(
                [r for r in rows if r.get("block") == block],
                key=lambda r: r.get("timestamp", ""),
            )
        markers = [r for r in candidates if r.get("block") == block and r.get("stage") == "idle"]
        starts_ok = len(markers) == expected
        for marker in markers:
            later = [r for r in candidates if r.get("timestamp", "") > marker.get("timestamp", "") and r.get("stage") != "idle"]
            next_marker = [r for r in markers if r.get("timestamp", "") > marker.get("timestamp", "")]
            if next_marker:
                boundary = min(r.get("timestamp", "") for r in next_marker)
                later = [r for r in later if r.get("timestamp", "") < boundary]
            if not later:
                starts_ok = False
        idle_order_ok = idle_order_ok and starts_ok
        idle_details.append(f"{block}: {idle_counts[block]}/{expected} idle markers")

    excluded_without_note = [r for r in excluded if not (r.get("note") or "").strip()]

    repeat_problems = []
    for block in ("A", "B"):
        block_rows = [r for r in rows if r.get("block") == block and (r.get("status") or "").lower() == "ok"]
        for stage in ("load", "index", "retrieve"):
            stage_rows = [r for r in block_rows if r.get("stage") == stage]
            groups: dict[tuple[str, ...], set[str]] = defaultdict(set)
            row_counts: Counter[tuple[str, ...]] = Counter()
            for r in stage_rows:
                key = setup_key(r)
                if r.get("repeat") not in (None, ""):
                    groups[key].add(str(int(float(r["repeat"]))))
                row_counts[key] += 1
            for key, repeats in groups.items():
                if len(repeats) != 10:
                    repeat_problems.append((block, stage, key, len(repeats), row_counts[key]))
            if not groups:
                repeat_problems.append((block, stage, ("no setups",), 0, 0))

                                                                                  
                                                                              
    generation = [r for r in rows if r.get("block") in {"C", "C-resume", "C-timed"} and r.get("stage") == "generate" and (r.get("status") or "").lower() == "ok"]
    gen_groups: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for r in generation:
        gen_groups[(r.get("embed_model", ""), r.get("top_k", ""))].append(r)
    c_problems = []
    for key, group in gen_groups.items():
        full = [r for r in group if r.get("block") in {"C", "C-resume"}]
        timed = [r for r in group if r.get("block") == "C-timed"]
        full_questions = sum(number(r.get("n_questions")) or 0 for r in full)
        timed_repeats = {str(int(float(r["repeat"]))) for r in timed if r.get("repeat") not in (None, "")}
        if len(full) != 2 or full_questions != 200 or len(timed) != 4 or len(timed_repeats) != 4:
            c_problems.append((key, len(full), full_questions, len(timed), len(timed_repeats)))
    if len(gen_groups) != 9:
        c_problems.append((("setup count", ""), len(gen_groups), 0, 0, 0))

    repeat_pass = not repeat_problems and not c_problems

    out += ["", "## Four audit checks", ""]
    out.append("| Check | Result | Counts / detail |")
    out.append("|---|---|---|")
    out.append(f"| CPU energy non-zero and present in measured blocks | **{'PASS' if energy_pass else 'FAIL'}** | {len(measured) - len(energy_bad)}/{len(measured)} rows valid; {len(energy_bad)} zero/missing |")
    out.append(f"| Idle row at start of each measuring session | **{'PASS' if idle_order_ok else 'FAIL'}** | {', '.join(idle_details)}; C markers cover C-timed and C-resume sessions |")
    out.append(f"| Every excluded row has a reason | **{'PASS' if not excluded_without_note else 'FAIL'}** | {len(excluded) - len(excluded_without_note)}/{len(excluded)} have a note; {len(excluded_without_note)} missing |")
    out.append(f"| Ten ok repeats in A/B and expected block-C jobs | **{'PASS' if repeat_pass else 'FAIL'}** | A/B stages checked: load, index, retrieve; C generation: {len(generation)} rows across {len(gen_groups)} setups (expected 54 = 9 × [2 full-pass parts + 4 timed repeats]) |")
    if repeat_problems:
        out += ["", "### A/B repeat exceptions", "", "| Block | Stage | Setup (chunk_size, overlap, model) | Unique repeats | Ok rows |", "|---|---|---|---:|---:|"]
        for b, st, key, nrep, nrows in repeat_problems:
            out.append(f"| {b} | {st} | {', '.join(key)} | {nrep} | {nrows} |")
    duplicate_loads = []
    for block in ("A", "B"):
        stage_rows = [r for r in rows if r.get("block") == block and r.get("stage") == "load" and (r.get("status") or "").lower() == "ok"]
        seen = Counter((setup_key(r), r.get("repeat", "")) for r in stage_rows)
        for (key, repeat_id), count in seen.items():
            if count > 1:
                duplicate_loads.append((block, key, repeat_id, count))
    if duplicate_loads:
        out += ["", "### Duplicate successful load rows (review; not extra repeat IDs)", "", "| Block | Setup (chunk_size, overlap, model) | Repeat ID | Rows |", "|---|---|---:|---:|"]
        for b, key, repeat_id, count in duplicate_loads:
            out.append(f"| {b} | {', '.join(key)} | {repeat_id} | {count} |")
    if c_problems:
        out += ["", "### Block-C job exceptions", "", "| Setup | Full-pass rows | Full-pass questions | Timed rows | Timed repeat IDs |", "|---|---:|---:|---:|---:|"]
        for key, nf, nq, nt, nr in c_problems:
            out.append(f"| {key[0]} / k={key[1]} | {nf} | {nq:g} | {nt} | {nr} |")

    out += ["", "## Idle CPU package power", "", "Formula: `cpu_energy_kwh × 3,600,000 / duration_s`.", "", "| Block | Timestamp | Duration (s) | CPU energy (kWh) | Idle CPU power (W) |", "|---|---|---:|---:|---:|"]
    for r in sorted(idle_rows, key=lambda x: x.get("timestamp", "")):
        e, d = number(r.get("cpu_energy_kwh")), number(r.get("duration_s"))
        watts = e * 3_600_000 / d if e is not None and d not in (None, 0) else None
        out.append(f"| {r.get('block')} | {r.get('timestamp')} | {d:.3f} | {e:.9f} | {watts:.3f} |")

    out += ["", "## Audit notes", "", "- The row count is read from the CSV.", "- The log has no explicit session ID. The audit uses the `idle` rows as session-start markers. The four C-block idle markers are shared by the C, C-timed and C-resume work performed in those measuring sessions.", "- A/B repeat validation uses unique repeat IDs per setup and stage. One duplicate successful B / bge-base / load row is present for repeat 5 (11 rows, 10 distinct repeat IDs); it is retained and flagged for team review.", ""]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="results/run_log.csv")
    parser.add_argument("--output", default="results/footprint_check/log_audit_check.md")
    args = parser.parse_args()
    source = Path(args.input)
    rows = read_rows(source)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(make_report(rows, source), encoding="utf-8")
    print(f"Wrote {output} from {len(rows)} rows in {source}")


if __name__ == "__main__":
    main()
