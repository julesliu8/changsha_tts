"""Analyze validation errors per IPA character unit."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from model_text_codec import decode_from_model, encode_nasal_units


ROOT = Path("e:/changsha_tts")
EVAL_FILE = ROOT / "results" / "model_eval.json"
TRAIN_LABEL = ROOT / "data" / "rec_gt_train.txt"
OUTPUT_FILE = ROOT / "results" / "ipa_validation_analysis.json"
CJK = r"\u3400-\u9fff\U00020000-\U0003134f"
LEADING_RE = re.compile(rf"^\s*[①-⑳0-9.、（）()]*\s*[{CJK}]+")
CJK_RE = re.compile(f"[{CJK}]")
IPA_CHARS = set("pmftnlȵɕɸkxŋszʃʰiyᴀɛuɑəɤɿɪoea012345")
NASAL_UNITS = set("\ue000\ue001\ue002\ue003\ue004\ue005\ue006\ue007\ue008")


def extract_ipa_tokens(text):
    leading = LEADING_RE.match(text or "")
    if not leading:
        return []
    tail = text[leading.end():].strip()
    definition = CJK_RE.search(tail)
    if definition:
        tail = tail[: definition.start()]
    encoded = encode_nasal_units(tail)
    return [char for char in encoded if char in IPA_CHARS or char in NASAL_UNITS]


def align(label, prediction):
    rows = len(label) + 1
    cols = len(prediction) + 1
    costs = [[0] * cols for _ in range(rows)]
    steps = [[None] * cols for _ in range(rows)]
    for i in range(1, rows):
        costs[i][0] = i
        steps[i][0] = "delete"
    for j in range(1, cols):
        costs[0][j] = j
        steps[0][j] = "insert"

    for i in range(1, rows):
        for j in range(1, cols):
            options = [
                (costs[i - 1][j - 1] + (label[i - 1] != prediction[j - 1]), "match"),
                (costs[i - 1][j] + 1, "delete"),
                (costs[i][j - 1] + 1, "insert"),
            ]
            costs[i][j], steps[i][j] = min(options)

    aligned = []
    i, j = len(label), len(prediction)
    while i or j:
        step = steps[i][j]
        if step == "match":
            aligned.append((label[i - 1], prediction[j - 1]))
            i -= 1
            j -= 1
        elif step == "delete":
            aligned.append((label[i - 1], None))
            i -= 1
        else:
            aligned.append((None, prediction[j - 1]))
            j -= 1
    return list(reversed(aligned))


def display(char):
    return decode_from_model(char) if char is not None else "∅"


def main():
    evaluation = json.loads(EVAL_FILE.read_text(encoding="utf-8"))
    train_frequency = Counter()
    for line in TRAIN_LABEL.read_text(encoding="utf-8").splitlines():
        _, encoded = line.split("\t", 1)
        train_frequency.update(extract_ipa_tokens(decode_from_model(encoded)))

    gt_frequency = Counter()
    correct = Counter()
    deleted = Counter()
    inserted = Counter()
    confusions = defaultdict(Counter)

    for item in evaluation["comparisons"]:
        label = extract_ipa_tokens(item["label"])
        prediction = extract_ipa_tokens(item["prediction"])
        for expected, actual in align(label, prediction):
            if expected is not None:
                gt_frequency[expected] += 1
            if expected == actual:
                correct[expected] += 1
            elif expected is None:
                inserted[actual] += 1
            elif actual is None:
                deleted[expected] += 1
                confusions[expected][None] += 1
            else:
                confusions[expected][actual] += 1

    characters = []
    for char in sorted(gt_frequency, key=lambda value: (value not in "012345", display(value))):
        total = gt_frequency[char]
        characters.append({
            "character": display(char),
            "train_count": train_frequency[char],
            "validation_count": total,
            "correct": correct[char],
            "recall": correct[char] / total,
            "deleted": deleted[char],
            "top_confusions": [
                {"as": display(other), "count": count}
                for other, count in confusions[char].most_common(5)
            ],
        })

    total_gt = sum(gt_frequency.values())
    total_correct = sum(correct.values())
    report = {
        "ipa_token_accuracy": total_correct / total_gt,
        "ipa_tokens": total_gt,
        "correct_ipa_tokens": total_correct,
        "characters": characters,
        "insertions": [
            {"character": display(char), "count": count}
            for char, count in inserted.most_common()
        ],
    }
    OUTPUT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
