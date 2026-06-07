"""
Auto-correct common OCR mistakes in Changsha IPA finals.

The script updates unverified OCR candidates in results/initial_ocr_results.json.
Verified corrected_text values are left untouched.
"""

import json
import re
import sys
from pathlib import Path


RESULTS_FILE = Path("results/initial_ocr_results.json")

LEGAL_FINALS = {
    "iᴀ", "uᴀ", "iɛ", "yɛ", "uɤ", "io", "uo",
    "ai", "iai", "uai", "ei", "uei", "yei",
    "ɑu", "iɑu", "əu", "iəu",
    "iãn", "uãn", "uõ",
    "ən", "in", "uən", "yn",
    "õ", "ɤ̃", "iɪ̃", "yẽ", "ɛ", "ãn",
}

# Ordered longest first so ian/uan/iau are fixed before shorter suffixes.
FINAL_FIXES = [
    ("ian", "iãn"),
    ("uan", "uãn"),
    ("iau", "iɑu"),
    ("uo", "uõ"),
    ("ia", "iᴀ"),
    ("ua", "uᴀ"),
    ("ie", "iɛ"),
    ("ye", "yɛ"),
    ("ir", "iɪ̃"),
    ("it", "iɪ̃"),
    ("au", "ɑu"),
    ("an", "ãn"),
]

TOKEN_RE = re.compile(r"[A-Za-zᴀɛɤɑəɿɪȵɕŋʂʰ̃]+[0-9]*")


def split_tone(token):
    match = re.search(r"[0-9]+$", token)
    if not match:
        return core + tone, ""
    return core + tone[: match.start()], match.group(0)


def fix_final_in_token(token):
    core, tone = split_tone(token)

    # Common OCR substitutions in the book's IPA fields.
    core = core.replace("h", "ʰ").replace("c", "ɕ").replace("A", "ᴀ")
    core = re.sub(r"n(?=[iy])", "ȵ", core)
    if tone and core.endswith("ts"):
        core += "ɿ"

    # ir/it may occur before a syllable-final l or another IPA segment.
    core = core.replace("ir", "iɪ̃").replace("it", "iɪ̃")

    # User-requested special case: uo can be a missing nasal mark for uõ.
    if core.endswith("uo"):
        return core[:-2] + "uõ" + tone

    # Do not disturb finals that are already legal.
    if any(core.endswith(final) for final in LEGAL_FINALS):
        return token

    for wrong, right in FINAL_FIXES:
        if core.endswith(wrong):
            return core[: -len(wrong)] + right + tone

    return token


def correct_text(text):
    if not text:
        return text

    return TOKEN_RE.sub(lambda match: fix_final_in_token(match.group(0)), text)


def run_auto_correct():
    sys.stdout.reconfigure(encoding="utf-8")

    if not RESULTS_FILE.exists():
        print(f"Missing results file: {RESULTS_FILE}")
        return 1

    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        items = json.load(f)

    changes = []
    for index, item in enumerate(items):
        if item.get("verified"):
            continue

        original = item.get("text", "")
        corrected = correct_text(original)
        if corrected != original:
            item["text"] = corrected
            changes.append((index, item.get("page"), original, corrected))

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    print(f"Auto-corrected {len(changes)} unverified items.")
    for index, page, original, corrected in changes[:30]:
        print(f"[{index}] page {page}: {original!r} -> {corrected!r}")
    if len(changes) > 30:
        print(f"... {len(changes) - 30} more")

    return 0


if __name__ == "__main__":
    raise SystemExit(run_auto_correct())
