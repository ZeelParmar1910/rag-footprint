
"""Shared CPU generation and prompt for all experiments."""

MODEL_NAME = 'Qwen/Qwen2.5-1.5B-Instruct'


def load_generator():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        dtype=torch.float32
    ).to('cpu').eval()

    return tokenizer, model


def build_prompt(question, context=None):
    """Build a prompt for extractive or no-retrieval question answering."""

    if context is not None and context.strip():
        prompt = (
            "You are an extractive question-answering system.\n"
            "Answer using ONLY information explicitly stated in the context.\n\n"

            "STRICT RULES:\n"
            "1. Return only the exact answer from the context.\n"
            "2. The answer must be a name, number, date, or short phrase.\n"
            "3. Use the same words as they appear in the context.\n"
            "4. Never write a complete sentence or explanation.\n"
            "5. Never repeat or rephrase the question.\n"
            "6. Do not add introductory words such as 'The answer is'.\n"
            "7. Do not use information from your own knowledge.\n"
            "8. If the answer is not present in the context, return exactly "
            "'Not stated'.\n\n"

            "EXAMPLES:\n\n"

            "Context: LumaTech opened its first office in Riverton in 2018.\n"
            "Question: Where did LumaTech open its first office?\n"
            "Answer: Riverton\n\n"

            "Context: The Bluebird Festival began on 14 June 2022.\n"
            "Question: When did the Bluebird Festival begin?\n"
            "Answer: 14 June 2022\n\n"

            "Context: Ardent Motors designed the Falcon vehicle.\n"
            "Question: Which company designed the Falcon vehicle?\n"
            "Answer: Ardent Motors\n\n"

            "Context:\n" + context + "\n"
            "Question: " + question + "\n"
            "Answer:"
        )

    else:
        prompt = (
            "You are a concise question-answering system.\n"
            "No retrieved context is available.\n"
            "Answer the question using your own pretrained knowledge.\n\n"

            "STRICT RULES:\n"
            "1. Return only a name, number, date, or short phrase.\n"
            "2. Do not write a complete sentence or explanation.\n"
            "3. Do not repeat or rephrase the question.\n"
            "4. Do not add introductory words such as 'The answer is'.\n"
            "5. If you do not know the answer, return exactly "
            "'I don't know'.\n\n"

            "Question: " + question + "\n"
            "Answer:"
        )

    return prompt


def generate_with_metrics(tokenizer, model, question, context=None):
    import torch

    text = tokenizer.apply_chat_template(
        [{'role': 'user', 'content': build_prompt(question, context)}],
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        text,
        return_tensors='pt',
        add_special_tokens=False
    ).to('cpu')

    n = inputs['input_ids'].shape[1]

    with torch.inference_mode():
        output = model.generate(
            **inputs,
            do_sample=False,
            max_new_tokens=64,
            pad_token_id=tokenizer.eos_token_id
        )

    new = output[0, n:]

    return (
        tokenizer.decode(new, skip_special_tokens=True).strip(),
        n,
        len(new)
    )


def generate_answer(tokenizer, model, question, context=None):
    return generate_with_metrics(
        tokenizer,
        model,
        question,
        context
    )[0]


if __name__ == '__main__':
    from scoring import score_answer

    tokenizer, model = load_generator()

    answer = generate_answer(
        tokenizer,
        model,
        'What is the capital of Germany?',
        'Berlin is the capital of Germany.'
    )

    print('Generated answer:', answer)
    print('Scores:', score_answer(answer, ['Berlin']))
