"""Merge decoded model predictions into the review file for a page range."""

import json
import re
import sys
from pathlib import Path

from model_text_codec import decode_from_model


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
PREDICTIONS_DIR = ROOT / "results" / "model_predictions"
PAGE_RE = re.compile(r"page_(\d+)")


def load_predictions(start_page, end_page):
    predictions = []
    for page in range(start_page, end_page + 1):
        path = PREDICTIONS_DIR / f"page_{page:04d}.txt"
        for line in path.read_text(encoding="utf-8").splitlines():
            image_path, encoded_text, confidence = line.rsplit("\t", 2)
            predictions.append({
                "page": page,
                "crop_path": str((ROOT / image_path).resolve()) if not Path(image_path).is_absolute() else image_path,
                "text": decode_from_model(encoded_text),
                "confidence": float(confidence),
                "verified": False,
                "skipped": False,
                "corrected_text": None,
                "prediction_source": "nasal-unit-finetuned-model",
            })
    return predictions


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    start_page = int(sys.argv[1]) if len(sys.argv) > 1 else 11
    end_page = int(sys.argv[2]) if len(sys.argv) > 2 else 15

    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        existing = json.load(f)
    preserved = [
        item for item in existing
        if not start_page <= item.get("page", 0) <= end_page
    ]
    predictions = load_predictions(start_page, end_page)
    merged = preserved + predictions
    merged.sort(key=lambda item: (item.get("page", 0), item.get("crop_path", "")))

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    print(f"Preserved {len(preserved)} existing item(s).")
    print(f"Merged {len(predictions)} model prediction(s) for pages {start_page}-{end_page}.")
    print(f"Review file now contains {len(merged)} item(s).")


if __name__ == "__main__":
    main()
