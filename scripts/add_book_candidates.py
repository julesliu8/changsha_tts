"""Add review candidates learned only from verified book labels."""

import itertools
import json
import re
from pathlib import Path


RESULTS_FILE = Path("results/initial_ocr_results.json")
PHONOLOGY_FILE = Path("results/book_phonology.json")
HEADWORD_RE = re.compile(r"^([\u3400-\u9fff\U00020000-\U0003134f]+)")


def main():
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        items = json.load(f)
    with open(PHONOLOGY_FILE, "r", encoding="utf-8") as f:
        phonology = json.load(f)

    lexicon = phonology["character_readings"]
    complete = 0
    for item in items:
        text = item.get("corrected_text") or item.get("text") or ""
        match = HEADWORD_RE.match(text)
        headword = match.group(1) if match else item.get("headword", "")
        item["headword"] = headword

        choices = [list(lexicon.get(char, {})) for char in headword]
        item["book_char_references"] = [
            {
                "char": char,
                "readings": list(lexicon.get(char, {})),
            }
            for char in headword
        ]
        if headword and all(choices):
            item["book_word_candidates"] = [
                f"{headword} {' '.join(readings)}"
                for readings in itertools.islice(itertools.product(*choices), 32)
            ]
            item["book_candidate_status"] = (
                "multiple" if any(len(values) > 1 for values in choices) else "single"
            )
            complete += 1
        else:
            item["book_word_candidates"] = []
            item["book_candidate_status"] = "partial" if any(choices) else "missing"

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"Added complete book candidates to {complete}/{len(items)} item(s).")


if __name__ == "__main__":
    main()
