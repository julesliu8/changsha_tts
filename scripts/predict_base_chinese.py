"""Run the original Chinese PaddleOCR recognizer without touching review data."""

import json
import sys
from pathlib import Path

from paddleocr import PaddleOCR


ROOT = Path("e:/changsha_tts")
CROPS_DIR = ROOT / "data" / "crops"
OUTPUT_FILE = ROOT / "results" / "base_chinese_predictions.json"
PADDLE_CACHE = Path("c:/Users/jim/.paddleocr/whl")
DET_MODEL_DIR = PADDLE_CACHE / "det/ch/ch_PP-OCRv4_det_infer"
REC_MODEL_DIR = PADDLE_CACHE / "rec/ch/ch_PP-OCRv4_rec_infer"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    start_page = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    end_page = int(sys.argv[2]) if len(sys.argv) > 2 else 20

    existing = {}
    if OUTPUT_FILE.exists():
        existing = {
            item["crop_path"].lower(): item
            for item in json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
        }

    print("Initializing original Chinese PaddleOCR recognizer...")
    ocr = PaddleOCR(
        use_angle_cls=False,
        lang="ch",
        show_log=False,
        det_model_dir=str(DET_MODEL_DIR),
        rec_model_dir=str(REC_MODEL_DIR),
    )

    updated = 0
    for page in range(start_page, end_page + 1):
        crop_files = sorted((CROPS_DIR / f"page_{page:04d}").glob("crop_*.png"))
        print(f"Page {page}: {len(crop_files)} crops")
        for crop_path in crop_files:
            result = ocr.ocr(str(crop_path), cls=False, det=False)
            text = ""
            confidence = 0.0
            if result and result[0]:
                text = result[0][0][0]
                confidence = float(result[0][0][1])

            normalized_path = str(crop_path.resolve())
            existing[normalized_path.lower()] = {
                "page": page,
                "crop_path": normalized_path,
                "text": text,
                "confidence": confidence,
                "prediction_source": "original-paddle-chinese",
            }
            updated += 1

    predictions = sorted(
        existing.values(), key=lambda item: (item["page"], item["crop_path"])
    )
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(
        json.dumps(predictions, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Saved {updated} new prediction(s); file contains {len(predictions)}.")


if __name__ == "__main__":
    main()
