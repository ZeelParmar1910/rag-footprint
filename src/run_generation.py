"""Local development smoke test only; not an official measured run."""
import argparse
import csv
import json
import time
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model', choices=['minilm','bge-small','bge-base','bge-large'], default='bge-small')
    p.add_argument('--k', type=int, choices=[0,1,3,4,5,10], default=4)
    p.add_argument('--n', type=int, default=3)
    a = p.parse_args()
    if not 1 <= a.n <= 20:
        p.error('Choose 1 to 20 questions for local testing')
    from chunking import chunk_docs, load_jsonl
    from generate import load_generator, generate_answer
    from scoring import score_answer
    questions = load_jsonl('data/questions.jsonl')[:a.n]
    if len(questions) != a.n:
        raise ValueError('Not enough questions')
    if a.k:
        from index import build_index
        from retrieve import retrieve_all
        chunks = chunk_docs(load_jsonl('data/docs.jsonl'), 512, 0.1)
        encoder, emb, _ = build_index(chunks, a.model, 512, 0.1, block='C-test')
        top, _ = retrieve_all(encoder, a.model, emb, questions, chunk_size=512, overlap=0.1, block='C-test', top_k=a.k)
        del encoder, emb
    else:
        print('Running without retrieval')
        chunks, top = [], [[] for q in questions]
    tokenizer, model = load_generator()
    rows = []
    for q, ids in zip(questions, top):
        selected = ids[:a.k]
        context = '\n\n'.join(chunks[i]['text'] for i in selected)
        start = time.perf_counter()
        if a.k:
            answer = generate_answer(tokenizer, model, q['question'], context)
        else:
            import torch
            messages = [{'role':'system','content':'Answer the question. Provide only a short answer.'}, {'role':'user','content':f"Question: {q['question']}"}]
            prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = tokenizer(prompt, return_tensors='pt').to('cpu')
            with torch.inference_mode():
                output = model.generate(**inputs, max_new_tokens=64, do_sample=False, pad_token_id=tokenizer.eos_token_id)
            answer = tokenizer.decode(output[0, inputs['input_ids'].shape[1]:], skip_special_tokens=True).strip()
        elapsed = time.perf_counter() - start
        scores = score_answer(answer, q['answers'])
        rows.append(dict(qid=q['qid'], question=q['question'], reference_answers=json.dumps(q['answers'],ensure_ascii=False), generated_answer=answer, embed_model=a.model if a.k else 'none', top_k=a.k, retrieved_tokens=sum(chunks[i]['n_tokens'] for i in selected), em=scores['em'], f1=scores['f1'], answer_time_s=round(elapsed,3)))
        print('Question:',q['question'],'\nGenerated:',answer,'\nScores:',scores)
    label = a.model if a.k else 'none'
    out = Path(f'results/generation_test_{label}_k{a.k}.csv')
    out.parent.mkdir(exist_ok=True)
    with out.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print('Average EM:',sum(r['em'] for r in rows)/len(rows))
    print('Average F1:',sum(r['f1'] for r in rows)/len(rows))
    print('Results saved:',out)
    print('Generation test completed successfully!')


if __name__ == '__main__':
    main()
