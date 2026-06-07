"""Fix digit-one/lowercase-L confusions in verified IPA fields."""

import json
import re
import sys
from pathlib import Path


RESULTS_FILE = Path("results/initial_ocr_results.json")
CJK_RE = re.compile(r"[\u3400-\u9fff\U00020000-\U0003134f]")
TOKEN_RE = re.compile(r"\S+")
IPA_LETTER_RE = r"A-Za-zᴀɛɤɑəɿɪȵɕŋʂʐʰ̃"


def fix_token(token):
    # A syllable-initial digit 1 is OCR for the initial /l/.
    token = re.sub(r"^1(?=[A-Za-zᴀɛɤɑəɿɪȵɕŋʂʐʰ̃])", "l", token)
    # Lowercase l immediately before tone digits is OCR for digit 1.
    token = re.sub(r"l(?=[0-5])", "1", token)
    # The same confusion can occur as the second digit: 3l -> 31.
    token = re.sub(r"(?<=[0-5])l(?=$|[0-5ptkmfnȵɕɸkxŋszʃ])", "1", token)
    # A tone digit always ends a syllable; restore omitted spaces before the next IPA syllable.
    return re.sub(rf"(?<=[0-5])(?=[{IPA_LETTER_RE}])", " ", token)


def fix_verified_text(text, headword):
    if not text or not headword or not text.startswith(headword):
        return text

    start = len(headword)
    suffix = text[start:]
    next_cjk = CJK_RE.search(suffix)
    ipa_end = start + next_cjk.start() if next_cjk else len(text)
    ipa = text[start:ipa_end]
    fixed_ipa = TOKEN_RE.sub(lambda match: fix_token(match.group(0)), ipa)
    return text[:start] + fixed_ipa + text[ipa_end:]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        items = json.load(f)

    changes = []
    for index, item in enumerate(items):
        if not item.get("verified") or not item.get("corrected_text"):
            continue
        original = item["corrected_text"]
        corrected = fix_verified_text(original, item.get("headword", ""))
        if corrected != original:
            item["corrected_text"] = corrected
            changes.append((index, original, corrected))

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    print(f"Fixed {len(changes)} verified item(s).")
    for index, original, corrected in changes:
        print(f"[{index}] {original!r} -> {corrected!r}")


if __name__ == "__main__":
    main()
