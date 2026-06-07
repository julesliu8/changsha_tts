"""Fix bare ts before a tone digit to the syllabic final tsɿ.

This audits both the live review JSON and the already generated model labels.
Unlike the general auto-correction script, confirmed review text is included.
"""

import json
import re
import sys
from pathlib import Path


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
LABEL_FILES = [
    ROOT / "data" / "rec_gt_train.txt",
    ROOT / "data" / "rec_gt_val.txt",
]
BARE_TS_RE = re.compile(r"ts(?=[0-9])")


def fix_text(text):
    return BARE_TS_RE.sub("tsɿ", text or "")


def fix_results():
    items = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    changes = []

    for index, item in enumerate(items):
        fields = ["text"]
        if item.get("verified"):
            fields.append("corrected_text")

        for field in fields:
            original = item.get(field)
            corrected = fix_text(original)
            if original and corrected != original:
                item[field] = corrected
                changes.append((index, item.get("page"), field, original, corrected))

    RESULTS_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return changes


def fix_label_file(path):
    if not path.exists():
        return []

    changes = []
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        corrected = BARE_TS_RE.sub("ts殻", line)
        if corrected != line:
            changes.append((index + 1, line, corrected))
            lines[index] = corrected

    path.write_text("\n".join(lines), encoding="utf-8")
    return changes


def main():
    sys.stdout.reconfigure(encoding="utf-8")

    result_changes = fix_results()
    print(f"Review JSON fixed: {len(result_changes)} field(s)")
    verified_changes = sum(
        field == "corrected_text" for _, _, field, _, _ in result_changes
    )
    print(f"Confirmed corrected_text fixed: {verified_changes}")

    for path in LABEL_FILES:
        changes = fix_label_file(path)
        print(f"{path.name} fixed: {len(changes)} line(s)")
        for line_number, original, corrected in changes:
            print(f"  line {line_number}: {original!r} -> {corrected!r}")

    remaining_results = sum(
        bool(BARE_TS_RE.search(value))
        for item in json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
        for value in (item.get("text", ""), item.get("corrected_text", ""))
        if value
    )
    remaining_labels = sum(
        len(BARE_TS_RE.findall(path.read_text(encoding="utf-8")))
        for path in LABEL_FILES
        if path.exists()
    )
    print(f"Remaining review JSON matches: {remaining_results}")
    print(f"Remaining label matches: {remaining_labels}")


if __name__ == "__main__":
    main()
