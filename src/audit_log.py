
"""Audit results/run_log.csv and write results/log_audit.md.

This script reads the run log only. It never changes experiment data.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "results" / "run_log.csv"
OUT_PATH = ROOT / "results" / "log_audit.md"

MEASURED_BLOCKS = {"A", "B", "C", "C-timed", "C-resume"}
EXPERIMENT_BLOCKS = {
    "A", "B", "C-pilot", "C-pilot2", "C", "C-timed", "C-resume"
}

EXCLUDED_COLUMNS = [
    "run_id", "timestamp", "block", "stage", "embed_model",
    "chunk_size", "overlap", "repeat", "duration_s", "note",
]


def fmt(value):
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def markdown_table(frame):
    if frame.empty:
        return "_None._"

    frame = frame.copy().fillna("")
    headers = list(frame.columns)

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]

    for row in frame.itertuples(index=False, name=None):
        lines.append(
            "| " + " | ".join(
                fmt(v).replace("|", r"\|").replace("\n", " ")
                for v in row
            ) + " |"
        )

    return "\n".join(lines)


def main():
    if not LOG_PATH.exists():
        raise FileNotFoundError(f"Missing run log: {LOG_PATH}")

    log = pd.read_csv(LOG_PATH)

    required = {
        "run_id", "timestamp", "block", "stage", "embed_model",
        "chunk_size", "overlap", "top_k", "n_questions", "repeat",
        "duration_s", "cpu_energy_kwh", "status", "note",
    }

    missing = required - set(log.columns)
    if missing:
        raise ValueError(
            f"run_log.csv is missing columns: {sorted(missing)}"
        )

    log["timestamp_parsed"] = pd.to_datetime(
        log["timestamp"], errors="coerce"
    )
    log["cpu_energy_kwh_num"] = pd.to_numeric(
        log["cpu_energy_kwh"], errors="coerce"
    )
    log["duration_s_num"] = pd.to_numeric(
        log["duration_s"], errors="coerce"
    )

    # a) Counts by block, stage and status.
    counts = (
        log.groupby(
            ["block", "stage", "status"], dropna=False
        )
        .size()
        .reset_index(name="rows")
        .sort_values(
            ["block", "stage", "status"], kind="stable"
        )
    )

    # b) Every excluded row, copied from the source columns.
    excluded = log.loc[
        log["status"].eq("excluded"), EXCLUDED_COLUMNS
    ].copy()

    # c1) CPU energy must be present and non-zero in every measured row.
    measured = log[log["block"].isin(MEASURED_BLOCKS)]

    bad_energy = measured[
        measured["cpu_energy_kwh_num"].isna()
        | measured["cpu_energy_kwh_num"].eq(0)
    ]

    energy_pass = bad_energy.empty

    # c2) Identify sessions using the latest preceding idle row.
    ordered = log.sort_values(
        "timestamp_parsed", kind="stable"
    ).copy()

    ordered["session_idle_id"] = (
        ordered["run_id"]
        .where(ordered["stage"].eq("idle"))
        .ffill()
    )

    measured_ordered = ordered[
        ordered["block"].isin(MEASURED_BLOCKS)
    ]

    sessions_with_measurements = (
        measured_ordered["session_idle_id"].dropna().nunique()
    )

    measured_rows_without_idle = (
        measured_ordered["session_idle_id"].isna().sum()
    )

    idle_pass = (
        sessions_with_measurements > 0
        and measured_rows_without_idle == 0
    )

    # c3) Every excluded row must have a non-blank note.
    excluded_note_missing = (
        excluded["note"].isna()
        | excluded["note"].astype(str).str.strip().eq("")
    )

    note_pass = not excluded_note_missing.any()

    # c4) Exactly 10 successful repeats per measured setup and stage.
    # Idle rows are session baselines, not experimental repeats.
    setup_cols = [
        "stage", "embed_model", "chunk_size",
        "overlap", "top_k", "n_questions",
    ]

    repeat_data = log[
        log["block"].isin(["A", "B"])
        & log["stage"].isin(["load", "index", "retrieve"])
        & log["status"].eq("ok")
    ]

    repeat_counts = (
        repeat_data
        .groupby(
            ["block"] + setup_cols, dropna=False
        )["repeat"]
        .nunique()
        .reset_index(name="ok_repeats")
    )

    repeat_failures = repeat_counts[
        repeat_counts["ok_repeats"].ne(10)
    ]

    repeat_pass = (
        repeat_failures.empty and not repeat_counts.empty
    )

    # Block C expected official generation jobs.
    generation_counts = (
        log[
            log["stage"].eq("generate")
            & log["block"].isin(
                ["C", "C-resume", "C-timed"]
            )
        ]
        .groupby("block")
        .size()
        .to_dict()
    )

    expected_generation = {
        "C": 9,
        "C-resume": 9,
        "C-timed": 36,
    }

    generation_pass = all(
        generation_counts.get(block, 0) == expected
        for block, expected in expected_generation.items()
    )

    # d) Idle CPU power, retaining all idle rows.
    idle = log[log["stage"].eq("idle")].copy()

    idle["cpu_power_w"] = (
        idle["cpu_energy_kwh_num"]
        * 3_600_000
        / idle["duration_s_num"]
    )

    idle_report = idle[
        [
            "run_id", "timestamp", "block", "duration_s",
            "cpu_energy_kwh", "cpu_power_w", "note",
        ]
    ].copy()

    idle_report["session_type"] = idle_report["block"].map(
        lambda b: (
            "experimental session"
            if b in EXPERIMENT_BLOCKS
            else "setup/self-test"
        )
    )

    checks = pd.DataFrame(
        [
            [
                "Non-zero CPU energy in measured blocks",
                "PASS" if energy_pass else "FAIL",
                (
                    f"{len(measured) - len(bad_energy)} / "
                    f"{len(measured)} rows valid; "
                    f"{len(bad_energy)} missing/zero"
                ),
            ],
            [
                "Idle row at start of each inferred measuring session",
                "PASS" if idle_pass else "FAIL",
                (
                    f"{sessions_with_measurements} sessions identified; "
                    f"{measured_rows_without_idle} measured rows "
                    "before any idle row"
                ),
            ],
            [
                "Reason recorded on every excluded row",
                "PASS" if note_pass else "FAIL",
                (
                    f"{len(excluded) - int(excluded_note_missing.sum())} "
                    f"/ {len(excluded)} excluded rows have notes"
                ),
            ],
            [
                "10 successful repeats in A/B and expected Block C generation jobs",
                "PASS" if repeat_pass and generation_pass else "FAIL",
                (
                    f"A/B repeat groups failing: {len(repeat_failures)}; "
                    f"Block C generate counts: {generation_counts}; "
                    f"expected: {expected_generation}"
                ),
            ],
        ],
        columns=["Check", "Result", "Counts/details"],
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Run log audit",
        "",
        f"Source: `results/run_log.csv` ({len(log)} rows).",
        "",
        "The audit reports the file as found; it does not edit the log.",
        "",
        "## Rows per block, stage and status",
        "",
        markdown_table(counts),
        "",
        "## Excluded rows",
        "",
        f"Total excluded rows: **{len(excluded)}**.",
        "",
        markdown_table(excluded),
        "",
        "## Audit checks",
        "",
        markdown_table(checks),
        "",
        "## Idle CPU power by session",
        "",
        (
            "Calculated as `cpu_energy_kwh times 3,600,000 / duration_s` "
            "(W). Setup/self-test idle rows are shown separately and are "
            "not treated as experimental session baselines."
        ),
        markdown_table(idle_report),
        "",
        "## Notes",
        "",
        f"- Current log row count: **{len(log)}**.",
        (
            "- Block C generation-job expectations are 9 in `C`, "
            "9 in `C-resume`, and 36 in `C-timed`, corresponding "
            "to 9 setups and four timed repeats."
        ),
        (
            "- Session detection uses the latest preceding idle row "
            "in timestamp order. Review session boundaries if the "
            "logging process uses a different session convention."
        ),
        "",
    ]

    OUT_PATH.write_text(
        "\n".join(lines), encoding="utf-8"
    )

    print(f"Audited {len(log)} rows.")
    print(f"Excluded rows: {len(excluded)}.")
    print(checks.to_string(index=False))
    print(
        f"Audit written to: {OUT_PATH.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
