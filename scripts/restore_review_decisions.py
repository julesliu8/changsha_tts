"""Restore verified/skipped flags from a saved review decision snapshot."""

import json
from pathlib import Path


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
DECISIONS_FILE = ROOT / "results" / "review_decisions.json"


def main():
    items = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    decisions = json.loads(DECISIONS_FILE.read_text(encoding="utf-8"))
    if isinstance(decisions, list):
        decisions = {str(item["crop_path"]).lower(): item for item in decisions}

    restored = 0
    for item in items:
        decision = decisions.get(str(item.get("crop_path", "")).lower())
        if not decision:
            continue
        for field in ("verified", "skipped", "corrected_text"):
            if field in decision:
                item[field] = decision[field]
        restored += 1

    RESULTS_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Restored {restored} review decision(s).")


if __name__ == "__main__":
    main()
