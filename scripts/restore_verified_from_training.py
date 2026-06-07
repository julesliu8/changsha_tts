"""Restore historical verified review state from generated training data."""

import hashlib
import json
import sys
from pathlib import Path

from model_text_codec import decode_from_model


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
SPLITS = (
    (ROOT / "data" / "train", ROOT / "data" / "rec_gt_train.txt"),
    (ROOT / "data" / "val", ROOT / "data" / "rec_gt_val.txt"),
)


def image_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_labels(directory, label_file):
    labels = {}
    for line in label_file.read_text(encoding="utf-8").splitlines():
        filename, encoded_text = line.split("\t", 1)
        labels[image_hash(directory / filename)] = decode_from_model(encoded_text)
    return labels


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    labels = {}
    for directory, label_file in SPLITS:
        labels.update(load_labels(directory, label_file))

    items = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    restored = 0
    already_verified = 0
    skipped = 0
    unmatched = set(labels)

    for item in items:
        digest = image_hash(Path(item["crop_path"]))
        if digest not in labels:
            continue
        unmatched.discard(digest)

        # Recent browser decisions take priority over historical training state.
        if item.get("verified"):
            already_verified += 1
            continue
        if item.get("skipped"):
            skipped += 1
            continue

        item["corrected_text"] = labels[digest]
        item["verified"] = True
        item["verified_source"] = "restored-from-training-label"
        restored += 1

    RESULTS_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Historical labels: {len(labels)}")
    print(f"Restored as verified: {restored}")
    print(f"Already verified in browser: {already_verified}")
    print(f"Kept skipped browser decisions: {skipped}")
    print(f"Unmatched historical labels: {len(unmatched)}")
    print(f"Total verified now: {sum(bool(item.get('verified')) for item in items)}")


if __name__ == "__main__":
    main()
