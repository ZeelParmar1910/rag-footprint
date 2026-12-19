
"""Block C: fixed samples, resumable answers, CPU measurements."""

import argparse
import csv
import gc
import json
import os
import pathlib
import random
import subprocess
import sys
import time

SETUPS = (
    [(m, 4) for m in ('minilm', 'bge-small', 'bge-base', 'bge-large')]
    + [('bge-small', k) for k in (1, 3, 5, 10)]
    + [('none', 0)]
)

PILOT = 'data/pilot20.json'
FULL_100 = 'data/sample100.json'
FULL_200 = 'data/sample200.json'

FIELDS = [
    'qid', 'question', 'references', 'answer',
    'retrieved_tokens', 'prompt_tokens', 'generated_tokens',
    'answer_time_s', 'em', 'f1', 'contains'
]


def sample_ids(sample):
    ids = json.loads(pathlib.Path(sample).read_text(encoding='utf-8'))

    expected = {
        PILOT: 20,
        FULL_100: 100,
        FULL_200: 200
    }.get(sample)

    if not ids or len(ids) != len(set(ids)) or (expected and len(ids) != expected):
        raise ValueError('Invalid sample IDs or sample size')

    return set(ids)


def output_path(model, k, repeat, block):
    return pathlib.Path('results/generation') / f'{block}_{model}_k{k}_r{repeat}.csv'


def read_rows(out, keep):
    if not out.exists():
        return []

    with out.open(newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f, strict=True)

        if reader.fieldnames != FIELDS:
            raise ValueError(f'Unexpected CSV header: {out}')

        rows = list(reader)

    seen = set()

    for row in rows:
        if (
            None in row
            or any(row.get(c) is None for c in FIELDS)
            or row['qid'] not in keep
            or row['qid'] in seen
        ):
            raise ValueError(f'Invalid or duplicate row in {out}; inspect before resuming')

        for c in FIELDS[4:]:
            float(row[c])

        seen.add(row['qid'])

    return rows


def save_rows(out, rows):
    # Atomic checkpoint after every answer.
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.tmp')

    with tmp.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
        f.flush()
        os.fsync(f.fileno())

    tmp.replace(out)


def run(model_key, k, sample, repeat, block):
    import torch

    from chunking import load_jsonl, chunk_docs
    from index import load_index, load_model, build_index, save_info
    from retrieve import retrieve_all
    from measure import Measure
    from scoring import score_answer
    from generate import load_generator, generate_with_metrics

    torch.manual_seed(42)

    keep = sample_ids(sample)
    all_questions = [
        q for q in load_jsonl('data/questions.jsonl')
        if q['qid'] in keep
    ]

    if len(all_questions) != len(keep):
        raise ValueError('Sample IDs do not match questions')

    out = output_path(model_key, k, repeat, block)
    rows = read_rows(out, keep)
    finished = {r['qid'] for r in rows}
    questions = [q for q in all_questions if q['qid'] not in finished]

    if not questions:
        print('Already complete:', out)
        return

    measured_block = block + '-resume' if rows else block

    tags = dict(
        block=measured_block,
        chunk_size=512,
        overlap=0.1,
        top_k=k,
        repeat=repeat
    )

    if k:
        try:
            emb, chunks = load_index(model_key, 512, 0.1)

        except FileNotFoundError:
            print('Building missing index:', model_key)
            chunks = chunk_docs(load_jsonl('data/docs.jsonl'), 512, 0.1)

            encoder, emb, info = build_index(
                chunks, model_key, 512, 0.1, block='C-setup'
            )

            save_info(info)
            del encoder
            gc.collect()

        with Measure('load', embed_model=model_key, note='retrieval model', **tags):
            encoder = load_model(model_key)

        top, _ = retrieve_all(encoder, model_key, emb, questions, **tags)

        contexts = [
            '\n\n'.join(chunks[i]['text'] for i in ids[:k])
            for ids in top
        ]

        retrieved = [
            sum(chunks[i]['n_tokens'] for i in ids[:k])
            for ids in top
        ]

        del encoder, emb, chunks
        gc.collect()

    else:
        contexts = [None] * len(questions)
        retrieved = [0] * len(questions)

    with Measure('load', embed_model=model_key, note='Qwen generator float32', **tags):
        tokenizer, model = load_generator()

    with Measure(
        'generate',
        embed_model=model_key,
        n_questions=len(questions),
        note=f'previous answers={len(rows)}; includes checkpoint IO',
        **tags
    ):
        for q, context, n_retrieved in zip(questions, contexts, retrieved):
            start = time.perf_counter()

            answer, n, generated = generate_with_metrics(
                tokenizer, model, q['question'], context
            )

            elapsed = time.perf_counter() - start

            row = dict(
                qid=q['qid'],
                question=q['question'],
                references=json.dumps(q['answers'], ensure_ascii=False),
                answer=answer,
                retrieved_tokens=n_retrieved,
                prompt_tokens=n,
                generated_tokens=generated,
                answer_time_s=elapsed
            )

            row.update(score_answer(answer, q['answers']))
            rows.append(row)
            save_rows(out, rows)

            print(f'{len(rows)}/{len(keep)} saved', flush=True)

    print(
        out,
        'EM:', sum(float(r['em']) for r in rows) / len(rows),
        'F1:', sum(float(r['f1']) for r in rows) / len(rows),
        'Contains:', sum(float(r['contains']) for r in rows) / len(rows)
    )


def jobs(pilot=False, pilot2=False, full_count=200, timed_repeats=2):
    if pilot and pilot2:
        raise ValueError('Choose either pilot or pilot2, not both')

    if pilot:
        result = [
            (m, k, 0, 'C-pilot', PILOT)
            for m, k in SETUPS
        ]

    elif pilot2:
        result = [
            (m, k, 0, 'C-pilot2', PILOT)
            for m, k in SETUPS
        ]

    else:
        full_sample = FULL_100 if full_count == 100 else FULL_200

        result = (
            [(m, k, 0, 'C', full_sample) for m, k in SETUPS]
            + [
                (m, k, r, 'C-timed', PILOT)
                for m, k in SETUPS
                for r in range(1, timed_repeats + 1)
            ]
        )

    random.Random(42).shuffle(result)
    return result


def drive(pilot=False, pilot2=False, full_count=200, timed_repeats=2):
    from measure import Measure

    todo = []

    for m, k, r, block, sample in jobs(
        pilot, pilot2, full_count, timed_repeats
    ):
        keep = sample_ids(sample)

        if len(read_rows(output_path(m, k, r, block), keep)) != len(keep):
            todo.append((m, k, r, block, sample))

    print('Remaining jobs:', len(todo))

    if not todo:
        return

    session_block = 'C-pilot2' if pilot2 else 'C-pilot' if pilot else 'C'

    with Measure('idle', block=session_block, note='session idle'):
        time.sleep(300)

    for m, k, r, block, sample in todo:
        time.sleep(60)

        subprocess.run(
            [
                sys.executable,
                __file__,
                '--model', m,
                '--k', str(k),
                '--sample', sample,
                '--repeat', str(r),
                '--block', block
            ],
            check=True
        )


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)

    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--plan', action='store_true')
    mode.add_argument('--pilot', action='store_true')
    mode.add_argument('--pilot2', action='store_true')
    mode.add_argument('--full', type=int, choices=(100, 200))
    mode.add_argument('--model', choices=sorted({m for m, k in SETUPS}))

    p.add_argument('--k', type=int, default=4)
    p.add_argument('--sample', choices=[PILOT, FULL_100, FULL_200])
    p.add_argument('--repeat', type=int, default=0)
    p.add_argument('--block', default='test')
    p.add_argument('--timed-repeats', type=int, choices=range(1, 5), default=2)

    a = p.parse_args()

    if a.plan:
        print('Pilot 1: 9 setups x 20 questions = 180 answers')
        print('Pilot 2: 9 setups x 20 questions = 180 answers')
        print('Full 100: 9 setups x 100 questions = 900 answers')
        print('Full 200: 9 setups x 200 questions = 1800 answers')
        print(
            f'Extra timed: 9 setups x {a.timed_repeats} repeats '
            f'x 20 questions = {9 * a.timed_repeats * 20} answers'
        )
        print('Full driver: 9 full jobs plus timed repeat jobs; each pilot: 9 jobs')

        for m, k in SETUPS:
            print(f'{m}: k={k}')

    elif a.pilot:
        drive(pilot=True)

    elif a.pilot2:
        drive(pilot2=True)

    elif a.full is not None:
        if a.sample is not None:
            p.error('--full selects its own sample; do not use --sample')

        drive(
            full_count=a.full,
            timed_repeats=a.timed_repeats
        )

    elif (a.model, a.k) in SETUPS:
        run(
            a.model,
            a.k,
            a.sample or PILOT,
            a.repeat,
            a.block
        )

    else:
        p.error('Invalid model and k combination')
