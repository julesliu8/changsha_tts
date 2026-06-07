"""Audit verified annotations for illegal IPA syllable structure."""

import csv
import json
import re
from collections import Counter
from pathlib import Path


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
REPORT_FILE = ROOT / "results" / "annotation_audit.json"
CSV_FILE = ROOT / "results" / "annotation_audit_issues.csv"

CJK = r"\u3400-\u9fff\U00020000-\U0003134f"
HEADWORD_RE = re.compile(rf"^\s*[①-⑳0-9.、（）()]*\s*[{CJK}]+")
CJK_RE = re.compile(f"[{CJK}]")
SYLLABLE_RE = re.compile(r"([A-Za-zᴀɛɤɑəɿɪȵɕŋɸʃʰ̃]+)([0-9]+)")
ALLOWED_SEPARATORS_RE = re.compile(r"[\s/]+")

INITIALS = (
    "tɕʰ", "tʃʰ", "tsʰ", "pʰ", "tʰ", "kʰ",
    "tɕ", "tʃ", "ts", "p", "m", "f", "t", "n", "l", "ȵ",
    "ɕ", "ɸ", "k", "x", "ŋ", "s", "z", "ʃ",
)
SIMPLE_FINALS = {
    "i", "y", "ᴀ", "ɛ", "u", "o", "ɑ", "ə", "ɤ", "ɿ",
    "ɪ̃", "ã", "õ", "ẽ", "ɤ̃", "ɛ̃", "ĩ", "ũ", "ỹ",
}
COMPLEX_FINALS = {
    "iᴀ", "uᴀ", "iɛ", "yɛ", "uɤ", "io", "uo",
    "ai", "iai", "uai", "ei", "uei", "yei",
    "ɑu", "iɑu", "əu", "iəu",
    "iãn", "uãn", "uõ", "ən", "in", "uən", "yn",
    "yẽ", "iɪ̃", "ãn",
    # Book-attested velar-nasal finals.
    "ɑŋ", "iɑŋ", "uɑŋ", "əŋ", "iəŋ", "uəŋ",
}
LEGAL_FINALS = SIMPLE_FINALS | COMPLEX_FINALS
LEGAL_TONES = {"0", "13", "24", "31", "33", "42", "45"}


def ipa_field(text):
    match = HEADWORD_RE.match(text or "")
    if not match:
        return ""
    tail = text[match.end():].strip()
    definition = CJK_RE.search(tail)
    return (tail[:definition.start()] if definition else tail).strip()


def split_initial(core):
    initial = next((value for value in INITIALS if core.startswith(value)), "")
    return initial, core[len(initial):]


def audit_item(item):
    text = item.get("corrected_text") or ""
    field = ipa_field(text)
    issues = []
    if not field:
        return [{"code": "missing-ipa", "value": "", "detail": "无法提取 IPA 字段"}]

    matches = list(SYLLABLE_RE.finditer(field))
    if not matches:
        return [{"code": "missing-syllable", "value": field, "detail": "没有可解析音节"}]

    residue = SYLLABLE_RE.sub("", field)
    residue = ALLOWED_SEPARATORS_RE.sub("", residue)
    if residue:
        issues.append({"code": "unparsed", "value": residue, "detail": "存在无法解析字符"})

    for match in matches:
        core, tone = match.groups()
        initial, final = split_initial(core)
        if final not in LEGAL_FINALS:
            issues.append({
                "code": "illegal-final",
                "value": final or "∅",
                "detail": f"音节 {core + tone} 的韵母不合法",
            })
        if tone not in LEGAL_TONES:
            issues.append({
                "code": "illegal-tone",
                "value": tone,
                "detail": f"音节 {core + tone} 的声调不合法",
            })
        if not initial and final not in LEGAL_FINALS:
            issues.append({
                "code": "illegal-initial-or-core",
                "value": core,
                "detail": f"音节核心 {core} 无法按合法声母韵母切分",
            })
    return issues


def main():
    items = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    verified = [item for item in items if item.get("verified") and item.get("corrected_text")]
    issue_rows = []
    counts = Counter()
    invalid_paths = []
    for item in verified:
        issues = audit_item(item)
        if issues:
            invalid_paths.append(item["crop_path"])
        for issue in issues:
            counts[f'{issue["code"]}:{issue["value"]}'] += 1
            issue_rows.append({
                "page": item.get("page"),
                "crop_path": item.get("crop_path"),
                "text": item.get("corrected_text"),
                **issue,
            })

    report = {
        "verified": len(verified),
        "valid_for_training": len(verified) - len(invalid_paths),
        "invalid": len(invalid_paths),
        "invalid_crop_paths": invalid_paths,
        "issue_counts": dict(counts.most_common()),
        "issues": issue_rows,
        "legal_initials": list(INITIALS),
        "legal_finals": sorted(LEGAL_FINALS),
        "legal_tones": sorted(LEGAL_TONES),
    }
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with open(CSV_FILE, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["page", "crop_path", "text", "code", "value", "detail"]
        )
        writer.writeheader()
        writer.writerows(issue_rows)

    print(json.dumps({
        "verified": report["verified"],
        "valid_for_training": report["valid_for_training"],
        "invalid": report["invalid"],
        "top_issues": list(report["issue_counts"].items())[:30],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
