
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


def contains_score(prediction, ground_truth):
    """Check whether reference tokens appear consecutively in the prediction."""

    prediction_tokens = normalize_answer(
        prediction
    ).split()

    reference_tokens = normalize_answer(
        ground_truth
    ).split()

    if not reference_tokens:
        return 0

    reference_length = len(reference_tokens)

    if reference_length > len(prediction_tokens):
        return 0

    for start in range(
        len(prediction_tokens) - reference_length + 1
    ):
        if (
            prediction_tokens[
                start:start + reference_length
            ] == reference_tokens
        ):
            return 1

    return 0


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

    contains = max(
        contains_score(prediction, answer)
        for answer in ground_truths
    )

    return {
        "em": em,
        "f1": f1,
        "contains": contains
    }


if __name__ == "__main__":
    # Existing scoring examples
    print(score_answer("Berlin", ["Berlin"]))
    print(score_answer("Berlin Germany", ["Berlin"]))
    print(score_answer("London", ["Berlin"]))

    print(score_answer(
        "Newton was the number one pick in the 2011 NFL draft.",
        ["2011"]
    ))

    # Regression tests for complete-token matching
    assert contains_score("partial", "art") == 0
    assert contains_score("art museum", "art") == 1
    assert contains_score("2011 NFL draft", "2011") == 1
    assert contains_score("New York City", "New York") == 1
    assert contains_score("London", "Berlin") == 0

    print("\nAll containment tests passed.")
