"""Evaluate an exported recognition model and save readable comparisons."""

import json
import sys
from pathlib import Path

from model_text_codec import decode_from_model


ROOT = Path("e:/changsha_tts")
VAL_LABEL = ROOT / "data" / "rec_gt_val.txt"
PREDICTIONS_FILE = ROOT / "results" / "val_predicts.txt"
OUTPUT_FILE = ROOT / "results" / "model_eval.json"
NASALS = {"ɪ̃", "ã", "õ", "ẽ", "ɤ̃", "ɛ̃", "ĩ", "ũ", "ỹ"}


def edit_distance(left, right):
    previous = list(range(len(right) + 1))
    for i, char_left in enumerate(left, 1):
        current = [i]
        for j, char_right in enumerate(right, 1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (char_left != char_right),
            ))
        previous = current
    return previous[-1]


def nasal_count(text):
    return sum(text.count(nasal) for nasal in NASALS)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    predictions = {}
    for line in PREDICTIONS_FILE.read_text(encoding="utf-8").splitlines():
        image, prediction, confidence = line.rsplit("\t", 2)
        predictions[Path(image).name] = (decode_from_model(prediction), float(confidence))

    comparisons = []
    total_distance = 0
    total_length = 0
    exact = 0
    nasal_gt = 0
    nasal_pred = 0

    for line in VAL_LABEL.read_text(encoding="utf-8").splitlines():
        filename, encoded_label = line.split("\t", 1)
        label = decode_from_model(encoded_label)
        prediction, confidence = predictions.get(filename, ("", 0.0))
        distance = edit_distance(label, prediction)
        exact += prediction == label
        total_distance += distance
        total_length += max(1, len(label))
        nasal_gt += nasal_count(label)
        nasal_pred += nasal_count(prediction)
        comparisons.append({
            "image": filename,
            "label": label,
            "prediction": prediction,
            "confidence": confidence,
            "edit_distance": distance,
        })

    metrics = {
        "samples": len(comparisons),
        "exact_accuracy": exact / max(1, len(comparisons)),
        "character_accuracy": 1 - total_distance / max(1, total_length),
        "label_nasal_count": nasal_gt,
        "predicted_nasal_count": nasal_pred,
    }
    OUTPUT_FILE.write_text(
        json.dumps({"metrics": metrics, "comparisons": comparisons}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"Saved: {OUTPUT_FILE}")
    for item in comparisons[:10]:
        print(f"GT: {item['label']}")
        print(f"PR: {item['prediction']} ({item['confidence']:.3f})")


if __name__ == "__main__":
    main()
