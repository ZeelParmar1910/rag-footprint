import shutil
import csv
from pathlib import Path
from collections import Counter
from openpyxl import load_workbook

folder = Path("results/manual_scoring")

master_file = folder / "manual_scoring_master.csv"
resolved_file = folder / "scorer_disagreements_resolved.xlsx"
backup_file = folder / "manual_scoring_master_before_resolution.csv"

if not backup_file.exists():
    shutil.copy2(master_file, backup_file)

# Read master CSV
with master_file.open(
    encoding="utf-8-sig", newline=""
) as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    master = list(reader)

# Read resolved disagreements
workbook = load_workbook(resolved_file, data_only=True)
sheet = workbook.active

rows = list(sheet.values)
headers = [
    str(value).strip().lower() for value in rows[0]
]

resolved = [
    dict(zip(headers, row))
    for row in rows[1:]
    if any(value is not None for value in row)
]

assert len(master) == 50, "Expected 50 answers"
assert len(resolved) == 5, "Expected 5 disagreements"

valid_scores = {"correct", "partly", "wrong"}

# Match decisions using setup and question ID
resolution_map = {
    (str(row["setup"]).strip(), str(row["qid"]).strip()): row
    for row in resolved
}

assert len(resolution_map) == 5, "Duplicate resolutions"

expected_keys = {
    (row["setup"], row["qid"])
    for row in master
    if row["scorer1_score"] != row["scorer2_score"]
}

assert set(resolution_map) == expected_keys, (
    "Resolved questions do not match disagreements"
)

agreements = 0
disagreements = 0

for row in master:

    score1 = row["scorer1_score"]
    score2 = row["scorer2_score"]

    assert score1 in valid_scores
    assert score2 in valid_scores

    assert not row["resolved_score"].strip(), (
        "Final scores already populated"
    )

    key = (row["setup"], row["qid"])

    if score1 == score2:

        row["resolved_score"] = score1
        row["resolution_reason"] = (
            "Both scorers independently agreed."
        )

        agreements += 1

    else:

        decision = resolution_map[key]

        score = str(
            decision["resolved_score"] or ""
        ).strip().lower()

        reason = str(
            decision["resolution_reason"] or ""
        ).strip()

        assert score in valid_scores, (
            f"Invalid resolved score: {key}"
        )

        assert reason, f"Missing resolution reason: {key}"

        row["resolved_score"] = score
        row["resolution_reason"] = reason

        disagreements += 1

# Validate final results
assert agreements == 45
assert disagreements == 5

assert all(
    row["resolved_score"] in valid_scores
    for row in master
)

# Save updated master CSV safely
temp_file = master_file.with_suffix(".tmp")

with temp_file.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(master)

temp_file.replace(master_file)

# Print final summary
counts = Counter(
    row["resolved_score"] for row in master
)

print("\n--- FINAL MANUAL SCORING ---")
print("Total answers:", len(master))
print("Original agreements:", agreements)
print("Resolved disagreements:", disagreements)

print("\nFinal scoring results:")

for label in ["correct", "partly", "wrong"]:
    count = counts[label]
    percentage = count / len(master) * 100
    print(f"{label}: {count} ({percentage:.1f}%)")

print("\nAll 50 final scores completed.")
print("Original scorer scores preserved.")
print("Final results saved successfully.")
print("Updated file:", master_file)
