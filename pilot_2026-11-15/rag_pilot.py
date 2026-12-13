"""
RAG footprint pilot (Project 8) -- Weeks 3-4 milestone.

Builds the baseline RAG pipeline on SQuAD v1.1 dev and runs a trial of the
chunking grid, logging index-time and query-time costs separately.

Usage (on the team computer):
    pip install sentence-transformers transformers torch numpy pandas matplotlib codecarbon
    python rag_pilot.py --questions 1000            # retrieval pilot, all 12 chunk setups
    python rag_pilot.py --questions 1000 --generate 20   # + 20-question generation trial
    python rag_pilot.py --mock                      # offline smoke test (no downloads)

Outputs (results/): env.json, index_log.csv, query_log.csv, generation_log.csv,
summary.csv, storage_vs_hit.png
"""
import argparse, collections, hashlib, json, os, platform, random, re, string, sys, time, urllib.request
import numpy as np

SQUAD_URL = "https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json"
CHUNK_SIZES = [128, 256, 512, 1024]
OVERLAPS = [0.0, 0.10, 0.20]
BASELINE = dict(size=512, overlap=0.10, model="BAAI/bge-small-en-v1.5", k=4)
TOKEN_BUDGET = 2048          # matched-token comparison for RQ1
SEED = 42


# ---------------------------------------------------------------- data
def load_squad(path, mock):
    if mock:
        return mock_squad()
    if not os.path.exists(path):
        print("Downloading SQuAD dev v1.1 ...")
        urllib.request.urlretrieve(SQUAD_URL, path)
    raw = open(path, "rb").read()
    print("sha256:", hashlib.sha256(raw).hexdigest())
    return json.loads(raw)["data"]


def mock_squad():
    rng = random.Random(SEED)
    words = [f"w{i}" for i in range(500)]
    data = []
    for a in range(4):
        paras = []
        for p in range(6):
            ctx = " ".join(rng.choice(words) for _ in range(120))
            qas = []
            for q in range(3):
                toks = ctx.split()
                s = rng.randrange(0, len(toks) - 3)
                ans = " ".join(toks[s:s + 2])
                start = ctx.find(ans)
                qas.append({"id": f"{a}-{p}-{q}", "question": " ".join(toks[s:s + 6]),
                            "answers": [{"text": ans, "answer_start": start}]})
            paras.append({"context": ctx, "qas": qas})
        data.append({"title": f"Article{a}", "paragraphs": paras})
    return data


def build_documents(data):
    """Join paragraphs of one article into one document; map answers to absolute char spans."""
    docs, questions = [], []
    for d_i, art in enumerate(data):
        text, offset = "", 0
        for para in art["paragraphs"]:
            if text:
                text += "\n\n"
                offset = len(text)
            text += para["context"]
            for qa in para["qas"]:
                spans = [(offset + a["answer_start"], offset + a["answer_start"] + len(a["text"]))
                         for a in qa["answers"]]
                questions.append(dict(id=qa["id"], question=qa["question"], doc=d_i, spans=spans,
                                      answers=[a["text"] for a in qa["answers"]]))
        docs.append(text)
    return docs, questions


# ---------------------------------------------------------------- tokeniser / chunking
class WhitespaceTok:
    """Used only in --mock mode."""
    def offsets(self, text):
        return [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]


class HFTok:
    def __init__(self, name):
        from transformers import AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(name)

    def offsets(self, text):
        enc = self.tok(text, add_special_tokens=False, return_offsets_mapping=True, verbose=False)
        return enc["offset_mapping"]


def chunk_documents(docs, tok, size, overlap):
    step = max(1, int(round(size * (1 - overlap))))
    chunks = []
    for d_i, text in enumerate(docs):
        offs = tok.offsets(text)
        for s in range(0, len(offs), step):
            window = offs[s:s + size]
            if not window:
                break
            c0, c1 = window[0][0], window[-1][1]
            chunks.append(dict(doc=d_i, start=c0, end=c1, n_tokens=len(window), text=text[c0:c1]))
            if s + size >= len(offs):
                break
    return chunks


# ---------------------------------------------------------------- embeddings
class MockEmbedder:
    dim = 64
    def encode(self, texts, **_):
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in t.split():
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1
        out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
        return out


def load_embedder(name, mock):
    if mock:
        return MockEmbedder()
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(name, device="cpu" if os.environ.get("FORCE_CPU") else None)
    return m


def query_prefix(model_name):
    # bge v1.5 recommends this instruction for short queries
    return "Represent this sentence for searching relevant passages: " if "bge" in model_name else ""


# ---------------------------------------------------------------- energy tracking
class Tracker:
    def __init__(self, enabled, label, outdir):
        self.t = None
        if enabled:
            try:
                from codecarbon import OfflineEmissionsTracker
                self.t = OfflineEmissionsTracker(country_iso_code="DEU", project_name=label,
                                                 output_dir=outdir, log_level="error",
                                                 measure_power_secs=1)
            except Exception as e:  # codecarbon missing or no counters
                print("CodeCarbon unavailable:", e)

    def __enter__(self):
        self.t0 = time.perf_counter()
        if self.t:
            self.t.start()
        return self

    def __exit__(self, *a):
        self.seconds = time.perf_counter() - self.t0
        self.kwh = None
        if self.t:
            self.t.stop()
            try:
                self.kwh = float(self.t.final_emissions_data.energy_consumed)
            except Exception:
                pass


def peak_rss_mb():
    try:
        import resource
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return r / 1024 if sys.platform != "darwin" else r / 1024 / 1024
    except ImportError:  # Windows
        try:
            import psutil
            return psutil.Process().memory_info().peak_wset / 1024 / 1024
        except Exception:
            return None


# ---------------------------------------------------------------- retrieval eval
def hit(chunk, q):
    """Correct if the chunk is from the gold document and fully contains a gold answer span."""
    return chunk["doc"] == q["doc"] and any(chunk["start"] <= s and e <= chunk["end"] for s, e in q["spans"])


def evaluate(chunks, emb, q_emb, qs, k):
    scores = q_emb @ emb.T                     # exact (brute-force) inner-product search
    order = np.argsort(-scores, axis=1)
    hits_k, hits_budget, ctx_tokens = [], [], []
    for qi, q in enumerate(qs):
        top = order[qi, :k]
        hits_k.append(any(hit(chunks[c], q) for c in top))
        ctx_tokens.append(sum(chunks[c]["n_tokens"] for c in top))
        used, ok = 0, False
        for c in order[qi]:
            if used + chunks[c]["n_tokens"] > TOKEN_BUDGET:
                break
            used += chunks[c]["n_tokens"]
            ok = ok or hit(chunks[c], q)
        hits_budget.append(ok)
    return np.mean(hits_k), np.mean(hits_budget), np.mean(ctx_tokens), order


# ---------------------------------------------------------------- generation (official SQuAD v1.1 metrics)
def normalize(s):
    s = s.lower()
    s = "".join(ch for ch in s if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def f1(pred, gold):
    p, g = normalize(pred).split(), normalize(gold).split()
    common = collections.Counter(p) & collections.Counter(g)
    same = sum(common.values())
    if same == 0:
        return 0.0
    pr, rc = same / len(p), same / len(g)
    return 2 * pr * rc / (pr + rc)


def generate(qs, chunks, order, k, n, args, outdir):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    import torch
    torch.manual_seed(SEED)
    tok = AutoTokenizer.from_pretrained(args.llm)
    model = AutoModelForCausalLM.from_pretrained(args.llm, torch_dtype="auto")
    model.eval()
    rows = []
    for qi, q in enumerate(qs[:n]):
        ctx = "\n\n".join(chunks[c]["text"] for c in order[qi, :k])
        msgs = [{"role": "user", "content":
                 f"Answer the question using only the context. Reply with a short answer.\n\n"
                 f"Context:\n{ctx}\n\nQuestion: {q['question']}"}]
        enc = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True)
        ids = enc["input_ids"]
        t0 = time.perf_counter()
        with torch.no_grad():
            out = model.generate(input_ids=ids, attention_mask=enc["attention_mask"],
                                 max_new_tokens=64, do_sample=False)
        dt = time.perf_counter() - t0
        ans = tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()
        rows.append(dict(id=q["id"], prompt_tokens=ids.shape[1], output_tokens=out.shape[1] - ids.shape[1],
                         seconds=dt, answer=ans,
                         em=max(float(normalize(ans) == normalize(g)) for g in q["answers"]),
                         f1=max(f1(ans, g) for g in q["answers"])))
    import pandas as pd
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(outdir, "generation_log.csv"), index=False)
    print(df[["prompt_tokens", "output_tokens", "seconds", "em", "f1"]].mean().round(3))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", type=int, default=1000, help="questions for the retrieval pilot (10570 = all)")
    ap.add_argument("--generate", type=int, default=0, help="number of questions for the generation trial")
    ap.add_argument("--llm", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--model", default=BASELINE["model"])
    ap.add_argument("--no-energy", action="store_true")
    ap.add_argument("--mock", action="store_true", help="offline smoke test with fake data/embeddings")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    random.seed(SEED); np.random.seed(SEED)
    import pandas as pd

    env = dict(python=sys.version.split()[0], platform=platform.platform(), processor=platform.processor(),
               cpu_count=os.cpu_count(), model=args.model, llm=args.llm, seed=SEED, mock=args.mock,
               started=time.strftime("%Y-%m-%d %H:%M:%S"))
    for pkg in ["numpy", "torch", "transformers", "sentence_transformers", "codecarbon"]:
        try:
            env[pkg] = __import__(pkg).__version__
        except Exception:
            env[pkg] = None
    json.dump(env, open(os.path.join(args.out, "env.json"), "w"), indent=2)

    data = load_squad("dev-v1.1.json", args.mock)
    docs, questions = build_documents(data)
    print(f"{len(docs)} documents, {len(questions)} questions")
    qs = random.Random(SEED).sample(questions, min(args.questions, len(questions)))

    tok = WhitespaceTok() if args.mock else HFTok(args.model)
    embedder = load_embedder(args.model, args.mock)
    max_len = getattr(embedder, "max_seq_length", None)
    energy = not (args.no_energy or args.mock)

    # query embeddings are computed once per model (query-time cost, logged separately)
    with Tracker(energy, "query_embed", args.out) as tq:
        q_emb = np.asarray(embedder.encode([query_prefix(args.model) + q["question"] for q in qs],
                                           normalize_embeddings=True, batch_size=64))
    index_rows, query_rows = [], []
    baseline_run = None
    configs = [(s, o) for s in CHUNK_SIZES for o in OVERLAPS]
    random.Random(SEED).shuffle(configs)                      # shuffled run order
    for size, ov in configs:
        chunks = chunk_documents(docs, tok, size, ov)
        texts = [c["text"] for c in chunks]
        with Tracker(energy, f"index_{size}_{ov}", args.out) as ti:
            emb = np.asarray(embedder.encode(texts, normalize_embeddings=True, batch_size=32), dtype=np.float32)
        path = os.path.join(args.out, f"index_{size}_{int(ov*100)}.npy")
        np.save(path, emb)
        text_bytes = sum(len(t.encode()) for t in texts)
        index_rows.append(dict(chunk_size=size, overlap=ov, n_chunks=len(chunks),
                               total_tokens=sum(c["n_tokens"] for c in chunks),
                               truncated_chunks=sum(c["n_tokens"] > (max_len or 10**9) - 2 for c in chunks),
                               index_mb=os.path.getsize(path) / 1e6, text_mb=text_bytes / 1e6,
                               build_s=ti.seconds, build_kwh=ti.kwh, peak_rss_mb=peak_rss_mb()))
        with Tracker(energy, f"search_{size}_{ov}", args.out) as ts:
            hk, hb, ctx, order = evaluate(chunks, emb, q_emb, qs, BASELINE["k"])
        query_rows.append(dict(chunk_size=size, overlap=ov, k=BASELINE["k"], hit_at_k=hk,
                               hit_at_budget=hb, mean_context_tokens=ctx,
                               search_ms_per_q=1000 * ts.seconds / len(qs),
                               search_kwh=ts.kwh, query_embed_s=tq.seconds))
        print(f"size={size:5d} ov={ov:.2f} chunks={len(chunks):6d} hit@4={hk:.3f} hit@{TOKEN_BUDGET}tok={hb:.3f}")
        if size == BASELINE["size"] and abs(ov - BASELINE["overlap"]) < 1e-9:
            baseline_run = (chunks, order)

    idx, qry = pd.DataFrame(index_rows), pd.DataFrame(query_rows)
    idx.to_csv(os.path.join(args.out, "index_log.csv"), index=False)
    qry.to_csv(os.path.join(args.out, "query_log.csv"), index=False)
    summary = idx.merge(qry, on=["chunk_size", "overlap"]).sort_values(["chunk_size", "overlap"])
    summary.to_csv(os.path.join(args.out, "summary.csv"), index=False)
    print(summary[["chunk_size", "overlap", "n_chunks", "index_mb", "build_s", "hit_at_k", "hit_at_budget"]]
          .round(3).to_string(index=False))

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4))
    for ov, mk in zip(OVERLAPS, "osD"):
        s = summary[summary.overlap == ov]
        ax.plot(s.index_mb, s.hit_at_k, marker=mk, label=f"{int(ov*100)}% overlap")
        for _, r in s.iterrows():
            ax.annotate(str(r.chunk_size), (r.index_mb, r.hit_at_k), textcoords="offset points", xytext=(4, 4), fontsize=8)
    ax.set_xlabel("Index size (MB, float32 vectors)"); ax.set_ylabel("Hit rate @ 4")
    ax.set_title("Pilot: storage vs retrieval quality"); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(os.path.join(args.out, "storage_vs_hit.png"), dpi=200)
    if args.generate and not args.mock:
        print(f"Generation trial on {args.generate} questions (baseline setup) ...")
        try:
            with Tracker(energy, "generation", args.out) as tg:
                generate(qs, baseline_run[0], baseline_run[1], BASELINE["k"], args.generate, args, args.out)
            print(f"Generation took {tg.seconds:.1f} s" + (f", {tg.kwh*1000:.3f} Wh" if tg.kwh else ""))
        except Exception as e:
            import traceback; traceback.print_exc()
            print("Generation failed - retrieval results above are still saved.")
    print("Done. Results in", args.out)


if __name__ == "__main__":
    main()
