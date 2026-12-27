import shutil
import csv
from pathlib import Path
from datetime import datetime
from collections import Counter
from openpyxl import load_workbook

folder = Path("results/manual_scoring")

master_file = folder / "manual_scoring_master.csv"
backup_file = folder / "manual_scoring_master_backup.csv"
niraj_file = folder / "niraj_completed_scoring.xlsx"
audit_file = folder / "niraj_formatting_audit.csv"

# Check backup exists
if not backup_file.exists():
    shutil.copy2(master_file, backup_file)

# Read master CSV
with master_file.open(
    encoding="utf-8-sig", newline=""
) as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    master = list(reader)

# Read Niraj's Excel file
workbook = load_workbook(niraj_file, data_only=True)
sheet = workbook.active

rows = list(sheet.values)
headers = [
    str(value).strip().lower() for value in rows[0]
]

niraj = [
    dict(zip(headers, row))
    for row in rows[1:]
    if any(value is not None for value in row)
]

assert len(master) == 50, "Master must have 50 answers"
assert len(niraj) == 50, "Niraj must have 50 answers"

assert len({
    (row["setup"], row["qid"]) for row in master
}) == 50, "Duplicate sample identifiers"

valid_scores = {"correct", "partly", "wrong"}
audit = []

def normalize(value):
    return "" if value is None else str(value).strip()

# Validate and merge
for i, (old, new) in enumerate(
    zip(master, niraj), start=2
):
    # Verify question and references
    for column in ["question", "references"]:
        assert normalize(old[column]) == normalize(
            new[column]
        ), f"Row {i}: {column} mismatch"

    # Verify generated answer
    original = normalize(old["answer"])
    excel_value = new["answer"]

    if original != normalize(excel_value):

        number_match = (
            i == 37
            and original == "128,843"
            and excel_value == 128843
        )

        date_match = (
            i == 38
            and original == "May 9, 1960"
            and isinstance(excel_value, datetime)
            and excel_value == datetime(1960, 5, 9)
        )

        assert number_match or date_match, (
            f"Unexpected answer mismatch at row {i}"
        )

        audit.append({
            "excel_row": i,
            "qid": old["qid"],
            "setup": old["setup"],
            "original_answer": original,
            "excel_value": str(excel_value),
            "reason": "Equivalent Excel formatting"
        })

    score = normalize(new["manual_score"]).lower()
    reason = normalize(new["notes"])

    assert score in valid_scores, f"Invalid score at row {i}"
    assert reason, f"Missing explanation at row {i}"

    assert not old["scorer2_score"].strip(), (
        "Scorer 2 already merged. Stop to avoid overwriting."
    )

    # Import only Niraj's score and explanation
    old["scorer2_score"] = score
    old["scorer2_reason"] = reason

# Save updated master safely
temp_file = master_file.with_suffix(".tmp")

with temp_file.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(master)

temp_file.replace(master_file)

# Save formatting audit
with audit_file.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "excel_row", "qid", "setup",
            "original_answer", "excel_value", "reason"
        ]
    )
    writer.writeheader()
    writer.writerows(audit)

# Print summary
print("\n--- MERGING SUCCESSFUL ---")
print("Total answers:", len(master))

for scorer in ["scorer1_score", "scorer2_score"]:
    print(f"\n{scorer}:")
    counts = Counter(row[scorer] for row in master)

    for label in ["correct", "partly", "wrong"]:
        print(f"{label}: {counts[label]}")

print("\nFormatting differences documented:", len(audit))
print("Original questions and answers preserved.")
print("Both scorers' results saved successfully.")
print("Updated file:", master_file)
print("Audit file:", audit_file)