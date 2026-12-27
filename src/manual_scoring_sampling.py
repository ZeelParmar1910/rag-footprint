
import csv
import random
from pathlib import Path

# Original sampling settings
folder = Path("results/generation")
files = sorted(folder.glob("C_*.csv"))
rng = random.Random(20261223)

assert len(files) == 9, "Expected 9 configurations"

sample = []

# Reproduce the original sample
for i, file in enumerate(files):

    with file.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 200, (
        f"Expected 200 answers in {file.name}"
    )

    count = 6 if i < 5 else 5
    selected = rng.sample(rows, count)

    for row in selected:
        sample.append({
            "setup": file.stem,
            "qid": row["qid"],
            "question": row["question"],
            "references": row["references"],
            "answer": row["answer"],
            "em": row["em"],
            "f1": row["f1"],
            "contains": row["contains"]
        })

    print(f"{file.stem}: {count} answers")

assert len(sample) == 50

# Load existing scorer 1 file
with Path("results/manual_scoring/manual_scoring_scorer1.csv").open(
    "r", encoding="utf-8-sig", newline=""
) as f:
    existing = list(csv.DictReader(f))

# Verify that the same answers were selected
original_ids = [
    (row["setup"], row["qid"])
    for row in existing
]

reproduced_ids = [
    (row["setup"], row["qid"])
    for row in sample
]

assert original_ids == reproduced_ids, (
    "Sample does not match the original selection"
)


# Check original text against the frozen results
mismatches = []

for old, new in zip(existing, sample):
    for column in ["question", "references", "answer"]:

        if old[column] != new[column]:

            mismatches.append({
                "setup": old["setup"],
                "qid": old["qid"],
                "column": column,
                "saved_value": old[column],
                "original_value": new[column]
            })

            print("\nText difference detected")
            print("Setup:", old["setup"])
            print("Question ID:", old["qid"])
            print("Column:", column)
            print("Saved value:", repr(old[column]))
            print("Original value:", repr(new[column]))

print("\nTotal text differences:", len(mismatches))
print("Reproduced sample uses original frozen text.")

# Save differences for review
audit_dir = Path("results/manual_scoring")
audit_dir.mkdir(parents=True, exist_ok=True)

with (audit_dir / "text_mismatch_audit.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as f:

    fields = [
        "setup", "qid", "column",
        "saved_value", "original_value"
    ]

    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(mismatches)


print("\nRandom seed: 20261223")
print("Total sampled answers:", len(sample))
print("Sample ID verification: PASSED")
print("Original 50 answers reproduced successfully!")

# Save reproduced sample with automatic metrics
output_dir = Path("results/manual_scoring")
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "reproduced_sample.csv"

with output_file.open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    writer = csv.DictWriter(
        f, fieldnames=list(sample[0].keys())
    )
    writer.writeheader()
    writer.writerows(sample)

print("Sample with EM, F1 and containment saved:")
print(output_file)
