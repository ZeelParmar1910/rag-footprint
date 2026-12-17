"""Create a reproducible 20-question prompt development set."""

import json
import random
from pathlib import Path

SEED = 20261215
DEV_SIZE = 20

DATA = Path("data")
SOURCE = DATA / "squad-dev-v1.1.json"
TEST_SAMPLE = DATA / "sample500.json"
OUTPUT = DATA / "dev20.json"


def main():
    dataset = json.loads(SOURCE.read_text(encoding="utf-8"))
    excluded_ids = set(
        json.loads(TEST_SAMPLE.read_text(encoding="utf-8"))
    )

    candidates = []

    for article in dataset["data"]:
        for paragraph in article["paragraphs"]:
            context = paragraph["context"]

            for qa in paragraph["qas"]:
                if qa["id"] in excluded_ids:
                    continue

                answers = [
                    answer["text"]
                    for answer in qa["answers"]
                ]

                candidates.append({
                    "qid": qa["id"],
                    "question": qa["question"],
                    "context": context,
                    "answers": answers,
                })

    if len(candidates) < DEV_SIZE:
        raise ValueError("Not enough eligible questions.")

    selected = random.Random(SEED).sample(
        candidates, DEV_SIZE
    )

    OUTPUT.write_text(
        json.dumps(selected, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Created {OUTPUT}")
    print(f"Questions: {len(selected)}")
    print(f"Seed: {SEED}")
    print("Overlap with sample500:", bool(
        {q["qid"] for q in selected} & excluded_ids
    ))


if __name__ == "__main__":
    main()