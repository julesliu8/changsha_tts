"""Report verified labels that differ from the current positional vowel rules."""

import json
import re
import sys
from pathlib import Path

from fetch_zitools_candidates import map_vowel_positions


RESULTS_FILE = Path("results/initial_ocr_results.json")
REPORT_FILE = Path("results/verified_vowel_rule_conflicts.json")
CJK_RE = re.compile(r"[\u3400-\u9fff\U00020000-\U0003134f]")
TOKEN_RE = re.compile(r"^(.+?)([0-5]+)$")


def extract_ipa_tokens(text, headword):
    rest = text[len(headword):].lstrip()
    next_cjk = CJK_RE.search(rest)
    ipa = rest[:next_cjk.start()].strip() if next_cjk else rest.strip()
    return ipa.split()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        items = json.load(f)

    conflicts = []
    for index, item in enumerate(items):
        if not item.get("verified") or not item.get("corrected_text"):
            continue
        text = item["corrected_text"]
        headword = item.get("headword", "")
        if not headword or not text.startswith(headword):
            continue

        changes = []
        for token in extract_ipa_tokens(text, headword):
            mapped_parts = []
            changed = False
            for part in token.split("/"):
                match = TOKEN_RE.match(part)
                if not match:
                    mapped_parts.append(part)
                    continue
                base, tone = match.groups()
                mapped = map_vowel_positions(base) + tone
                mapped_parts.append(mapped)
                changed = changed or mapped != part
            if changed:
                changes.append({"original": token, "suggested": "/".join(mapped_parts)})

        if changes:
            conflicts.append({
                "index": index,
                "page": item.get("page"),
                "headword": headword,
                "corrected_text": text,
                "changes": changes,
                "crop_path": item.get("crop_path"),
            })

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(conflicts, f, ensure_ascii=False, indent=2)

    print(f"Verified items conflicting with vowel rules: {len(conflicts)}")
    for item in conflicts:
        changes = ", ".join(
            f"{change['original']} -> {change['suggested']}"
            for change in item["changes"]
        )
        print(f"[{item['index']}] page {item['page']} {item['headword']}: {changes}")
    print(f"Saved: {REPORT_FILE}")


if __name__ == "__main__":
    main()
