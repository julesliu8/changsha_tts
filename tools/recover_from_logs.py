"""Recover the Changsha OCR project from Claude/Codex conversation logs.

This intentionally restores into the current workspace only. It copies known
Claude file-history snapshots, then extracts the latest complete file bodies
printed by Codex shell commands.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLAUDE_HISTORY = Path(
    r"C:\Users\jim\.claude\file-history\5b58cded-8799-44b6-8dbc-58bae31771f1"
)
CODEX_LOGS = [
    Path(
        r"C:\Users\jim\.codex\sessions\2026\06\05"
        r"\rollout-2026-06-05T00-27-31-019e9376-1948-74e1-b8ea-ddf7e59883f3.jsonl"
    ),
    Path(
        r"C:\Users\jim\.codex\sessions\2026\06\05"
        r"\rollout-2026-06-05T00-54-25-019e938e-bb15-7e52-87b7-12ffdc716e82.jsonl"
    ),
]

BASE_FILES = {
    "README.md": "446856abb7840f04@v2",
    "configs/rec_changsha.yml": "390c96d80ecaac85@v3",
    "scripts/auto_correct.py": "d3faa11c7073777e@v3",
    "scripts/build_dict.py": "7c39dbd8c8521159@v4",
    "scripts/detect_and_crop.py": "649015333c705342@v3",
    "scripts/download_model.py": "fbf91390ba97686d@v2",
    "scripts/extract_pages.py": "1354afabbbcff152@v2",
    "scripts/initial_ocr.py": "d6a891cda48490de@v2",
    "scripts/predict_batch.py": "d1befe1d67152c3c@v2",
    "scripts/prepare_train_data.py": "36d123eff79a62e9@v3",
    "scripts/review_server.py": "6147bed0043c293a@v4",
    "scripts/review_tool.py": "212b97bb2c848803@v2",
    "scripts/train.py": "fe2b292830ac8f08@v2",
}

PROJECT_FILE_RE = re.compile(
    r"(?P<path>(?:scripts|configs)[\\/][A-Za-z0-9_.-]+\.(?:py|yml)|README\.md)"
)


def copy_base_files() -> None:
    for relative, snapshot in BASE_FILES.items():
        source = CLAUDE_HISTORY / snapshot
        target = ROOT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def iter_records():
    for log in CODEX_LOGS:
        if not log.exists():
            continue
        with log.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue


def apply_update(target: Path, body: list[str]) -> None:
    text = target.read_text(encoding="utf-8").replace("\r\n", "\n")
    hunks: list[list[str]] = []
    current: list[str] = []
    for line in body:
        if line.startswith("@@"):
            if current:
                hunks.append(current)
            current = []
        else:
            current.append(line)
    if current:
        hunks.append(current)

    for hunk in hunks:
        old = "\n".join(line[1:] for line in hunk if line[:1] in {" ", "-"})
        new = "\n".join(line[1:] for line in hunk if line[:1] in {" ", "+"})
        if old not in text:
            raise ValueError(f"context not found in {target}: {old[:100]!r}")
        text = text.replace(old, new, 1)
    target.write_text(text, encoding="utf-8")


def apply_custom_patch(patch: str) -> None:
    lines = patch.replace("\r\n", "\n").splitlines()
    index = 1
    while index < len(lines):
        header = lines[index]
        if header == "*** End Patch":
            return
        match = re.match(r"\*\*\* (Add|Delete|Update) File: (.+)", header)
        if not match:
            index += 1
            continue
        action, name = match.groups()
        target = ROOT / name
        index += 1
        body = []
        while index < len(lines) and not lines[index].startswith("*** "):
            body.append(lines[index])
            index += 1
        if action == "Add":
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "\n".join(line[1:] for line in body if line.startswith("+")) + "\n",
                encoding="utf-8",
            )
        elif action == "Delete":
            target.unlink(missing_ok=True)
        else:
            apply_update(target, body)


def replay_patches() -> tuple[int, list[str]]:
    applied = 0
    failures = []
    for record in iter_records():
        payload = record.get("payload", {})
        if payload.get("type") != "custom_tool_call" or payload.get("name") != "apply_patch":
            continue
        patch = payload.get("input", "")
        if "tools/recover_from_logs.py" in patch:
            continue
        patch = re.sub(r"(?i)E:\\changsha_tts\\", "", patch)
        patch = re.sub(r"(?i)E:/changsha_tts/", "", patch)
        try:
            apply_custom_patch(patch)
            applied += 1
        except Exception as exc:
            failures.append(f"{payload.get('call_id')}: {exc}")
    return applied, failures


def clean_shell_output(output: str) -> str:
    marker = "\nOutput:\n"
    if marker in output:
        output = output.split(marker, 1)[1]
    return output.replace("\r\n", "\n")


def extract_complete_prints() -> dict[str, str]:
    calls: dict[str, dict] = {}
    recovered: dict[str, str] = {}

    for record in iter_records():
        payload = record.get("payload", {})
        kind = payload.get("type")
        if kind == "function_call":
            calls[payload.get("call_id", "")] = payload
            continue
        if kind != "function_call_output":
            continue

        call = calls.get(payload.get("call_id", ""), {})
        if call.get("name") != "shell_command":
            continue
        try:
            arguments = json.loads(call.get("arguments", "{}"))
        except json.JSONDecodeError:
            continue
        command = arguments.get("command", "")

        # Only accept calls that print exactly one whole project file.
        matches = list(PROJECT_FILE_RE.finditer(command))
        unique = {m.group("path").replace("\\", "/") for m in matches}
        whole_print = (
            ("Get-Content -Raw" in command or re.search(r"Get-Content\s+[^\n;]+$", command))
            and "-TotalCount" not in command
            and "Select-Object" not in command
            and len(unique) == 1
        )
        if not whole_print:
            continue

        output = clean_shell_output(str(payload.get("output", "")))
        if "Exit code: 0" not in str(payload.get("output", "")):
            continue
        if len(output) < 80 or "Total output lines:" in output:
            continue
        recovered[next(iter(unique))] = output.rstrip() + "\n"

    return recovered


def write_complete_prints(files: dict[str, str]) -> None:
    for relative, content in files.items():
        target = ROOT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def main() -> None:
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    copy_base_files()
    applied, failures = replay_patches()
    print(f"Copied {len(BASE_FILES)} Claude snapshots.")
    print(f"Replayed {applied} Codex patches; {len(failures)} did not apply.")
    for failure in failures:
        print(f"  {failure}")


if __name__ == "__main__":
    main()
