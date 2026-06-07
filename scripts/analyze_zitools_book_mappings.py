"""Compare verified book labels with unambiguous zi.tools readings."""

import collections
import json
import re
from pathlib import Path


RESULTS_FILE = Path("results/initial_ocr_results.json")
CJK_RE = re.compile(r"[\u3400-\u9fff\U00020000-\U0003134f]")
TONE_RE = re.compile(r"([0-9]+|[°'\"“”]+)$")


def extract_book_tokens(text, headword):
    rest = text[len(headword):].lstrip()
    end = next((i for i, char in enumerate(rest) if CJK_RE.match(char)), len(rest))
    ipa = rest[:end].strip()
    if not ipa:
        return []
    # The OCR often uses apostrophes/quotes as separators or tone marks.
    ipa = re.sub(r"[/'\"“”]+", " ", ipa)
    return [token for token in ipa.split() if token]


def strip_tone(token):
    return TONE_RE.sub("", token)


def main():
    items = json.load(open(RESULTS_FILE, encoding="utf-8"))
    pairs = collections.Counter()
    examples = collections.defaultdict(list)
    accepted = 0

    for item in items:
        if not item.get("verified") or not item.get("corrected_text"):
            continue
        headword = item.get("headword", "")
        if not headword:
            continue

        char_candidates = item.get("zitools_char_candidates", {})
        if any(len(char_candidates.get(char, [])) != 1 for char in headword):
            continue

        book_tokens = extract_book_tokens(item["corrected_text"], headword)
        if len(book_tokens) != len(headword):
            continue

        accepted += 1
        for char, book_token in zip(headword, book_tokens):
            old = char_candidates[char][0]["reading"]
            old_base = strip_tone(old)
            book_base = strip_tone(book_token)
            if old_base != book_base:
                pairs[(old_base, book_base)] += 1
                if len(examples[(old_base, book_base)]) < 5:
                    examples[(old_base, book_base)].append(
                        f"{headword}: {old} -> {book_token}"
                    )

    print(f"Strictly aligned verified entries: {accepted}")
    for pair, count in pairs.most_common():
        print(f"{count:3}  {pair[0]} -> {pair[1]}  | {'; '.join(examples[pair])}")


if __name__ == "__main__":
    main()
