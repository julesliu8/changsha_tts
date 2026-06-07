"""Apply book-system initial mergers to existing review labels."""

import json
import re
import sys
from pathlib import Path


RESULTS_FILE = Path("results/initial_ocr_results.json")
TOKEN_RE = re.compile(r"[A-Za-zᴀɛɤɑəɿɪȵɕŋʂʐʰ̃]+[0-9]*")


def merge_initials(token):
    retroflex_mergers = (
        ("tʂʰ", "tsʰ"),
        ("tʂ", "ts"),
        ("ʂ", "s"),
        ("ʐ", "z"),
    )
    for old, new in retroflex_mergers:
        if token.startswith(old):
            token = new + token[len(old):]
            break

    palatal_mergers = (
        ("tsʰ", "tɕʰ"),
        ("ts", "tɕ"),
        ("s", "ɕ"),
    )
    for old, new in palatal_mergers:
        if token.startswith(old) and token[len(old):].startswith(("i", "y")):
            token = new + token[len(old):]
            break

    return token


def correct_text(text):
    return TOKEN_RE.sub(lambda match: merge_initials(match.group(0)), text or "")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        items = json.load(f)

    changes = []
    for index, item in enumerate(items):
        field = "corrected_text" if item.get("corrected_text") else "text"
        original = item.get(field, "")
        corrected = correct_text(original)
        if corrected != original:
            item[field] = corrected
            changes.append((index, item.get("verified", False), original, corrected))

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    print(f"Applied initial mergers to {len(changes)} item(s).")
    for index, verified, original, corrected in changes:
        print(f"[{index}] verified={verified}: {original!r} -> {corrected!r}")


if __name__ == "__main__":
    main()
