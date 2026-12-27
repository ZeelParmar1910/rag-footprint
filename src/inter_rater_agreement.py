
import csv
from pathlib import Path
from sklearn.metrics import cohen_kappa_score
from sklearn.metrics import confusion_matrix

folder = Path("results/manual_scoring")
master_file = folder / "manual_scoring_master.csv"

# Load master scoring file
with master_file.open(
    encoding="utf-8-sig", newline=""
) as f:
    rows = list(csv.DictReader(f))

assert len(rows) == 50, "Expected 50 answers"

labels = ["correct", "partly", "wrong"]

# Check whether both scorers have completed scoring
missing = [
    row for row in rows
    if row["scorer1_score"] not in labels
    or row["scorer2_score"] not in labels
]

if missing:
    print("Both scorers have not completed scoring.")
    print("Incomplete answers:", len(missing))
    print("Wait until Niraj's scores are added.")
    raise SystemExit(0)

# Extract independent scores
scorer1 = [row["scorer1_score"] for row in rows]
scorer2 = [row["scorer2_score"] for row in rows]

# Calculate agreements
agreements = sum(
    a == b for a, b in zip(scorer1, scorer2)
)

disagreement_count = len(rows) - agreements

agreement_percentage = (
    agreements / len(rows) * 100
)

# Calculate unweighted Cohen's Kappa
kappa = cohen_kappa_score(
    scorer1, scorer2, labels=labels
)

# Create confusion matrix
matrix = confusion_matrix(
    scorer1, scorer2, labels=labels
)

# Display results
print("\nINTER-RATER AGREEMENT ANALYSIS")
print("-" * 45)

print("Total answers:", len(rows))
print("Agreements:", agreements)
print("Disagreements:", disagreement_count)

print(
    "Percentage agreement:",
    round(agreement_percentage, 2)
)

print("Cohen's Kappa:", round(kappa, 4))

print("\nConfusion Matrix")
print("Rows: Scorer 1")
print("Columns: Scorer 2")
print("Labels:", labels)
print(matrix)

# Extract disagreements
disagreements = [
    row for row in rows
    if row["scorer1_score"] != row["scorer2_score"]
]

# Save disagreement file
with (folder / "scorer_disagreements.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as f:

    writer = csv.DictWriter(
        f, fieldnames=list(rows[0].keys())
    )

    writer.writeheader()
    writer.writerows(disagreements)

# Save agreement summary
with (folder / "inter_rater_summary.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as f:

    writer = csv.writer(f)

    writer.writerow(["Metric", "Value"])
    writer.writerow(["Total answers", len(rows)])
    writer.writerow(["Agreements", agreements])
    writer.writerow([
        "Disagreements", disagreement_count
    ])
    writer.writerow([
        "Percentage agreement",
        round(agreement_percentage, 2)
    ])
    writer.writerow([
        "Cohen's Kappa", round(kappa, 4)
    ])

# Save confusion matrix
with (folder / "scorer_confusion_matrix.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as f:

    writer = csv.writer(f)
    writer.writerow(["Scorer 1 / Scorer 2"] + labels)

    for label, values in zip(labels, matrix):
        writer.writerow([label] + list(values))

print("\nAgreement analysis saved successfully!")
print("Files created:")
print("inter_rater_summary.csv")
print("scorer_disagreements.csv")
print("scorer_confusion_matrix.csv")
