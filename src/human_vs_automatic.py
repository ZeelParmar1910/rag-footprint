
import csv
from pathlib import Path
from statistics import mean

folder = Path("results/manual_scoring")

# Load master scoring file
with (folder / "manual_scoring_master.csv").open(
    encoding="utf-8-sig", newline=""
) as f:
    rows = list(csv.DictReader(f))

assert len(rows) == 50

# Convert automatic metrics into numbers
for row in rows:
    row["em"] = float(row["em"])
    row["f1"] = float(row["f1"])
    row["contains"] = float(row["contains"])

    assert row["em"] in [0, 1]
    assert row["contains"] in [0, 1]
    assert 0 <= row["f1"] <= 1

    assert row["scorer1_score"] in [
        "correct", "partly", "wrong"
    ]

# Human scoring categories
correct = [
    r for r in rows
    if r["scorer1_score"] == "correct"
]

partly = [
    r for r in rows
    if r["scorer1_score"] == "partly"
]

wrong = [
    r for r in rows
    if r["scorer1_score"] == "wrong"
]

# Exact Match disagreements
em_missed_correct = [
    r for r in correct if r["em"] == 0
]

em_wrong_positive = [
    r for r in wrong if r["em"] == 1
]

em_partly_positive = [
    r for r in partly if r["em"] == 1
]

# F1 partial credit for wrong answers
wrong_positive_f1 = [
    r for r in wrong if r["f1"] > 0
]

# Containment disagreements
contains_missed_correct = [
    r for r in correct if r["contains"] == 0
]

contains_wrong_positive = [
    r for r in wrong if r["contains"] == 1
]

contains_partly_positive = [
    r for r in partly if r["contains"] == 1
]

# Binary agreement:
# correct = 1, partly or wrong = 0
em_agreement = sum(
    r["em"] == int(r["scorer1_score"] == "correct")
    for r in rows
)

contains_agreement = sum(
    r["contains"] ==
    int(r["scorer1_score"] == "correct")
    for r in rows
)

# Display results
print("\nHUMAN VS AUTOMATIC SCORING")
print("-" * 45)

print("Total answers:", len(rows))
print("Human correct:", len(correct))
print("Human partly:", len(partly))
print("Human wrong:", len(wrong))

print("\nEXACT MATCH ANALYSIS")
print("EM = 0 but human correct:",
      len(em_missed_correct))
print("EM = 1 but human wrong:",
      len(em_wrong_positive))
print("EM = 1 but human partly:",
      len(em_partly_positive))

print("\nF1 ANALYSIS")
print("Wrong answers with F1 > 0:",
      len(wrong_positive_f1))

for label, group in [
    ("Correct", correct),
    ("Partly", partly),
    ("Wrong", wrong)
]:
    if group:
        print(
            f"Mean F1 for {label}:",
            round(mean(r["f1"] for r in group), 4)
        )

print("\nCONTAINMENT ANALYSIS")
print("Contains = 0 but human correct:",
      len(contains_missed_correct))
print("Contains = 1 but human wrong:",
      len(contains_wrong_positive))
print("Contains = 1 but human partly:",
      len(contains_partly_positive))

print("\nAGREEMENT WITH HUMAN JUDGEMENT")
print("EM agreement:",
      em_agreement, "/ 50")
print("EM agreement percentage:",
      em_agreement / len(rows) * 100)

print("Containment agreement:",
      contains_agreement, "/ 50")
print("Containment agreement percentage:",
      contains_agreement / len(rows) * 100)

# Compare agreement
if contains_agreement > em_agreement:
    print("Containment agrees more often than EM.")

elif contains_agreement < em_agreement:
    print("EM agrees more often than containment.")

else:
    print("Both metrics have equal agreement.")

# Save summary
summary = [
    ["Total answers", len(rows)],
    ["Human correct", len(correct)],
    ["Human partly", len(partly)],
    ["Human wrong", len(wrong)],
    ["EM missed correct", len(em_missed_correct)],
    ["EM wrong positive", len(em_wrong_positive)],
    ["EM partly positive", len(em_partly_positive)],
    ["Wrong answers with positive F1",
     len(wrong_positive_f1)],
    ["Containment missed correct",
     len(contains_missed_correct)],
    ["Containment wrong positive",
     len(contains_wrong_positive)],
    ["Containment partly positive",
     len(contains_partly_positive)],
    ["EM agreement percentage",
     em_agreement / len(rows) * 100],
    ["Containment agreement percentage",
     contains_agreement / len(rows) * 100]
]

with (folder / "human_vs_automatic_summary.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    writer = csv.writer(f)
    writer.writerow(["Metric", "Value"])
    writer.writerows(summary)

print("\nSummary saved successfully!")
print("results/manual_scoring/"
      "human_vs_automatic_summary.csv")
