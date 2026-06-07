"""Verify that every nasal vowel unit maps to one unique model character."""

import re
import sys
from collections import Counter
from pathlib import Path

from model_text_codec import MODEL_TO_NASAL, encode_nasal_units, load_model_char_map


ROOT = Path("e:/changsha_tts")
LABEL_FILES = [
    ROOT / "data" / "rec_gt_train.txt",
    ROOT / "data" / "rec_gt_val.txt",
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    model_map = load_model_char_map()
    donors = [model_map.get(codepoint) for codepoint in MODEL_TO_NASAL]
    missing = [
        nasal for codepoint, nasal in MODEL_TO_NASAL.items()
        if codepoint not in model_map
    ]
    duplicate_donors = [
        donor for donor, count in Counter(donors).items()
        if donor is not None and count > 1
    ]

    raw_nasal_marks = 0
    raw_aliases = 0
    for path in LABEL_FILES:
        text = path.read_text(encoding="utf-8")
        raw_nasal_marks += text.count("\u0303")
        raw_aliases += len(re.findall(r"[ãõẽĩũỹ]", text))

    print(f"Canonical nasal units: {len(MODEL_TO_NASAL)}")
    for codepoint, nasal in MODEL_TO_NASAL.items():
        donor = model_map.get(codepoint)
        print(f"  {nasal} -> U+{ord(codepoint):04X} -> {donor or 'MISSING'}")
    print(f"Missing donor mappings: {missing}")
    print(f"Duplicate donor mappings: {duplicate_donors}")
    print(f"Raw combining nasal marks in model labels: {raw_nasal_marks}")
    print(f"Raw precomposed aliases in model labels: {raw_aliases}")

    if missing or duplicate_donors or raw_nasal_marks or raw_aliases:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
