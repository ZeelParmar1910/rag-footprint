"""Block C: CPU generation, fixed SQuAD samples and measured stages."""
import argparse
import csv
import gc
import json
import pathlib
import random
import subprocess
import sys
import time

MODEL = 'Qwen/Qwen2.5-1.5B-Instruct'
SETUPS = [('minilm',4), ('bge-small',4), ('bge-base',4), ('bge-large',4)] + [('bge-small',k) for k in (1,3,5,10)] + [('none',0)]


def run(model_key, k, sample, repeat, block):
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    from chunking import load_jsonl
    from index import load_index, load_model
    from retrieve import retrieve_all
    from measure import Measure
    from scoring import score_answer
    torch.manual_seed(42)
    keep = set(json.loads(pathlib.Path(sample).read_text(encoding='utf-8')))
    questions = [q for q in load_jsonl('data/questions.jsonl') if q['qid'] in keep]
    if len(questions) != len(keep) or not questions:
        raise ValueError('Sample IDs do not match questions')
    tags = dict(block=block, chunk_size=512, overlap=0.1, top_k=k, repeat=repeat)
    if k:
        emb, chunks = load_index(model_key, 512, 0.1)
        with Measure('load', embed_model=model_key, note='retrieval model', **tags):
            encoder = load_model(model_key)
        top, _ = retrieve_all(encoder, model_key, emb, questions, **tags)
        contexts = ['\n\n'.join(chunks[i]['text'] for i in ids[:k]) for ids in top]
        retrieved = [sum(chunks[i]['n_tokens'] for i in ids[:k]) for ids in top]
        del encoder, emb, chunks
        gc.collect()
    else:
        contexts, retrieved = ['']*len(questions), [0]*len(questions)
    with Measure('load', embed_model=model_key, note='Qwen generator', **tags):
        tokenizer = AutoTokenizer.from_pretrained(MODEL)
        model = AutoModelForCausalLM.from_pretrained(MODEL).to('cpu').eval()
    rows = []
    with Measure('generate', embed_model=model_key, n_questions=len(questions), **tags):
        for q, context, n_retrieved in zip(questions, contexts, retrieved):
            prompt = 'Answer the question with a short answer only.\n'
            if k:
                prompt += 'Context:\n' + context + '\n'
            prompt += 'Question: ' + q['question']
            start = time.perf_counter()
            text = tokenizer.apply_chat_template([{'role':'user','content':prompt}], tokenize=False, add_generation_prompt=True)
            inputs = tokenizer(text, return_tensors='pt', add_special_tokens=False)
            n = inputs['input_ids'].shape[1]
            with torch.inference_mode():
                output = model.generate(**inputs, do_sample=False, max_new_tokens=64)
            new = output[0,n:]
            answer = tokenizer.decode(new, skip_special_tokens=True).strip()
            elapsed = time.perf_counter()-start
            rows.append(dict(qid=q['qid'], question=q['question'], references=json.dumps(q['answers'], ensure_ascii=False), answer=answer, retrieved_tokens=n_retrieved, prompt_tokens=n, generated_tokens=len(new), answer_time_s=elapsed))
    for row, q in zip(rows, questions):
        row.update(score_answer(row['answer'], q['answers']))
    out = pathlib.Path('results/generation') / f'{block}_{model_key}_k{k}_r{repeat}.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.tmp')
    with tmp.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    tmp.replace(out)
    print(out, 'EM:', sum(r['em'] for r in rows)/len(rows), 'F1:', sum(r['f1'] for r in rows)/len(rows))


def drive(sample, repeats, block):
    from measure import Measure
    jobs = [(m,k,r) for m,k in SETUPS for r in range(repeats)]
    random.Random(42).shuffle(jobs)
    with Measure('idle', block=block, note='session idle'):
        time.sleep(300)
    for m,k,r in jobs:
        out = pathlib.Path('results/generation') / f'{block}_{m}_k{k}_r{r}.csv'
        if out.exists():
            continue
        time.sleep(60)
        subprocess.run([sys.executable,__file__,'--model',m,'--k',str(k),'--sample',sample,'--repeat',str(r),'--block',block],check=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--plan',action='store_true')
    p.add_argument('--pilot',action='store_true'); p.add_argument('--full',action='store_true')
    p.add_argument('--model',choices=[m for m,k in SETUPS]); p.add_argument('--k',type=int,default=4)
    p.add_argument('--sample',default=None); p.add_argument('--repeat',type=int,default=0)
    p.add_argument('--block',default='test'); a=p.parse_args()
    if a.plan:
        for m,k in SETUPS: print(f'{m}: k={k}, 5 repeats')
        print('Pilot runs: 9; Full runs: 45')
    elif a.pilot: drive('data/pilot20.json',1,'C-pilot')
    elif a.full:
        if a.sample not in ('data/sample200.json', 'data/sample500.json'):
            p.error('Choose the agreed full sample explicitly')
        drive(a.sample,5,'C')
    elif a.model and (a.model,a.k) in SETUPS: run(a.model,a.k,a.sample or 'data/pilot20.json',a.repeat,a.block)
    else: p.error('Choose --pilot, --full or a valid --model and --k combination')
