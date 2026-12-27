
import pandas as pd

# Load the manual scoring file
df = pd.read_csv(
    "results/manual_scoring/manual_scoring_master.csv",
    encoding="utf-8-sig"
)

# Validate the data
assert len(df) == 50, "Expected 50 answers"

assert df["resolved_score"].isin(
    ["correct", "partly", "wrong"]
).all(), "Invalid or missing scores"

assert df["resolution_reason"].fillna("").str.strip().ne("").all(), \
    "Missing notes"

assert not df.duplicated(["setup", "qid"]).any(), \
    "Duplicate setup and question ID"

# Calculate overall results
print("Total answers:", len(df))

score_counts = df["resolved_score"].value_counts().reindex(
    ["correct", "partly", "wrong"], fill_value=0
)

score_percentages = score_counts / len(df) * 100

summary = pd.DataFrame({
    "Count": score_counts,
    "Percentage": score_percentages.round(2)
})

print("\nManual Scoring Results:")
print(summary)

# Calculate results for each RAG configuration
setup_results = pd.crosstab(
    df["setup"], df["resolved_score"]
).reindex(
    columns=["correct", "partly", "wrong"],
    fill_value=0
)

setup_results["Total"] = setup_results.sum(axis=1)

print("\nResults by RAG Configuration:")
print(setup_results)



# Import libraries for visualization
import matplotlib.pyplot as plt
from pathlib import Path

# Create an output folder
output_dir = Path("results/manual_scoring")
output_dir.mkdir(parents=True, exist_ok=True)

# Colors for scoring categories
colors = ["#4CAF50", "#FFC107", "#F44336"]

# Chart 1: Overall scoring results
plt.figure(figsize=(8, 5))

bars = plt.bar(
    score_counts.index,
    score_counts.values,
    color=colors
)

plt.bar_label(bars)
plt.title("Overall Manual Scoring Results - Scorer 1")
plt.xlabel("Manual Score")
plt.ylabel("Number of Answers")
plt.ylim(0, max(score_counts) + 5)
plt.tight_layout()

plt.savefig(
    output_dir / "overall_resolved_scores.png",
    dpi=300
)
plt.close()

# Chart 2: Percentage distribution
plt.figure(figsize=(7, 7))

plt.pie(
    score_counts.values,
    labels=score_counts.index,
    autopct="%1.1f%%",
    colors=colors,
    startangle=90
)

plt.title("Manual Answer Quality Distribution - Scorer 1")
plt.tight_layout()

plt.savefig(
    output_dir / "score_distribution.png",
    dpi=300
)
plt.close()

# Calculate correct answer percentages
setup_results["Correct_Percentage"] = (
    setup_results["correct"] /
    setup_results["Total"] * 100
).round(2)

# Chart 3: Comparison of RAG configurations
plt.figure(figsize=(11, 6))

bars = plt.barh(
    setup_results.index,
    setup_results["Correct_Percentage"],
    color="steelblue"
)

plt.bar_label(bars, fmt="%.1f%%", padding=3)
plt.xlabel("Correct Answers (%)")
plt.ylabel("RAG Configuration")
plt.title("Manual Evaluation by RAG Configuration - Scorer 1")
plt.xlim(0, 110)
plt.tight_layout()

plt.savefig(
    output_dir / "configuration_comparison.png",
    dpi=300
)
plt.close()

# Save statistical results
summary.to_csv(
    output_dir / "overall_summary.csv"
)

setup_results.to_csv(
    output_dir / "configuration_summary.csv"
)

print("\nCharts and summary files saved successfully!")
print("Output folder:", output_dir)
