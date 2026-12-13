"""Block B: quality on all questions; 40 timed repeats on Block A's fixed sample."""
import argparse
import csv
import json
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

MODELS = ['minilm', 'bge-small', 'bge-base', 'bge-large']
CHUNK_SIZE, OVERLAP, REPEATS, SEED = 512, 0.1, 10, 42
BLOCK = 'B'
DONE = Path('results/done_B.jsonl')
LOG = Path('results/run_log.csv')
TIMED_SAMPLE = Path('data/sample1000.json')
COOLDOWN_S, IDLE_S = 60, 300


def timed_questions():
    from chunking import load_jsonl
    questions = load_jsonl('data/questions.jsonl')
    if not TIMED_SAMPLE.exists():
        sample = random.Random(SEED).sample(sorted(q['qid'] for q in questions), 1000)
        TIMED_SAMPLE.write_text(json.dumps(sample), encoding='utf-8')
    sample = json.loads(TIMED_SAMPLE.read_text(encoding='utf-8'))
    keep = set(sample)
    selected = [q for q in questions if q['qid'] in keep]
    if len(sample) != 1000 or len(keep) != 1000 or len(selected) != 1000:
        raise ValueError('Expected exactly 1000 unique timed questions')
    return selected


def timed_plan():
    jobs = [(m, r) for m in MODELS for r in range(REPEATS)]
    random.Random(SEED).shuffle(jobs)
    return jobs


def key(m, r):
    return json.dumps([m, r])


def done_keys():
    return set(DONE.read_text(encoding='utf-8').splitlines()) if DONE.exists() else set()


def mark_done(m, r):
    DONE.parent.mkdir(parents=True, exist_ok=True)
    with DONE.open('a', encoding='utf-8') as f:
        f.write(key(m, r) + '\n')


def quality_ready(m):
    return (Path('results/hits', f'{m}_512_10.csv').exists()
            and Path('indexes', f'{m}_512_10', 'embeddings.npy').exists()
            and Path('indexes', f'{m}_512_10', 'chunks.jsonl').exists())


def quality_job(m, test=False):
    from chunking import chunk_docs, load_jsonl
    from index import build_index, save_info
    from retrieve import retrieve_all, score_retrieval, save_hits, print_summary
    questions = load_jsonl('data/questions.jsonl')
    if test:
        questions = questions[:5]
    chunks = chunk_docs(load_jsonl('data/docs.jsonl'), CHUNK_SIZE, OVERLAP)
    block = 'B-test' if test else 'B-quality'
    model, emb, info = build_index(chunks, m, CHUNK_SIZE, OVERLAP, block=block)
    top, _ = retrieve_all(model, m, emb, questions, chunk_size=CHUNK_SIZE,
                          overlap=OVERLAP, block=block)
    rows = score_retrieval(questions, chunks, top, CHUNK_SIZE)
    if not test:
        save_info(info)
        save_hits(rows, m, CHUNK_SIZE, OVERLAP)
    print_summary(rows, CHUNK_SIZE)


def run_timed_job(m, repeat):
    from chunking import chunk_docs, load_jsonl
    from index import build_index
    from retrieve import retrieve_all, save_latency
    questions = timed_questions()
    chunks = chunk_docs(load_jsonl('data/docs.jsonl'), CHUNK_SIZE, OVERLAP)
    model, emb, _ = build_index(chunks, m, CHUNK_SIZE, OVERLAP, block=BLOCK, repeat=repeat)
    _, latency = retrieve_all(model, m, emb, questions, chunk_size=CHUNK_SIZE,
                              overlap=OVERLAP, block=BLOCK, repeat=repeat)
    save_latency(latency, m, CHUNK_SIZE, OVERLAP, block=BLOCK, repeat=repeat)


def child(*args):
    subprocess.run([sys.executable, __file__, *map(str, args)], check=True)


def drive_quality():
    for m in MODELS:
        if not quality_ready(m):
            child('--quality-job', m)
        else:
            print('Already completed:', m)


def drive_timed():
    todo = [(m, r) for m, r in timed_plan() if key(m, r) not in done_keys()]
    print(f'{len(todo)} of 40 timed runs remaining')
    if not todo:
        return
    from measure import Measure
    with Measure('idle', block=BLOCK, note='session idle'):
        time.sleep(IDLE_S)
    for m, r in todo:
        time.sleep(COOLDOWN_S)
        child('--timed-job', m, r)
        mark_done(m, r)
        print('Completed', m, r, flush=True)


def read_log():
    if not LOG.exists():
        return []
    with LOG.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def check():
    rows = [r for r in read_log() if r['block'] == BLOCK and r['status'] == 'ok']
    flagged = set()
    for m in MODELS:
        for stage in ('index', 'retrieve'):
            group = [r for r in rows if r['embed_model'] == m and r['stage'] == stage]
            if not group:
                continue
            med = statistics.median(float(r['duration_s']) for r in group)
            print(m, stage, 'n=', len(group), 'median seconds=', med)
            for r in group:
                if float(r['duration_s']) > 1.2 * med:
                    flagged.add((m, int(r['repeat'])))
    for m, r in sorted(flagged):
        print(f'SLOW: python src/run_embeddings.py --redo {m} {r}')
    print(f'{len(done_keys())} of 40 timed runs done; {len(flagged)} slow repeats flagged')


def redo(m, repeat):
    rows = read_log()
    matched = False
    for r in rows:
        if (r['block'] == BLOCK and r['status'] == 'ok' and r['embed_model'] == m
                and r['repeat'] == str(repeat)):
            r['status'] = 'excluded'
            r['note'] = (r['note'] + ' slow repeat, more than 20% above median; redone').strip()
            matched = True
    if not matched:
        print('No matching completed repeat found')
        return
    tmp = LOG.with_suffix('.tmp')
    with tmp.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    tmp.replace(LOG)
    if DONE.exists():
        tmp = DONE.with_suffix('.tmp')
        tmp.write_text(''.join(k + '\n' for k in sorted(done_keys() - {key(m, repeat)})), encoding='utf-8')
        tmp.replace(DONE)
    time.sleep(COOLDOWN_S)
    child('--timed-job', m, repeat)
    mark_done(m, repeat)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group()
    for flag in ('plan', 'quality', 'timed', 'check'):
        g.add_argument('--' + flag, action='store_true')
    g.add_argument('--test', nargs='?', const='bge-small', choices=MODELS)
    g.add_argument('--quality-job', choices=MODELS)
    g.add_argument('--timed-job', nargs=2)
    g.add_argument('--redo', nargs=2)
    a = p.parse_args()
    if a.timed_job or a.redo:
        m, r = a.timed_job or a.redo
        try:
            r = int(r)
        except ValueError:
            p.error('Repeat must be an integer')
        if m not in MODELS or not 0 <= r < REPEATS:
            p.error('Invalid model or repeat (0-9)')
        (run_timed_job if a.timed_job else redo)(m, r)
    elif a.quality_job:
        quality_job(a.quality_job)
    elif a.test:
        quality_job(a.test, test=True)
    elif a.quality:
        drive_quality()
    elif a.timed:
        drive_timed()
    elif a.check:
        check()
    else:
        print('Block B: 40 planned runs; 1000 timed questions per run')
        print('Quality setups ready:', sum(quality_ready(m) for m in MODELS), 'of 4')
        print('Timed runs done:', len(done_keys()), 'of 40')
        print(timed_plan())


if __name__ == '__main__':
    main()
