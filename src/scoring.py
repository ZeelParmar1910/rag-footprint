
import re
import string
from collections import Counter


def normalize_answer(text):
    text = text.lower()

    text = "".join(
        char for char in text
        if char not in string.punctuation
    )

    text = re.sub(r"\b(a|an|the)\b", " ", text)

    return " ".join(text.split())


def exact_match_score(prediction, ground_truth):
    return int(
        normalize_answer(prediction)
        == normalize_answer(ground_truth)
    )


def f1_score(prediction, ground_truth):
    prediction_tokens = normalize_answer(
        prediction
    ).split()

    ground_truth_tokens = normalize_answer(
        ground_truth
    ).split()

    common = (
        Counter(prediction_tokens)
        & Counter(ground_truth_tokens)
    )

    num_same = sum(common.values())

    if num_same == 0:
        return 0.0

    precision = num_same / len(prediction_tokens)
    recall = num_same / len(ground_truth_tokens)

    return 2 * precision * recall / (
        precision + recall
    )


def score_answer(prediction, ground_truths):
    if not ground_truths:
        raise ValueError("Reference answers required")

    em = max(
        exact_match_score(prediction, answer)
        for answer in ground_truths
    )

    f1 = max(
        f1_score(prediction, answer)
        for answer in ground_truths
    )

    return {"em": em, "f1": f1}


if __name__ == "__main__":
    print(score_answer(
        "Berlin", ["Berlin"]
    ))

    print(score_answer(
        "Berlin Germany", ["Berlin"]
    ))

    print(score_answer(
        "London", ["Berlin"]
    ))
