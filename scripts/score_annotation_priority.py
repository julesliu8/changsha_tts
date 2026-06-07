"""Score unverified review items for targeted IPA annotation."""

import json
import re
import sys
from pathlib import Path


ROOT = Path("e:/changsha_tts")
TARGET_RANK = {char: rank for rank, (char, _) in enumerate(TARGET_PRIORITY, 1)}
TARGET_PRIORITY = (
    ("ɛ", 1100),
    ("ŋ", 1000),
    ("ɪ̃", 900),
    ("ɕ", 800),
    ("0", 700),
    ("5", 650),
    ("2", 600),
    ("m", 500),
    ("l", 400),
    ("k", 300),
    ("i", 200),
)
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
ANALYSIS_FILE = ROOT / "results" / "ipa_validation_analysis.json"
CJK = r"\u3400-\u9fff\U00020000-\U0003134f"
LEADING_RE = re.compile(rf"^\s*[①-⑳0-9.、（）()]*\s*[{CJK}]+")
CJK_RE = re.compile(f"[{CJK}]")
IPA_RUN_RE = re.compile(r"[A-Za-zᴀɛɤɑəɿɪȵɕŋɸʃʰ̃]+[0-5]*")
SYLLABLE_RE = re.compile(r"([A-Za-zᴀɛɤɑəɿɪȵɕŋɸʃʰ̃]+)([0-5]+)")

INITIALS = (
    "tɕʰ", "tʃʰ", "tsʰ", "pʰ", "tʰ", "kʰ",
    "tɕ", "tʃ", "ts", "p", "m", "f", "t", "n", "l", "ȵ",
    "ɕ", "ɸ", "k", "x", "ŋ", "s", "z", "ʃ",
)
SIMPLE_FINALS = {
    "i", "y", "ᴀ", "ɛ", "u", "o", "ɑ", "ə", "ɤ", "ɿ", "a", "e",
    "ɪ̃", "ã", "õ", "ẽ", "ɤ̃", "ɛ̃", "ĩ", "ũ", "ỹ",
}
COMPLEX_FINALS = {
    "iᴀ", "uᴀ", "iɛ", "yɛ", "uɤ", "io", "uo",
    "ai", "iai", "uai", "ei", "uei", "yei",
    "ɑu", "iɑu", "əu", "iəu",
    "iãn", "uãn", "uõ", "ən", "in", "uən", "yn",
    "yẽ", "iɪ̃", "ãn",
}
LEGAL_FINALS = SIMPLE_FINALS | COMPLEX_FINALS
LEGAL_TONES = {"0", "13", "24", "31", "33", "42", "45"}
NOISE_PATTERNS = (
    "扫描全能王", "扫描App", "人都在用的扫描", "人部在用的扫描",
    "第三章词汇", "第三章 词汇", "湖南长沙方言",
)


def ipa_field(text):
    leading = LEADING_RE.match(text or "")
    if not leading:
        return ""
    tail = text[leading.end():].strip()
    definition = CJK_RE.search(tail)
    return (tail[:definition.start()] if definition else tail).strip()


def syllables(text):
    return [
        {"core": match.group(1), "tone": match.group(2)}
        for match in SYLLABLE_RE.finditer(ipa_field(text))
    ]


def split_initial(core):
    initial = next((value for value in INITIALS if core.startswith(value)), "")
    return initial, core[len(initial):]


def weak_characters():
    analysis = json.loads(ANALYSIS_FILE.read_text(encoding="utf-8"))
    return {
        row["character"]: row["recall"]
        for row in analysis["characters"]
        if row["recall"] < 0.8
    }


def add_reason(reasons, code, label, weight):
    if not any(reason["code"] == code for reason in reasons):
        reasons.append({"code": code, "label": label, "weight": weight})


def learned_legal_finals(items):
    finals = set(LEGAL_FINALS)
    for item in items:
        if not item.get("verified") or not item.get("corrected_text"):
            continue
        for syllable in syllables(item["corrected_text"]):
            _, final = split_initial(syllable["core"])
            if final:
                finals.add(final)
    return finals


def score_item(item, weak, legal_finals, legal_tones):
    if item.get("verified") or item.get("skipped"):
        return 0, []

    text = item.get("text", "")
    compact = re.sub(r"\s+", "", text)
    if (
        any(pattern in compact for pattern in NOISE_PATTERNS)
        or re.fullmatch(r"[0-9①-⑳.、（）() ]+", text or "")
        or re.match(r"^\s*[一二三四五六七八九十]+[、.．]", text or "")
    ):
        return 0, []

    field = ipa_field(text)
    reasons = []
    predicted = syllables(text)
    candidates = [
        syllables(candidate)
        for candidate in item.get("zitools_word_candidates", [])
    ]
    candidates = [value for value in candidates if value]
    candidate_text = " ".join(item.get("zitools_word_candidates", []))

    targeted_hits = [
        (char, weight)
        for char, weight in TARGET_PRIORITY
        if char in field or char in candidate_text
    ]
    if targeted_hits:
        labels = "/".join(char for char, _ in targeted_hits)
        add_reason(
            reasons,
            "target-low-recall-character",
            f"重点低召回符号：{labels}",
            max(weight for _, weight in targeted_hits),
        )

    if field and not re.search(r"[0-5]", field):
        add_reason(reasons, "missing-all-tones", "IPA 中没有调号数字", 100)

    for run in IPA_RUN_RE.findall(field):
        if not re.search(r"[0-5]$", run):
            add_reason(reasons, "missing-tone", "疑似音节缺调号数字", 55)

    invalid_finals = []
    invalid_tones = []
    for syllable in predicted:
        _, final = split_initial(syllable["core"])
        if final not in legal_finals:
            invalid_finals.append(final or "∅")
        if syllable["tone"] not in legal_tones:
            invalid_tones.append(syllable["tone"])
    if invalid_finals:
        add_reason(
            reasons,
            "invalid-final",
            f"疑似非法韵母：{'/'.join(dict.fromkeys(invalid_finals))}",
            70 + min(20, len(invalid_finals) * 5),
        )
    if invalid_tones:
        add_reason(
            reasons,
            "invalid-tone",
            f"疑似调号数字粘连/缺失：{'/'.join(dict.fromkeys(invalid_tones))}",
            75,
        )

    if candidates:
        predicted_count = len(predicted)
        candidate_counts = [len(value) for value in candidates]
        if predicted_count < min(candidate_counts):
            add_reason(reasons, "missing-syllable", "比 zi 候选少音节/数字", 90)

        for position, value in enumerate(predicted):
            predicted_initial, _ = split_initial(value["core"])
            candidate_initials = []
            for candidate in candidates:
                if position < len(candidate):
                    initial, _ = split_initial(candidate[position]["core"])
                    candidate_initials.append(initial)
            if (
                not predicted_initial
                and candidate_initials
                and all(candidate_initials)
            ):
                add_reason(reasons, "missing-initial", "zi 候选提示可能缺声母", 75)
                break

        weak_hits = [
            (char, recall)
            for char, recall in weak.items()
            if char in candidate_text
        ]
        if weak_hits:
            labels = "/".join(
                f"{char}({recall:.0%})"
                for char, recall in sorted(weak_hits, key=lambda value: value[1])[:6]
            )
            add_reason(
                reasons,
                "weak-zi-character",
                f"zi 候选含弱字符：{labels}",
                35 + sum(max(0, 0.8 - recall) * 30 for _, recall in weak_hits),
            )

    score = round(sum(reason["weight"] for reason in reasons), 2)
    reasons.sort(key=lambda reason: -reason["weight"])
    return score, reasons


def target_rank(item):
    if item.get("verified") or item.get("skipped"):
        return 999
    searchable = " ".join(
        [ipa_field(item.get("text", ""))]
        + item.get("zitools_word_candidates", [])
    )
    return min(
        (rank for char, rank in TARGET_RANK.items() if char in searchable),
        default=999,
    )


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    items = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    weak = weak_characters()
    legal_finals = learned_legal_finals(items)
    legal_tones = LEGAL_TONES
    priority = 0
    for item in items:
        score, reasons = score_item(item, weak, legal_finals, legal_tones)
        item["priority_score"] = score
        item["priority_rank"] = target_rank(item)
        item["priority_reasons"] = reasons
        item["needs_priority_annotation"] = score > 0
        priority += score > 0

    RESULTS_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Scored {len(items)} item(s); {priority} need priority annotation.")
    print(f"Weak validation characters: {', '.join(weak)}")
    print(f"Legal finals learned from confirmed labels: {len(legal_finals)}")
    print(f"Legal tones learned from confirmed labels: {', '.join(sorted(legal_tones))}")


if __name__ == "__main__":
    main()
