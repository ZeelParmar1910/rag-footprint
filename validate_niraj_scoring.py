import csv
from pathlib import Path
from collections import Counter
from openpyxl import load_workbook

folder = Path("results/manual_scoring")

original_file = folder / "niraj_blind_scoring.csv"
completed_file = folder / "niraj_completed_scoring.xlsx"

# Read original blind scoring file
with original_file.open(
    encoding="utf-8-sig", newline=""
) as f:
    original = list(csv.DictReader(f))

# Read Niraj's completed Excel file
workbook = load_workbook(completed_file, data_only=True)
sheet = workbook.active

rows = list(sheet.values)
headers = [
    str(value).strip().lower() for value in rows[0]
]

completed = [
    dict(zip(headers, row))
    for row in rows[1:]
    if any(value is not None for value in row)
]

required = {
    "question", "references", "answer",
    "manual_score", "notes"
}

assert required.issubset(headers), "Missing columns"
assert len(original) == 50, "Original file must have 50 rows"
assert len(completed) == 50, "Niraj's file must have 50 rows"

valid_scores = {"correct", "partly", "wrong"}
scores = []
issues = []

def normalize(value):
    return "" if value is None else str(value).strip()

for i, (old, new) in enumerate(
    zip(original, completed), start=2
):
    score = normalize(new["manual_score"]).lower()
    notes = normalize(new["notes"])

    scores.append(score)

    if score not in valid_scores:
        issues.append(f"Row {i}: Invalid score: {score}")

    if not notes:
        issues.append(f"Row {i}: Missing explanation")

    for column in ["question", "references", "answer"]:
        if normalize(old[column]) != normalize(new[column]):
            issues.append(
                f"Row {i}: {column} mismatch\n"
                f"  Original: {old[column]!r}\n"
                f"  Excel: {new[column]!r}"
            )

print("\n--- NIRAJ SCORING VALIDATION ---")
print("Original answers:", len(original))
print("Completed answers:", len(completed))

counts = Counter(scores)

for label in ["correct", "partly", "wrong"]:
    print(f"{label}: {counts[label]}")

print("\n--- VALIDATION RESULTS ---")

if issues:
    print("Issues found:", len(issues))
    for issue in issues:
        print(issue)
    print("\nReview these issues before merging.")
else:
    print("All validation checks passed.")
    print("Ready to merge both scorers' results.")