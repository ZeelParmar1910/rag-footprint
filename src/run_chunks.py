"""Block A (RQ1): the chunk size x overlap experiment. Zeel and Vighnajit.

12 setups (4 chunk sizes x 3 overlaps), embedding model bge-small.

  python src/run_chunks.py --plan        show what will run, and how far it is
  python src/run_chunks.py --quality     hit rates on ALL questions, once per setup
  python src/run_chunks.py --timed       10 timed repeats per setup (index + retrieval sample)
  python src/run_chunks.py --check       look for throttled (unusually slow) repeats
  python src/run_chunks.py --redo 512 0.1 3     exclude that repeat and run it again

Both --quality and --timed can be stopped with Ctrl+C and started again: finished
work is skipped.
"""
import csv
import itertools
import json
import pathlib
import random
import statistics
import subprocess
import sys
import time

SIZES = [128, 256, 512, 1024]
OVERLAPS = [0.0, 0.1, 0.2]
MODEL = "bge-small"
REPEATS = 10
N_TIMED_QUESTIONS = 1000
COOLDOWN_S = 60
IDLE_S = 300
SEED = 42
DONE = pathlib.Path("results/done_A.jsonl")
TIMED_SAMPLE = pathlib.Path("data/sample1000.json")
LOG = pathlib.Path("results/run_log.csv")


def setups():
    return list(itertools.product(SIZES, OVERLAPS))


def timed_plan():
    plan = [(s, o, r) for s, o in setups() for r in range(REPEATS)]
    random.Random(SEED).shuffle(plan)
    return plan


def done_keys():
    return set(DONE.read_text().splitlines()) if DONE.exists() else set()


def key(size, overlap, repeat):
    return json.dumps([size, overlap, repeat])


def hits_file(size, overlap):
    return pathlib.Path("results/hits") / f"{MODEL}_{size}_{int(overlap * 100)}.csv"


def timed_questions():
    from chunking import load_jsonl
    questions = load_jsonl("data/questions.jsonl")
    if not TIMED_SAMPLE.exists():
        sample = random.Random(SEED).sample(sorted(q["qid"] for q in questions), N_TIMED_QUESTIONS)
        TIMED_SAMPLE.write_text(json.dumps(sample), encoding="utf-8")
    keep = set(json.loads(TIMED_SAMPLE.read_text(encoding="utf-8")))
    return [q for q in questions if q["qid"] in keep]


# ---------- one job, run in its own fresh Python process ----------

def run_quality_job(size, overlap):
    """Build the index once and measure hit rates on all questions. Not a timed repeat."""
    from chunking import chunk_docs, load_jsonl
    from index import build_index, save_info
    from retrieve import retrieve_all, score_retrieval, save_hits, print_summary
    docs = load_jsonl("data/docs.jsonl")
    questions = load_jsonl("data/questions.jsonl")
    chunks = chunk_docs(docs, size, overlap)
    model, emb, info = build_index(chunks, MODEL, size, overlap, block="A-quality")
    save_info(info)
    top, _ = retrieve_all(model, MODEL, emb, questions, chunk_size=size, overlap=overlap,
                          block="A-quality")
    rows = score_retrieval(questions, chunks, top, size)
    save_hits(rows, MODEL, size, overlap)
    print(f"\nSetup {size} tokens, {int(overlap * 100)}% overlap: {info['n_chunks']} chunks, "
          f"vectors {info['vectors_mb']} MB, text {info['text_mb']} MB")
    print_summary(rows, size)


def run_timed_job(size, overlap, repeat):
    """One timed repeat: load model, build index, retrieve for the 1,000-question sample."""
    from chunking import chunk_docs, load_jsonl
    from index import build_index
    from retrieve import retrieve_all, save_latency
    docs = load_jsonl("data/docs.jsonl")
    questions = timed_questions()
    chunks = chunk_docs(docs, size, overlap)
    model, emb, _ = build_index(chunks, MODEL, size, overlap, block="A", repeat=repeat)
    _, latency_ms = retrieve_all(model, MODEL, emb, questions, chunk_size=size,
                                 overlap=overlap, block="A", repeat=repeat)
    save_latency(latency_ms, MODEL, size, overlap, block="A", repeat=repeat)


# ---------- drivers ----------

def child(*args):
    return subprocess.run([sys.executable, __file__, *map(str, args)]).returncode == 0


def idle_measurement():
    from measure import Measure
    print(f"Idle measurement for {IDLE_S} s. Do not touch the laptop ...")
    with Measure("idle", block="A", note="session idle"):
        time.sleep(IDLE_S)


def drive_quality():
    todo = [(s, o) for s, o in setups() if not hits_file(s, o).exists()]
    print(f"Quality pass: {len(todo)} of {len(setups())} setups to do")
    for i, (s, o) in enumerate(todo, 1):
        print(f"\n=== quality {i}/{len(todo)}: {s} tokens, {int(o * 100)}% overlap ===")
        if not child("--quality-job", s, o):
            print("FAILED; fix the error and start --quality again")
            return
    print("\nQuality pass complete.")


def drive_timed():
    plan, done = timed_plan(), done_keys()
    todo = [j for j in plan if key(*j) not in done]
    print(f"Timed runs: {len(todo)} of {len(plan)} to do")
    if not todo:
        return
    idle_measurement()
    start = time.time()
    for i, (s, o, r) in enumerate(todo, 1):
        time.sleep(COOLDOWN_S)
        t0 = time.time()
        ok = child("--timed-job", s, o, r)
        if ok:
            with open(DONE, "a") as f:
                f.write(key(s, o, r) + "\n")
        per_job = (time.time() - start) / i
        print(f"[{i}/{len(todo)}] {s} tokens {int(o * 100)}% repeat {r}: "
              f"{'ok' if ok else 'FAILED (will be retried next start)'} in {time.time() - t0:.0f} s; "
              f"about {per_job * (len(todo) - i) / 3600:.1f} h left", flush=True)
    print("\nTimed runs finished. Now run:  python src/run_chunks.py --check")


def read_log():
    with open(LOG, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check():
    rows = [r for r in read_log() if r["block"] == "A" and r["status"] == "ok"
            and r["stage"] in ("index", "retrieve")]
    groups = {}
    for r in rows:
        groups.setdefault((r["chunk_size"], r["overlap"], r["stage"]), []).append(r)
    flagged = 0
    print(f"{'size':>5} {'overlap':>7} {'stage':>9} {'n':>3} {'median_s':>9} {'min_s':>8} {'max_s':>8}")
    for (size, ov, stage), rs in sorted(groups.items(), key=lambda g: (int(g[0][0]), float(g[0][1]), g[0][2])):
        d = [float(r["duration_s"]) for r in rs]
        med = statistics.median(d)
        print(f"{size:>5} {ov:>7} {stage:>9} {len(d):>3} {med:>9.1f} {min(d):>8.1f} {max(d):>8.1f}")
        for r in rs:
            if float(r["duration_s"]) > 1.2 * med:
                flagged += 1
                print(f"   SLOW: repeat {r['repeat']} took {float(r['duration_s']):.1f} s "
                      f"(more than 20% above the median). Redo with:\n"
                      f"   python src/run_chunks.py --redo {size} {ov} {r['repeat']}")
    done = len(done_keys())
    print(f"\n{done} of {len(setups()) * REPEATS} timed runs done, {flagged} slow repeat(s) flagged.")


def redo(size, overlap, repeat):
    """Mark the existing rows of this repeat as excluded, then run it again."""
    rows = read_log()
    for r in rows:
        if (r["block"] == "A" and r["status"] == "ok" and r["chunk_size"] == str(size)
                and r["overlap"] == str(overlap) and r["repeat"] == str(repeat)):
            r["status"] = "excluded"
            r["note"] = (r["note"] + " slow repeat, more than 20% above median; redone").strip()
    with open(LOG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    time.sleep(COOLDOWN_S)
    print("redo", "ok" if child("--timed-job", size, overlap, repeat) else "FAILED")


def show_plan():
    plan, done = timed_plan(), done_keys()
    q_done = sum(hits_file(s, o).exists() for s, o in setups())
    print(f"Quality pass: {q_done} of {len(setups())} setups done")
    print(f"Timed runs:   {sum(key(*j) in done for j in plan)} of {len(plan)} done")
    print("First timed runs in the shuffled order:", plan[:5])


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "--plan":
        show_plan()
    elif a[0] == "--quality":
        drive_quality()
    elif a[0] == "--timed":
        drive_timed()
    elif a[0] == "--check":
        check()
    elif a[0] == "--redo":
        redo(int(a[1]), float(a[2]), int(a[3]))
    elif a[0] == "--quality-job":
        run_quality_job(int(a[1]), float(a[2]))
    elif a[0] == "--timed-job":
        run_timed_job(int(a[1]), float(a[2]), int(a[3]))
    else:
        print(__doc__)
