"""Apply user-confirmed corrections to verified book labels."""

import json
from pathlib import Path


RESULTS_FILE = Path("results/initial_ocr_results.json")
FIXES = {
    "龙卷风": [("lon13", "lən13")],
    "亮瓦": [("lian2", "liãn2")],
}


def main():
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        items = json.load(f)

    changes = []
    for item in items:
        headword = item.get("headword", "")
        if not item.get("verified") or headword not in FIXES:
            continue
        original = item.get("corrected_text", "")
        corrected = original
        for old, new in FIXES[headword]:
            corrected = corrected.replace(old, new)
        if corrected != original:
            item["corrected_text"] = corrected
            changes.append((headword, original, corrected))

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    print(f"Applied {len(changes)} confirmed correction(s).")
    for headword, original, corrected in changes:
        print(f"{headword}: {original} -> {corrected}")


if __name__ == "__main__":
    main()
