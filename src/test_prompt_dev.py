
"""Evaluate the revised generation prompt on the separate dev20 set."""

import csv
import json
from pathlib import Path

from generate import load_generator, generate_with_metrics
from scoring import score_answer

DEV_FILE = Path("data/dev20.json")
OUTPUT_FILE = Path("results/generation/dev20_prompt_check.csv")


def main():
    questions = json.loads(DEV_FILE.read_text(encoding="utf-8"))

    tokenizer, model = load_generator()

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "qid",
        "question",
        "reference_answers",
        "generated_answer",
        "em",
        "f1",
        "contains",
    ]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for i, item in enumerate(questions, start=1):
            answer, _, _ = generate_with_metrics(
                tokenizer,
                model,
                item["question"],
                item["context"],
            )

            scores = score_answer(answer, item["answers"])

            writer.writerow({
                "qid": item["qid"],
                "question": item["question"],
                "reference_answers": " | ".join(item["answers"]),
                "generated_answer": answer,
                **scores,
            })

            print(
                f"[{i}/{len(questions)}] "
                f"Answer: {answer} | "
                f"EM: {scores['em']} | "
                f"F1: {scores['f1']:.3f} | "
                f"Contains: {scores['contains']}"
            )

    print(f"\nDevelopment results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
