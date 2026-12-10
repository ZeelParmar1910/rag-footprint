"""Step 5b: embed the chunks and save an exact-search index (a NumPy array on disk).

Use from other scripts:   from index import build_index, load_index, query_text, MODELS
Build one index:          python src/index.py                (baseline: 512 0.1 bge-small)
                          python src/index.py 256 0.2 minilm
"""
import csv
import json
import pathlib
import sys

import numpy as np

from chunking import chunk_docs, load_jsonl
from measure import Measure

MODELS = {"minilm":    "sentence-transformers/all-MiniLM-L6-v2",
          "bge-small": "BAAI/bge-small-en-v1.5",
          "bge-base":  "BAAI/bge-base-en-v1.5",
          "bge-large": "BAAI/bge-large-en-v1.5"}
BGE_QUERY = "Represent this sentence for searching relevant passages: "
INFO = pathlib.Path("results/index_info.csv")
INFO_FIELDS = ["chunk_size", "overlap", "embed_model", "revision", "n_chunks", "dim",
               "max_seq_length", "vectors_mb", "text_mb", "model_mb", "truncated_fraction"]


def query_text(model_key, question):
    """bge models expect an instruction in front of the question; MiniLM does not."""
    return (BGE_QUERY + question) if model_key.startswith("bge") else question


def index_dir(model_key, size, overlap):
    return pathlib.Path("indexes") / f"{model_key}_{size}_{int(overlap * 100)}"


def model_revision(model_key):
    """The exact version (commit hash) of the model in the local Hugging Face cache."""
    try:
        from huggingface_hub import try_to_load_from_cache
        path = try_to_load_from_cache(MODELS[model_key], "config.json")
        return pathlib.Path(path).parent.name if isinstance(path, str) else "unknown"
    except Exception:
        return "unknown"


def load_model(model_key):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODELS[model_key], device="cpu")


def build_index(chunks, model_key, size, overlap, **meta):
    """Embed all chunks and save them. Logs one 'load' row and one 'index' row."""
    out = index_dir(model_key, size, overlap)
    out.mkdir(parents=True, exist_ok=True)
    tags = dict(chunk_size=size, overlap=overlap, embed_model=model_key, **meta)

    with Measure("load", **tags):
        model = load_model(model_key)

    with Measure("index", **tags):
        emb = model.encode([c["text"] for c in chunks], batch_size=32,
                           normalize_embeddings=True, convert_to_numpy=True,
                           show_progress_bar=False).astype(np.float32)
        np.save(out / "embeddings.npy", emb)
        with open(out / "chunks.jsonl", "w", encoding="utf-8") as f:
            for c in chunks:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")

    limit = model.max_seq_length - 2  # two positions are used by special tokens
    total = sum(c["n_tokens"] for c in chunks)
    info = {
        "chunk_size": size, "overlap": overlap, "embed_model": model_key,
        "revision": model_revision(model_key),
        "n_chunks": len(chunks), "dim": int(emb.shape[1]),
        "max_seq_length": int(model.max_seq_length),
        "vectors_mb": round((out / "embeddings.npy").stat().st_size / 1e6, 4),
        "text_mb": round((out / "chunks.jsonl").stat().st_size / 1e6, 4),
        "model_mb": round(sum(p.numel() * p.element_size() for p in model.parameters()) / 1e6, 1),
        "truncated_fraction": round(sum(max(0, c["n_tokens"] - limit) for c in chunks) / total, 4),
    }
    return model, emb, info


def save_info(info):
    """Keep one row per setup in results/index_info.csv (replace the row if it exists)."""
    rows = []
    if INFO.exists():
        with open(INFO, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    key = (str(info["chunk_size"]), str(info["overlap"]), info["embed_model"])
    rows = [r for r in rows if (r["chunk_size"], r["overlap"], r["embed_model"]) != key]
    rows.append(info)
    INFO.parent.mkdir(exist_ok=True)
    with open(INFO, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=INFO_FIELDS)
        w.writeheader()
        w.writerows(rows)


def load_index(model_key, size, overlap):
    d = index_dir(model_key, size, overlap)
    return np.load(d / "embeddings.npy"), load_jsonl(d / "chunks.jsonl")


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    overlap = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1
    model_key = sys.argv[3] if len(sys.argv) > 3 else "bge-small"

    docs = load_jsonl("data/docs.jsonl")
    chunks = chunk_docs(docs, size, overlap)
    print(f"Embedding {len(chunks)} chunks with {model_key} ...")
    model, emb, info = build_index(chunks, model_key, size, overlap,
                                   block="setup", note="manual build, may include download")
    save_info(info)
    for k, v in info.items():
        print(f"  {k}: {v}")
    expected = info["n_chunks"] * info["dim"] * 4 / 1e6
    print(f"  expected vector size: {expected:.4f} MB (chunks x dimensions x 4 bytes)")

    # Quick sense check: ask one question and show the best chunk.
    q = "Which NFL team represented the AFC at Super Bowl 50?"
    qv = model.encode(query_text(model_key, q), normalize_embeddings=True)
    best = int(np.argmax(emb @ qv))
    print(f"\nTest question: {q}")
    print(f"Best chunk (score {float(emb[best] @ qv):.3f}): {chunks[best]['text'][:200]!r}")
