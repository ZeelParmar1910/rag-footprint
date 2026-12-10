"""Step 3: download SQuAD v1.1 dev, verify it, join paragraphs per article,
and save documents, questions (with answer positions) and the fixed samples.

Run from the project folder:  python src/prepare_data.py
"""
import hashlib
import json
import pathlib
import random
import urllib.request

URL = "https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json"
MD5 = "3e85deb501d4e538b6bc56f786231552"  # value used by torchtext for this file
SEP = "\n\n"  # put between paragraphs when they are joined into one document
SEED = 42

data = pathlib.Path("data")
data.mkdir(exist_ok=True)
raw = data / "dev-v1.1.json"
if not raw.exists():
    print("Downloading", URL)
    urllib.request.urlretrieve(URL, raw)

blob = raw.read_bytes()
md5 = hashlib.md5(blob).hexdigest()
sha256 = hashlib.sha256(blob).hexdigest()
assert md5 == MD5, f"checksum differs from the expected one: {md5}"

squad = json.loads(blob.decode("utf-8"))["data"]
docs, questions, n_paras = [], [], 0
for doc_id, article in enumerate(squad):
    text = ""
    for para in article["paragraphs"]:
        n_paras += 1
        offset = len(text)  # where this paragraph starts inside the document
        text += para["context"] + SEP
        for qa in para["qas"]:
            questions.append({
                "qid": qa["id"],
                "doc_id": doc_id,
                "question": qa["question"],
                "answers": [a["text"] for a in qa["answers"]],
                "spans": [[offset + a["answer_start"],
                           offset + a["answer_start"] + len(a["text"])]
                          for a in qa["answers"]],
            })
    docs.append({"doc_id": doc_id, "title": article["title"], "text": text})

# Self-check: every answer span must point at the answer text in the document.
bad = 0
for q in questions:
    doc_text = docs[q["doc_id"]]["text"]
    for ans, (s, e) in zip(q["answers"], q["spans"]):
        if doc_text[s:e] != ans:
            bad += 1
print("answer spans that do not match their text:", bad)


def dump(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


dump(data / "docs.jsonl", docs)
dump(data / "questions.jsonl", questions)

rng = random.Random(SEED)
sample = rng.sample(sorted(q["qid"] for q in questions), 500)
(data / "sample500.json").write_text(json.dumps(sample), encoding="utf-8")
(data / "sample200.json").write_text(json.dumps(sample[:200]), encoding="utf-8")
(data / "pilot20.json").write_text(json.dumps(sample[:20]), encoding="utf-8")

info = {
    "url": URL, "md5": md5, "sha256": sha256, "file_bytes": len(blob),
    "articles": len(docs), "paragraphs": n_paras, "questions": len(questions),
    "mismatched_spans": bad, "sample_seed": SEED,
}
pathlib.Path("results").mkdir(exist_ok=True)
pathlib.Path("results/dataset_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
print(json.dumps(info, indent=2))
