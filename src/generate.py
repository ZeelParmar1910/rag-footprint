
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

MODEL_NAME = "Qwen/Qwen2.5-1.5B-Instruct"


def load_generator():
    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME
    )

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        torch_dtype=torch.float32
    )

    model.to("cpu")
    model.eval()

    return tokenizer, model


def generate_answer(tokenizer, model, question, context):

    messages = [
        {
            "role": "system",
            "content": (
                "Answer the question using the given "
                "context. Provide only a short answer."
            )
        },
        {
            "role": "user",
            "content": (
                f"Context: {context}\n"
                f"Question: {question}"
            )
        }
    ]

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        prompt,
        return_tensors="pt"
    ).to("cpu")

    with torch.inference_mode():
        outputs = model.generate(
            **inputs,
            max_new_tokens=64,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id
        )

    generated_tokens = outputs[
        0, inputs["input_ids"].shape[1]:
    ]

    answer = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True
    ).strip()

    return answer


if __name__ == "__main__":

    print("Loading Qwen model...")

    tokenizer, model = load_generator()

    question = "What is the capital of Germany?"
    context = "Berlin is the capital of Germany."

    answer = generate_answer(
        tokenizer,
        model,
        question,
        context
    )

    print("Question:", question)
    print("Generated answer:", answer)

    from scoring import score_answer

    print("Scores:", score_answer(answer, ["Berlin"]))
