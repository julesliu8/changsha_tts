"""Create deterministic train/validation splits from clean verified labels."""

import json
import shutil
import sys
from collections import Counter
from pathlib import Path

from audit_annotations import audit_item
from model_text_codec import encode_for_model


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
TRAIN_DIR = ROOT / "data" / "train"
VAL_DIR = ROOT / "data" / "val"
TRAIN_LABEL = ROOT / "data" / "rec_gt_train.txt"
VAL_LABEL = ROOT / "data" / "rec_gt_val.txt"
REPORT_FILE = ROOT / "results" / "train_val_split_report.json"


def ipa_units(text):
    encoded = encode_for_model(text)
    return {
        char for char in encoded
        if char.isdigit() or char in "pmftnlȵɕɸkxŋszʃʰiyᴀɛuɑəɤɿɪoe"
        or "\ue000" <= char <= "\ue008"
    }


def greedy_cover(items, target_units, limit):
    selected = set()
    uncovered = set(target_units)
    while uncovered and len(selected) < limit:
        best = max(
            (index for index in range(len(items)) if index not in selected),
            key=lambda index: (
                len(ipa_units(items[index]["corrected_text"]) & uncovered),
                -len(ipa_units(items[index]["corrected_text"])),
                -index,
            ),
            default=None,
        )
        if best is None:
            break
        gained = ipa_units(items[best]["corrected_text"]) & uncovered
        if not gained:
            break
        selected.add(best)
        uncovered -= gained
    return selected, uncovered


def write_split(items, output_dir, label_file):
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)
    lines = []
    for index, item in enumerate(items):
        source = Path(item["crop_path"])
        name = f"img_{index:06d}.png"
        shutil.copy2(source, output_dir / name)
        lines.append(f'{name}\t{encode_for_model(item["corrected_text"])}')
    label_file.write_text("\n".join(lines), encoding="utf-8")


def prepare_data(val_ratio=0.1):
    items = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    verified = [
        item for item in items
        if item.get("verified") and item.get("corrected_text")
    ]
    invalid = [item for item in verified if audit_item(item)]
    clean = [item for item in verified if not audit_item(item)]
    clean.sort(key=lambda item: (int(item.get("page", 0)), str(item.get("crop_path", ""))))
    if len(clean) < 2:
        raise SystemExit("没有足够的合法已校对数据用于划分")

    all_units = set().union(*(ipa_units(item["corrected_text"]) for item in clean))
    val_target = max(1, round(len(clean) * val_ratio))
    val_indices, val_missing = greedy_cover(clean, all_units, val_target)
    for index in range(len(clean)):
        if len(val_indices) >= val_target:
            break
        val_indices.add(index)

    train_indices = set(range(len(clean))) - val_indices
    train_units = set().union(*(ipa_units(clean[index]["corrected_text"]) for index in train_indices))
    train_missing = all_units - train_units
    # Move validation samples back only when needed to give training full coverage.
    for unit in sorted(train_missing):
        candidates = [
            index for index in val_indices
            if unit in ipa_units(clean[index]["corrected_text"])
        ]
        if candidates:
            chosen = candidates[0]
            val_indices.remove(chosen)
            train_indices.add(chosen)

    train = [clean[index] for index in sorted(train_indices)]
    val = [clean[index] for index in sorted(val_indices)]
    write_split(train, TRAIN_DIR, TRAIN_LABEL)
    write_split(val, VAL_DIR, VAL_LABEL)

    train_units = set().union(*(ipa_units(item["corrected_text"]) for item in train))
    val_units = set().union(*(ipa_units(item["corrected_text"]) for item in val))
    frequencies = Counter(
        unit for item in clean for unit in ipa_units(item["corrected_text"])
    )
    report = {
        "verified": len(verified),
        "excluded_invalid": len(invalid),
        "clean": len(clean),
        "train_samples": len(train),
        "val_samples": len(val),
        "all_ipa_units": sorted(all_units),
        "train_missing_units": sorted(all_units - train_units),
        "val_missing_units": sorted(all_units - val_units),
        "unit_sample_frequency": dict(sorted(frequencies.items())),
        "invalid_crop_paths": [item["crop_path"] for item in invalid],
    }
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    prepare_data(float(sys.argv[1]) if len(sys.argv) > 1 else 0.1)
