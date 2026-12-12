
import csv
import statistics
import random
import sys
import subprocess
import time
import json
from pathlib import Path

MODELS = [
    "minilm",
    "bge-small",
    "bge-base",
    "bge-large"
]

CHUNK_SIZE = 512
OVERLAP = 0.1
REPEATS = 10
SEED = 42
BLOCK = "B"


def timed_plan():
    plan = [
        (model, repeat)
        for model in MODELS
        for repeat in range(REPEATS)
    ]

    random.Random(SEED).shuffle(plan)
    return plan


def show_plan():
    plan = timed_plan()

    print("RQ2 Embedding Experiment")
    print("Block:", BLOCK)
    print("Chunk size:", CHUNK_SIZE)
    print("Overlap:", OVERLAP)
    print("Total runs:", len(plan))

    for i, (model, repeat) in enumerate(plan, 1):
        print(f"{i}. {model} - Repeat {repeat}")


def test_embedding(model_key):

    from chunking import chunk_docs, load_jsonl
    from index import build_index
    from retrieve import retrieve_all, score_retrieval

    print("Testing model:", model_key)

    docs = load_jsonl("data/docs.jsonl")
    questions = load_jsonl("data/questions.jsonl")[:5]

    print("Documents loaded:", len(docs))
    print("Test questions:", len(questions))

    chunks = chunk_docs(
        docs,
        CHUNK_SIZE,
        OVERLAP
    )

    print("Chunks created:", len(chunks))

    model, emb, info = build_index(
        chunks,
        model_key,
        CHUNK_SIZE,
        OVERLAP,
        block="B-test"
    )

    print("Index created successfully")

    top, latency = retrieve_all(
        model,
        model_key,
        emb,
        questions,
        chunk_size=CHUNK_SIZE,
        overlap=OVERLAP,
        block="B-test"
    )

    rows = score_retrieval(
        questions,
        chunks,
        top,
        CHUNK_SIZE
    )

    print("\nRetrieval results:")

    for row in rows:
        print(row)

    print("\nTest completed successfully!")


def run_quality_job(model_key):

    from chunking import chunk_docs, load_jsonl
    from index import build_index, save_info
    from retrieve import (
        retrieve_all,
        score_retrieval,
        save_hits,
        print_summary
    )

    docs = load_jsonl("data/docs.jsonl")
    questions = load_jsonl("data/questions.jsonl")

    chunks = chunk_docs(
        docs, CHUNK_SIZE, OVERLAP
    )

    model, emb, info = build_index(
        chunks,
        model_key,
        CHUNK_SIZE,
        OVERLAP,
        block="B-quality"
    )

    save_info(info)

    top, _ = retrieve_all(
        model,
        model_key,
        emb,
        questions,
        chunk_size=CHUNK_SIZE,
        overlap=OVERLAP,
        block="B-quality"
    )

    rows = score_retrieval(
        questions, chunks, top, CHUNK_SIZE
    )

    save_hits(
        rows, model_key, CHUNK_SIZE, OVERLAP
    )

    print_summary(rows, CHUNK_SIZE)

    print("Quality evaluation completed:", model_key)

DONE_FILE = Path("results/done_B.jsonl")
COOLDOWN_S = 60
IDLE_S = 300


def drive_timed():

    from measure import Measure

    DONE_FILE.parent.mkdir(
        parents=True, exist_ok=True
    )

    done = set()

    if DONE_FILE.exists():
        done = set(
            DONE_FILE.read_text().splitlines()
        )

    plan = timed_plan()

    todo = [
        (model, repeat)
        for model, repeat in plan
        if json.dumps([model, repeat]) not in done
    ]

    print("Total planned runs:", len(plan))
    print("Remaining runs:", len(todo))

    if not todo:
        print("All experiments completed.")
        return

    print("Measuring idle energy for 300 seconds")

    with Measure(
        "idle", block="B", note="session idle"
    ):
        time.sleep(IDLE_S)

    for i, (model, repeat) in enumerate(todo, 1):

        print(
            f"Run {i}/{len(todo)}: "
            f"{model}, repeat {repeat}"
        )

        time.sleep(COOLDOWN_S)

        result = subprocess.run([
            sys.executable,
            __file__,
            "--timed-job",
            model,
            str(repeat)
        ])

        if result.returncode == 0:

            with DONE_FILE.open(
                "a", encoding="utf-8"
            ) as f:
                f.write(
                    json.dumps([model, repeat])
                    + "\n"
                )

            print("Run completed successfully")

        else:
            print("Run failed. Stopping experiments.")
            return

    print("All timed experiments completed.")

def drive_quality():

    for i, model_key in enumerate(MODELS, 1):

        hits_file = (
            Path("results/hits")
            / f"{model_key}_512_10.csv"
        )

        if hits_file.exists():
            print("Already completed:", model_key)
            continue

        print(
            f"Quality evaluation {i}/{len(MODELS)}:"
            f" {model_key}"
        )

        result = subprocess.run([
            sys.executable,
            __file__,
            "--quality-job",
            model_key
        ])

        if result.returncode != 0:
            print("Quality evaluation failed:", model_key)
            return

        print("Completed:", model_key)

    print("All quality evaluations completed!")

LOG_FILE = Path("results/run_log.csv")


def read_log():

    if not LOG_FILE.exists():
        return []

    with LOG_FILE.open(
        newline="", encoding="utf-8"
    ) as f:
        return list(csv.DictReader(f))


def check():

    rows = [
        r for r in read_log()
        if r["block"] == "B"
        and r["status"] == "ok"
        and r["stage"] in ("index", "retrieve")
    ]

    if not rows:
        print("No official Block B runs found.")
        return

    groups = {}

    for r in rows:

        key = (
            r["embed_model"],
            r["stage"]
        )

        groups.setdefault(key, []).append(r)

    flagged = set()

    for (model, stage), records in sorted(groups.items()):

        durations = [
            float(r["duration_s"])
            for r in records
        ]

        median = statistics.median(durations)

        print(
            f"{model} | {stage} | "
            f"Median: {median:.2f} seconds"
        )

        for r in records:

            duration = float(r["duration_s"])

            if duration > 1.2 * median:

                repeat = int(r["repeat"])
                flagged.add((model, repeat))

                print(
                    f"SLOW RUN: {model}, "
                    f"repeat {repeat}, "
                    f"duration {duration:.2f}s"
                )

    print("Slow repeats flagged:", len(flagged))

    for model, repeat in sorted(flagged):

        print(
            f"python src/run_embeddings.py "
            f"--redo {model} {repeat}"
        )

if __name__ == "__main__":

    if len(sys.argv) == 1 or sys.argv[1] == "--plan":
        show_plan()

    elif sys.argv[1] == "--test":
        model_key = (
            sys.argv[2]
            if len(sys.argv) > 2
            else "bge-small"
        )

        if model_key not in MODELS:
            raise ValueError("Invalid embedding model")

        test_embedding(model_key)

    
    elif sys.argv[1] == "--quality-job":
        run_quality_job(sys.argv[2])

    elif sys.argv[1] == "--timed-job":
        run_timed_job(
            sys.argv[2],
            int(sys.argv[3])
        )

    elif sys.argv[1] == "--quality":

        drive_quality()
    elif sys.argv[1] == "--check":
        check()

    elif sys.argv[1] == "--redo":
        redo(
            sys.argv[2],
            int(sys.argv[3])
        )
    else:
        print("Use --plan, --test or --timed")

