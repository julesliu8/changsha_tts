"""Build a phonology inventory and character-reading lexicon from verified labels."""

import collections
import json
import re
import sys
from pathlib import Path


RESULTS_FILE = Path("results/initial_ocr_results.json")
OUTPUT_FILE = Path("results/book_phonology.json")
CJK_RE = re.compile(r"[\u3400-\u9fff\U00020000-\U0003134f]")
TONE_RE = re.compile(r"([0-5]+)$")
INITIALS = (
    "tɕʰ", "tʃʰ", "tsʰ", "pʰ", "tʰ", "kʰ",
    "p", "m", "f", "t", "n", "l", "ȵ", "ɕ", "ɸ",
    "k", "x", "ŋ", "s", "z", "ʃ",
)


def extract_ipa_tokens(text, headword):
    if not text or not headword or not text.startswith(headword):
        return []
    rest = text[len(headword):].lstrip()
    next_cjk = CJK_RE.search(rest)
    ipa = rest[:next_cjk.start()].strip() if next_cjk else rest.strip()
    return [token for token in ipa.split() if TONE_RE.search(token)]


def split_syllable(token):
    tone_match = TONE_RE.search(token)
    tone = tone_match.group(1)
    base = token[:tone_match.start()]
    initial = next((value for value in INITIALS if base.startswith(value)), "")
    return initial, base[len(initial):], tone


def sorted_counts(counter):
    return dict(sorted(counter.items(), key=lambda item: (-item[1], item[0])))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        items = json.load(f)

    initials = collections.Counter()
    finals = collections.Counter()
    tones = collections.Counter()
    syllables = collections.Counter()
    char_readings = collections.defaultdict(collections.Counter)
    aligned_entries = 0

    for item in items:
        if not item.get("verified") or not item.get("corrected_text"):
            continue
        headword = item.get("headword", "")
        tokens = extract_ipa_tokens(item["corrected_text"], headword)
        for token in tokens:
            initial, final, tone = split_syllable(token)
            initials[initial or "∅"] += 1
            finals[final] += 1
            tones[tone] += 1
            syllables[token] += 1
        if len(tokens) == len(headword):
            aligned_entries += 1
            for char, token in zip(headword, tokens):
                char_readings[char][token] += 1

    output = {
        "source": "verified book labels",
        "verified_items": sum(bool(item.get("verified")) for item in items),
        "aligned_entries": aligned_entries,
        "initials": sorted_counts(initials),
        "finals": sorted_counts(finals),
        "tones": sorted_counts(tones),
        "syllables": sorted_counts(syllables),
        "character_readings": {
            char: sorted_counts(readings)
            for char, readings in sorted(char_readings.items())
        },
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Learned from {output['verified_items']} verified items.")
    print(f"Strictly aligned entries: {aligned_entries}")
    print(f"Initials ({len(initials)}): {' '.join(initials)}")
    print(f"Finals ({len(finals)}): {' '.join(finals)}")
    print(f"Tones: {dict(tones)}")
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
