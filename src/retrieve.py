"""Step 6: exact-search retrieval and hit-rate evaluation.

Use from other scripts:   from retrieve import retrieve_all, score_retrieval, normalize
Run on a built index:     python src/retrieve.py                      (baseline, all questions)
                          python src/retrieve.py 512 0.1 bge-small data/pilot20.json
"""
import csv
import json
import pathlib
import re
import string
import sys
import time

import numpy as np

from chunking import load_jsonl
from index import load_index, load_model, query_text
from measure import Measure

K_MAX = 16                      # always keep the 16 best chunks; smaller k are prefixes
K_LIST = [1, 3, 4, 5, 10]
TOKEN_BUDGET = 2048             # budget k = 2048 / chunk size
PUNCT = set(string.punctuation)
LATENCY = pathlib.Path("results/retrieval_latency.csv")
LATENCY_FIELDS = ["chunk_size", "overlap", "embed_model", "block", "repeat", "n_questions",
                  "median_ms", "p95_ms", "mean_ms"]


def normalize(s):
    """SQuAD answer normalisation: lower-case, drop punctuation and articles, tidy spaces."""
    s = "".join(ch for ch in s.lower() if ch not in PUNCT)
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def retrieve_all(model, model_key, emb, questions, **meta):
    """Embed each question, score it against every chunk, keep the K_MAX best.
    Logs one 'retrieve' row. Returns (top chunk ids per question, latency in ms per question)."""
    top, latency_ms = [], []
    with Measure("retrieve", embed_model=model_key, n_questions=len(questions), **meta):
        for q in questions:
            t0 = time.perf_counter()
            qv = model.encode(query_text(model_key, q["question"]),
                              normalize_embeddings=True, show_progress_bar=False)
            scores = emb @ qv                       # exact search: one dot product per chunk
            idx = np.argsort(-scores)[:K_MAX]
            latency_ms.append((time.perf_counter() - t0) * 1000)
            top.append(idx.tolist())
    return top, latency_ms


def score_retrieval(questions, chunks, top, chunk_size):
    """One row per question: strict and lenient hits and retrieved tokens for each k."""
    budget_k = max(1, TOKEN_BUDGET // chunk_size)
    norm_text = [normalize(c["text"]) for c in chunks]
    rows = []
    for q, idx in zip(questions, top):
        answers = [a for a in (normalize(a) for a in q["answers"]) if a]
        strict = [chunks[i]["doc_id"] == q["doc_id"]
                  and any(chunks[i]["start"] <= s and chunks[i]["end"] >= e for s, e in q["spans"])
                  for i in idx]
        lenient = [any(a in norm_text[i] for a in answers) for i in idx]
        tokens = [chunks[i]["n_tokens"] for i in idx]
        row = {"qid": q["qid"]}
        for name, k in [(str(k), k) for k in K_LIST] + [("budget", budget_k)]:
            row[f"strict_{name}"] = int(any(strict[:k]))
            row[f"lenient_{name}"] = int(any(lenient[:k]))
            row[f"tokens_{name}"] = sum(tokens[:k])
        rows.append(row)
    return rows


def save_hits(rows, model_key, size, overlap):
    out = pathlib.Path("results/hits")
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{model_key}_{size}_{int(overlap * 100)}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


def save_latency(latency_ms, model_key, size, overlap, block="", repeat=""):
    row = {"chunk_size": size, "overlap": overlap, "embed_model": model_key,
           "block": block, "repeat": repeat, "n_questions": len(latency_ms),
           "median_ms": round(float(np.median(latency_ms)), 3),
           "p95_ms": round(float(np.percentile(latency_ms, 95)), 3),
           "mean_ms": round(float(np.mean(latency_ms)), 3)}
    LATENCY.parent.mkdir(exist_ok=True)
    new = not LATENCY.exists()
    with open(LATENCY, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LATENCY_FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def print_summary(rows, chunk_size):
    n = len(rows)
    budget_k = max(1, TOKEN_BUDGET // chunk_size)
    print(f"\n{'k':>10} {'strict_hit_%':>12} {'lenient_hit_%':>13} {'avg_tokens':>10}")
    for name in [str(k) for k in K_LIST] + ["budget"]:
        label = name if name != "budget" else f"budget({budget_k})"
        print(f"{label:>10} "
              f"{100 * sum(r[f'strict_{name}'] for r in rows) / n:>12.2f} "
              f"{100 * sum(r[f'lenient_{name}'] for r in rows) / n:>13.2f} "
              f"{sum(r[f'tokens_{name}'] for r in rows) / n:>10.0f}")


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    overlap = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1
    model_key = sys.argv[3] if len(sys.argv) > 3 else "bge-small"
    subset = sys.argv[4] if len(sys.argv) > 4 else None

    questions = load_jsonl("data/questions.jsonl")
    if subset:
        keep = set(json.loads(pathlib.Path(subset).read_text(encoding="utf-8")))
        questions = [q for q in questions if q["qid"] in keep]
    emb, chunks = load_index(model_key, size, overlap)
    model = load_model(model_key)
    print(f"Retrieving for {len(questions)} questions from {len(chunks)} chunks with {model_key} ...")

    t0 = time.perf_counter()
    top, latency_ms = retrieve_all(model, model_key, emb, questions, chunk_size=size,
                                   overlap=overlap, block="setup", note="manual retrieval run")
    seconds = time.perf_counter() - t0
    rows = score_retrieval(questions, chunks, top, size)
    if not subset:
        print("Saved", save_hits(rows, model_key, size, overlap))
    lat = save_latency(latency_ms, model_key, size, overlap, block="setup")
    print_summary(rows, size)
    print(f"\nLatency per question: median {lat['median_ms']} ms, 95th percentile {lat['p95_ms']} ms")
    print(f"Whole run: {seconds:.1f} s for {len(questions)} questions")
