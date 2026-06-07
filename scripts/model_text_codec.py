"""Encode multi-codepoint nasal vowels as single model-internal characters."""

import json
from pathlib import Path


MODEL_CHAR_MAP_FILE = Path("results/model_char_map.json")

NASAL_TO_MODEL = {
    "ɪ̃": "\ue000",
    "ã": "\ue001",
    "ã": "\ue001",
    "õ": "\ue002",
    "õ": "\ue002",
    "ẽ": "\ue003",
    "ẽ": "\ue003",
    "ɤ̃": "\ue004",
    "ɛ̃": "\ue005",
    "ĩ": "\ue006",
    "ĩ": "\ue006",
    "ũ": "\ue007",
    "ũ": "\ue007",
    "ỹ": "\ue008",
    "ỹ": "\ue008",
}

MODEL_TO_NASAL = {
    "\ue000": "ɪ̃",
    "\ue001": "ã",
    "\ue002": "õ",
    "\ue003": "ẽ",
    "\ue004": "ɤ̃",
    "\ue005": "ɛ̃",
    "\ue006": "ĩ",
    "\ue007": "ũ",
    "\ue008": "ỹ",
}


def encode_nasal_units(text):
    for nasal, codepoint in sorted(
        NASAL_TO_MODEL.items(), key=lambda item: len(item[0]), reverse=True
    ):
        text = text.replace(nasal, codepoint)
    return text


def decode_nasal_units(text):
    for codepoint, nasal in MODEL_TO_NASAL.items():
        text = text.replace(codepoint, nasal)
    return text


def load_model_char_map():
    if not MODEL_CHAR_MAP_FILE.exists():
        return {}
    return json.loads(MODEL_CHAR_MAP_FILE.read_text(encoding="utf-8"))


def encode_for_model(text):
    text = encode_nasal_units(text)
    for source, donor in load_model_char_map().items():
        text = text.replace(source, donor)
    return text


def decode_from_model(text):
    for source, donor in load_model_char_map().items():
        text = text.replace(donor, source)
    return decode_nasal_units(text)
