"""Shared CPU generation and prompt for all experiments."""
MODEL_NAME = 'Qwen/Qwen2.5-1.5B-Instruct'


def load_generator():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, dtype=torch.float32).to('cpu').eval()
    return tokenizer, model


def build_prompt(question, context=None):
    prompt = 'Answer the question with a short answer only.\n'
    if context is not None:
        prompt += 'Context:\n' + context + '\n'
    return prompt + 'Question: ' + question


def generate_with_metrics(tokenizer, model, question, context=None):
    import torch
    text = tokenizer.apply_chat_template(
        [{'role': 'user', 'content': build_prompt(question, context)}],
        tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors='pt', add_special_tokens=False).to('cpu')
    n = inputs['input_ids'].shape[1]
    with torch.inference_mode():
        output = model.generate(**inputs, do_sample=False, max_new_tokens=64,
                                pad_token_id=tokenizer.eos_token_id)
    new = output[0, n:]
    return tokenizer.decode(new, skip_special_tokens=True).strip(), n, len(new)


def generate_answer(tokenizer, model, question, context=None):
    return generate_with_metrics(tokenizer, model, question, context)[0]


if __name__ == '__main__':
    from scoring import score_answer
    tokenizer, model = load_generator()
    answer = generate_answer(tokenizer, model, 'What is the capital of Germany?',
                             'Berlin is the capital of Germany.')
    print('Generated answer:', answer)
    print('Scores:', score_answer(answer, ['Berlin']))
