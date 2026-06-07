"""Preserve the pretrained dictionary and assign unused donor characters."""

import json
import sys
from pathlib import Path

from model_text_codec import (
    MODEL_CHAR_MAP_FILE,
    MODEL_TO_NASAL,
    encode_nasal_units,
    load_model_char_map,
)


BASE_DICT = Path("data/dict/ppocr_keys_v1.txt")
OUTPUT_DICT = Path("data/dict/changsha_dict.txt")
RESULTS_FILE = Path("results/initial_ocr_results.json")


def build_dict():
    sys.stdout.reconfigure(encoding="utf-8")
    base_chars = BASE_DICT.read_text(encoding="utf-8").splitlines()
    base_set = set(base_chars)
    base_set.add(" ")  # Added by PaddleOCR when use_space_char is enabled.

    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        results = json.load(f)
    labels = [
        encode_nasal_units(item["corrected_text"])
        for item in results
        if item.get("verified") and item.get("corrected_text")
    ]
    used_chars = set("".join(labels))
    # Reserve every canonical nasal unit even before it appears in labels.
    unsupported = sorted((used_chars | set(MODEL_TO_NASAL)) - base_set)

    # Preserve existing assignments so a trained checkpoint remains decodable.
    existing_map = load_model_char_map()
    model_char_map = {
        source: donor
        for source, donor in existing_map.items()
        if source in unsupported and donor not in used_chars
    }

    # Prefer obscure tail characters that never occur in current labels or mappings.
    assigned_donors = set(model_char_map.values())
    donors = [
        char for char in reversed(base_chars)
        if char
        and not char.isspace()
        and char not in used_chars
        and char not in assigned_donors
    ]
    unmapped = [char for char in unsupported if char not in model_char_map]
    if len(donors) < len(unmapped):
        raise RuntimeError("Not enough unused pretrained dictionary characters")

    model_char_map.update(zip(unmapped, donors))
    MODEL_CHAR_MAP_FILE.write_text(
        json.dumps(model_char_map, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Keep the exact pretrained dictionary order and size so its output head loads.
    OUTPUT_DICT.write_text(BASE_DICT.read_text(encoding="utf-8"), encoding="utf-8")

    print(f"Preserved pretrained dictionary: {len(base_chars)} characters")
    print(f"Assigned donor characters: {len(model_char_map)}")
    for source, donor in model_char_map.items():
        print(f"  {source!r} -> {donor!r}")
    print(f"Dictionary: {OUTPUT_DICT}")
    print(f"Codec map: {MODEL_CHAR_MAP_FILE}")


if __name__ == "__main__":
    build_dict()
