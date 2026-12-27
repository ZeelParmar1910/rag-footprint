
import csv
from pathlib import Path

folder = Path("results/manual_scoring")

# Load original sample with automatic metrics
with (folder / "reproduced_sample.csv").open(
    encoding="utf-8-sig", newline=""
) as f:
    sample = list(csv.DictReader(f))

# Load scorer 1 results
with Path(
    "results/manual_scoring/manual_scoring_scorer1.csv"
).open(encoding="utf-8-sig", newline="") as f:
    scores = list(csv.DictReader(f))

# Validate both files
assert len(sample) == 50
assert len(scores) == 50

score_lookup = {
    (row["setup"], row["qid"]): row
    for row in scores
}

assert len(score_lookup) == 50

master = []

# Combine original answers and manual scores
for row in sample:

    key = (row["setup"], row["qid"])
    scored = score_lookup[key]

    assert scored["manual_score"] in [
        "correct", "partly", "wrong"
    ]

    assert scored["notes"].strip()

    master.append({
        "qid": row["qid"],
        "setup": row["setup"],
        "question": row["question"],
        "references": row["references"],
        "answer": row["answer"],
        "em": row["em"],
        "f1": row["f1"],
        "contains": row["contains"],
        "scorer1_score": scored["manual_score"],
        "scorer1_reason": scored["notes"],
        "scorer2_score": "",
        "scorer2_reason": "",
        "resolved_score": "",
        "resolution_reason": ""
    })

# Save master scoring file
output = folder / "manual_scoring_master.csv"

with output.open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    writer = csv.DictWriter(
        f, fieldnames=list(master[0].keys())
    )
    writer.writeheader()
    writer.writerows(master)

# Create independent scoring file for Niraj
blind = []

for row in sample:
    blind.append({
        "question": row["question"],
        "references": row["references"],
        "answer": row["answer"],
        "manual_score": "",
        "notes": ""
    })

with (folder / "niraj_blind_scoring.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    writer = csv.DictWriter(
        f, fieldnames=list(blind[0].keys())
    )
    writer.writeheader()
    writer.writerows(blind)

# Display results
print("Master scoring file created successfully!")
print("Total answers:", len(master))
print("Total columns:", len(master[0]))
print("Blind scoring file created successfully!")
print("Blind scoring answers:", len(blind))
print("Original generation files unchanged.")
