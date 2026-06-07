"""
Fetch zi.tools Changsha readings as review candidates.

The book image remains the source of truth. zi.tools readings are converted
only by mappings supported by repeated verified book labels.
"""

import itertools
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

import requests


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
CACHE_FILE = ROOT / "results" / "zitools_changsha_cache.json"
PROXY = "http://127.0.0.1:7897"
API_BASE = "https://zi.tools/api/yin/search/zi:"
HEADWORD_RE = re.compile(r"^[①②③④⑤⑥⑦⑧⑨⑩\s]*([\u3400-\u9fff\U00020000-\U0003134f]+)")

BOOK_SYLLABLE_MAPPINGS = {
    "tʰiẽ": "tʰiɪ̃",
    "ȵiẽ": "ȵiɪ̃",
    "tsiẽ": "tɕiɪ̃",
    "tiẽ": "tiɪ̃",
    "siẽ": "ɕiɪ̃",
    "tsin": "tɕin",
    "tsʰin": "tɕʰin",
    "sin": "ɕin",
    "sie": "ɕiɛ",
    "ʂʅ": "sɿ",
    "xoŋ": "xən",
    "ua": "uᴀ",
    "iau": "iɑu",
}

BOOK_TONE_MAPPINGS = {
    "41": "42",
    "55": "45",
    "11": "31",
}

INITIALS = (
    "tɕʰ", "tʃʰ", "tsʰ", "tʂʰ", "ʈʂʰ", "pʰ", "tʰ", "kʰ",
    "tɕ", "tʃ", "ts", "tʂ", "ʈʂ",
    "p", "m", "f", "t", "n", "l", "ȵ", "ɕ", "ɸ",
    "k", "x", "ŋ", "s", "z", "ʃ", "ʂ", "ʐ", "ʑ",
)
NASAL_VOWELS = "ɪaeɛəɤoɑᴀuy"


def map_vowel_positions(syllable):
    """Apply the user-defined positional vowel rules to one syllable."""
    initial = next((value for value in INITIALS if syllable.startswith(value)), "")
    final = syllable[len(initial):]

    # Use decomposed nasalization consistently in book candidates.
    final = final.replace("ã", "ã")

    final = re.sub(r"a(?=u)", "ɑ", final)
    final = re.sub(r"a(?=n)", "ã", final)
    if final == "a":
        final = "ᴀ"
    else:
        final = re.sub(r"(?<=[iu])a(?!̃)", "ᴀ", final)

    if final == "ə":
        final = "ɤ"
    if final not in {"yei", "yẽ"}:
        final = re.sub(r"(?<=[iy])e", "ɛ", final)

    if final != "o":
        final = "".join(
            "ə"
            if (
                char == "o"
                and (index + 1 >= len(final) or final[index + 1] != "̃")
                and (index == 0 or final[index - 1] not in "iu")
            )
            else char
            for index, char in enumerate(final)
        )

    return initial + final


def merge_initials(syllable):
    """Apply the book's merged Jian-Tuan and flat/retroflex initials."""
    retroflex_mergers = (
        ("tʂʰ", "tsʰ"),
        ("tʂ", "ts"),
        ("ʂ", "s"),
        ("ʐ", "z"),
    )
    for old, new in retroflex_mergers:
        if syllable.startswith(old):
            syllable = new + syllable[len(old):]
            break

    palatal_mergers = (
        ("tsʰ", "tɕʰ"),
        ("ts", "tɕ"),
        ("s", "ɕ"),
    )
    for old, new in palatal_mergers:
        if syllable.startswith(old) and syllable[len(old):].startswith(("i", "y")):
            syllable = new + syllable[len(old):]
            break

    return syllable


def map_book_syllable(syllable):
    syllable = BOOK_SYLLABLE_MAPPINGS.get(syllable, syllable)
    syllable = merge_initials(syllable)
    syllable = map_vowel_positions(syllable)
    initial = next((value for value in INITIALS if syllable.startswith(value)), "")
    final = syllable[len(initial):]
    # New Changsha book system: an i followed by a nasalized vowel is iɪ̃.
    # Keep iãn/other n-final rhymes distinct.
    if "n" not in final and re.fullmatch(rf"i[{NASAL_VOWELS}]?̃", final):
        final = "iɪ̃"
    return initial + final


def extract_headword(text):
    match = HEADWORD_RE.match(text or "")
    return match.group(1) if match else ""


def load_json(path, default):
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def fetch_character(session, char):
    url = f"{API_BASE}{quote(char)}/changsha"
    response = session.get(
        url,
        proxies={"http": PROXY, "https": PROXY},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    tone_entries = data.get("entries", {}).get("changsha", {}).get("ton", {})

    readings = []
    for row in data.get("rows", {}).values():
        syllable = row.get("syl", "")
        tone_name = row.get("ton", "")
        tone = tone_entries.get(tone_name, {}).get("ipa", "")
        reading = syllable + tone
        mapped_syllable = map_book_syllable(syllable)
        mapped_tone = BOOK_TONE_MAPPINGS.get(tone, tone)
        mapped_reading = mapped_syllable + mapped_tone
        value = {
            "reading": reading,
            "book_candidate": mapped_reading,
            "source_char": row.get("zi", char),
            "tone_name": tone_name,
            "mapped": mapped_reading != reading,
        }
        if value not in readings:
            readings.append(value)

    return readings


def remap_cached_readings(cache):
    for readings in cache.values():
        for value in readings:
            reading = value.get("reading", "")
            match = re.match(r"^(.*?)([0-9]+)$", reading)
            syllable = match.group(1) if match else reading
            tone = match.group(2) if match else ""
            mapped_syllable = map_book_syllable(syllable)
            mapped_tone = BOOK_TONE_MAPPINGS.get(tone, tone)
            mapped_reading = mapped_syllable + mapped_tone
            value["book_candidate"] = mapped_reading
            value["mapped"] = mapped_reading != reading


def zero_tone_for_zi(char, reading):
    if char != "子":
        return reading
    return re.sub(r"[0-9]+$", "0", reading)


def word_candidates(headword, per_char, limit=32):
    choices = []
    for char in headword:
        readings = per_char.get(char, [])
        values = []
        for reading in readings:
            candidate = zero_tone_for_zi(char, reading["book_candidate"])
            if candidate not in values:
                values.append(candidate)
        if not values:
            return []
        choices.append(values)

    return [
        f"{headword} {' '.join(combo)}"
        for combo in itertools.islice(itertools.product(*choices), limit)
    ]


def main():
    cache_only = "--cache-only" in sys.argv
    items = load_json(RESULTS_FILE, [])
    cache = load_json(CACHE_FILE, {})
    remap_cached_readings(cache)
    session = requests.Session()
    session.headers["User-Agent"] = "changsha-tts-review-helper/1.0"

    headwords = []
    for item in items:
        text = item.get("corrected_text") or item.get("text") or ""
        headword = extract_headword(text)
        item["headword"] = headword
        if headword:
            headwords.append(headword)

    chars = sorted(set("".join(headwords)))
    fetched = 0
    for index, char in enumerate(chars, 1):
        if char not in cache:
            if cache_only:
                continue
            cache[char] = fetch_character(session, char)
            fetched += 1
            print(f"[{index}/{len(chars)}] {char}: {len(cache[char])} reading(s)")
            time.sleep(0.12)

    save_json(CACHE_FILE, cache)

    for item in items:
        headword = item.get("headword", "")
        per_char = {char: cache.get(char, []) for char in headword}
        item["zitools_char_candidates"] = per_char
        item["zitools_word_candidates"] = word_candidates(headword, per_char)
        item["zitools_status"] = (
            "missing"
            if any(not per_char.get(char) for char in headword)
            else "multiple"
            if any(len(per_char.get(char, [])) > 1 for char in headword)
            else "single"
        )

    save_json(RESULTS_FILE, items)
    missing = sum(1 for char in chars if char not in cache)
    print(
        f"Updated {len(items)} review items; fetched {fetched} new character(s); "
        f"{missing} character(s) missing."
    )


if __name__ == "__main__":
    main()
