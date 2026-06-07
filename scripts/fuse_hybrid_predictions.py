"""Fuse original Paddle Chinese text with fine-tuned IPA predictions."""

import json
import re
import sys
from pathlib import Path

from model_text_codec import decode_from_model


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
BASE_FILE = ROOT / "results" / "base_chinese_predictions.json"
FINE_DIR = ROOT / "results" / "model_predictions"
CJK = r"\u3400-\u9fff\U00020000-\U0003134f"
CJK_RE = re.compile(f"[{CJK}]")
LEADING_RE = re.compile(rf"^(\s*[①-⑳0-9.、（）()]*\s*[{CJK}]+)")
BARE_TS_RE = re.compile(r"ts(?=[0-9])")


def normalize_path(path):
    return str(Path(path).resolve()).lower()


def load_fine_predictions(start_page, end_page):
    predictions = {}
    for page in range(start_page, end_page + 1):
        path = FINE_DIR / f"page_{page:04d}.txt"
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            image_path, encoded_text, confidence = line.rsplit("\t", 2)
            predictions[normalize_path(ROOT / image_path)] = {
                "text": decode_from_model(encoded_text),
                "confidence": float(confidence),
            }
    return predictions


def split_entry(text):
    text = (text or "").strip()
    leading = LEADING_RE.match(text)
    if not leading:
        return "", "", ""

    headword = leading.group(1).strip()
    tail = text[leading.end():].strip()
    definition_start = CJK_RE.search(tail)
    if definition_start:
        ipa = tail[: definition_start.start()].strip()
        definition = tail[definition_start.start():].strip()
    else:
        ipa = tail
        definition = ""
    return headword, ipa, definition


def fuse_text(base_text, fine_text):
    base_headword, _, base_definition = split_entry(base_text)
    _, fine_ipa, _ = split_entry(fine_text)

    # A dictionary entry IPA field should contain at least one tone digit.
    if not base_headword or not fine_ipa or not re.search(r"[0-9]", fine_ipa):
        return base_text

    fine_ipa = BARE_TS_RE.sub("tsɿ", fine_ipa)
    parts = [base_headword, fine_ipa]
    if base_definition:
        parts.append(base_definition)
    return " ".join(part for part in parts if part)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    start_page = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    end_page = int(sys.argv[2]) if len(sys.argv) > 2 else 20

    items = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    base_predictions = {
        normalize_path(item["crop_path"]): item
        for item in json.loads(BASE_FILE.read_text(encoding="utf-8"))
    }
    fine_predictions = load_fine_predictions(start_page, end_page)

    existing_paths = {normalize_path(item["crop_path"]) for item in items}
    added = 0
    for key, base in base_predictions.items():
        page = base.get("page", 0)
        if start_page <= page <= end_page and key not in existing_paths:
            items.append({
                "page": page,
                "crop_path": base["crop_path"],
                "text": base["text"],
                "confidence": base["confidence"],
                "verified": False,
                "skipped": False,
                "corrected_text": None,
            })
            existing_paths.add(key)
            added += 1

    fused = 0
    base_only = 0
    preserved = 0
    missing = 0
    for item in items:
        page = item.get("page", 0)
        if not start_page <= page <= end_page:
            continue
        if item.get("verified") or item.get("skipped"):
            preserved += 1
            continue

        key = normalize_path(item["crop_path"])
        base = base_predictions.get(key)
        fine = fine_predictions.get(key)
        if not base:
            missing += 1
            continue

        new_text = base["text"]
        source = "original-paddle-chinese"
        if fine:
            new_text = fuse_text(base["text"], fine["text"])
            if new_text != base["text"]:
                source = "original-paddle-chinese+finetuned-ipa"
                fused += 1
            else:
                base_only += 1
            item["ipa_model_confidence"] = fine["confidence"]
        else:
            base_only += 1

        item["text"] = new_text
        item["confidence"] = base["confidence"]
        item["base_chinese_confidence"] = base["confidence"]
        item["prediction_source"] = source

    RESULTS_FILE.write_text(
        json.dumps(
            sorted(items, key=lambda item: (item.get("page", 0), item.get("crop_path", ""))),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Added new review entries: {added}")
    print(f"Fused entries: {fused}")
    print(f"Base-only entries: {base_only}")
    print(f"Preserved confirmed/skipped entries: {preserved}")
    print(f"Missing base predictions: {missing}")


if __name__ == "__main__":
    main()
