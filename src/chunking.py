"""Step 4: cut documents into fixed-size token windows with overlap.

Use from other scripts:   from chunking import chunk_docs, load_jsonl
Run the self-test:        python src/chunking.py
"""
import csv
import json
import pathlib

TOKENIZER_NAME = "bert-base-uncased"
SIZES = [128, 256, 512, 1024]
OVERLAPS = [0.0, 0.1, 0.2]
_tok = None


def tokenizer():
    """Load the tokenizer once, the first time it is needed."""
    global _tok
    if _tok is None:
        from transformers import AutoTokenizer
        _tok = AutoTokenizer.from_pretrained(TOKENIZER_NAME)
    return _tok


def token_offsets(text):
    """(char_start, char_end) of every token in the text."""
    enc = tokenizer()(text, add_special_tokens=False,
                      return_offsets_mapping=True, verbose=False)
    return enc["offset_mapping"]


def window_starts(n_tokens, size, step):
    """Token positions where each chunk starts."""
    starts, s = [], 0
    while True:
        starts.append(s)
        if s + size >= n_tokens:
            return starts
        s += step


def chunk_docs(docs, size, overlap_frac):
    """Return a list of chunks. Each chunk knows its document and character range."""
    step = size - int(size * overlap_frac)
    chunks = []
    for d in docs:
        offs = token_offsets(d["text"])
        if not offs:
            continue
        for s in window_starts(len(offs), size, step):
            window = offs[s:s + size]
            c0, c1 = window[0][0], window[-1][1]
            chunks.append({"chunk_id": len(chunks), "doc_id": d["doc_id"],
                           "start": c0, "end": c1, "n_tokens": len(window),
                           "text": d["text"][c0:c1]})
    return chunks


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def answer_coverage(questions, chunks):
    """Share of questions whose answer lies completely inside at least one chunk.
    This is the highest strict hit rate any retriever could reach with these chunks."""
    by_doc = {}
    for c in chunks:
        by_doc.setdefault(c["doc_id"], []).append((c["start"], c["end"]))
    covered = 0
    for q in questions:
        spans = by_doc.get(q["doc_id"], [])
        if any(c0 <= s and c1 >= e for s, e in q["spans"] for c0, c1 in spans):
            covered += 1
    return covered / len(questions)


if __name__ == "__main__":
    docs = load_jsonl("data/docs.jsonl")
    questions = load_jsonl("data/questions.jsonl")
    total_tokens = sum(len(token_offsets(d["text"])) for d in docs)
    print(f"{len(docs)} documents, {total_tokens} tokens in total\n")

    rows, problems = [], 0
    print(f"{'size':>5} {'overlap':>7} {'step':>5} {'chunks':>7} {'max_tok':>7} "
          f"{'chunk_tokens':>12} {'answer_inside_%':>15}")
    for size in SIZES:
        for ov in OVERLAPS:
            chunks = chunk_docs(docs, size, ov)
            step = size - int(size * ov)
            max_tok = max(c["n_tokens"] for c in chunks)
            chunk_tokens = sum(c["n_tokens"] for c in chunks)
            cov = 100 * answer_coverage(questions, chunks)
            print(f"{size:>5} {int(ov * 100):>6}% {step:>5} {len(chunks):>7} {max_tok:>7} "
                  f"{chunk_tokens:>12} {cov:>15.2f}")
            rows.append({"chunk_size": size, "overlap": ov, "step": step,
                         "n_chunks": len(chunks), "chunk_tokens": chunk_tokens,
                         "answer_inside_pct": round(cov, 2)})

            # Check: no chunk is longer than the chunk size.
            if max_tok > size:
                problems += 1
                print("  PROBLEM: a chunk has more tokens than the chunk size")
            # Check: with no overlap, chunks follow each other with only spaces between,
            # and together they hold exactly the tokens of the documents.
            if ov == 0.0:
                if chunk_tokens != total_tokens:
                    problems += 1
                    print("  PROBLEM: tokens lost or duplicated at 0% overlap")
                text_by_doc = {d["doc_id"]: d["text"] for d in docs}
                prev = None
                for c in chunks:
                    if prev is not None and prev["doc_id"] == c["doc_id"]:
                        gap = text_by_doc[c["doc_id"]][prev["end"]:c["start"]]
                        if c["start"] < prev["end"] or gap.strip():
                            problems += 1
                            print("  PROBLEM: gap or overlap between chunks", prev["chunk_id"], c["chunk_id"])
                            break
                    prev = c

    pathlib.Path("results").mkdir(exist_ok=True)
    with open("results/chunk_counts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("\nSaved results/chunk_counts.csv")
    print("ALL CHECKS PASSED" if problems == 0 else f"{problems} PROBLEM(S) FOUND")
