#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Brand residue gate for OpenAsk.

Scans build config, Android strings, voice catalog, sandbox CLI, prompts/skills/knowledge,
CI/release/issue files, and Kotlin string literals in app/ and core/ for unallowlisted
Mika / wangzan101 / upstream URL / old applicationId residue. Exits 1 on any hit.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from brand_config import ROOT, load_config


# Matches user-visible brand residue (case-sensitive Mika, upstream author/repo, non-Latin transliterations, old package prefix)
RESIDUE_PATTERNS = [
    ("brand_word", re.compile(r"(?<![A-Za-z0-9_])Mika(?![A-Za-z0-9_])")),
    ("upstream_author", re.compile(r"wangzan101|Wang\s+Zan|王赞", re.IGNORECASE)),
    ("old_pkg", re.compile(r"com\.wangzan101\.mika")),
    ("mika_ar", re.compile(r"ميكا")),
    ("mika_fa", re.compile(r"میکا")),
]

# Explicit, narrow allowlist for preserved internal protocols, component classes,
# log tags, and Apache-2.0 upstream attribution notices.
ALLOW_LINE_PATTERNS = [
    # Android package/import/identifiers & resource names
    re.compile(r"^\s*(?:package|import)\s+"),
    # Preserved Android namespace in Gradle & component class names, actions, and internal flags
    re.compile(r'^\s*namespace\s*=\s*"com\.wangzan101\.mika"'),
    re.compile(
        r'"com\.wangzan101\.mika\.(?:SCHEDULE|CALL_REQUEST_TOKEN|SMS_SENT\.|'
        r'selfcheck\.SelfCheckTargetActivity|shell\.HelperMain|a11y\.MikaAccessibilityService|'
        r'quiet|task\.|calls\.|discord\.|slack\.|telegram\.|wechat\.|mcp\.|chatgpt\.|teach\.|voicecall\.)'
    ),
    # Android Log tags & WakeLock names
    re.compile(r'"Mika(?:Log|App|Main|Task|Trigger|Outbox|RunStore|Plugin|ChatGpt|Desk|Import|Voice|Mcp|Startup|Chat|AutoUpdate|AssistScreen|Assistant|UserBrowser|PageChat|CallMedia|CallRecorder|CallMute|Persona|Screen|ScreenCapture|Splash|Overlay|A11y|Pairing|BuiltinShell|RestoreWish|Shizuku|UsbStart|Shell|HelperHub|SystemSpeech|Cascade|Proactive|NoticeHint|Discord|Slack|Telegram|Wechat|Timeline|Allowance)"'),
    re.compile(r'"Mika:(?:task|trigger-handoff|LockedDial|ActiveCall|ScreenOffSelfCheck|run)"'),
    # Preserved bridge / miniapp / legacy compatibility constants
    re.compile(r'"MikaBridge"'),
    re.compile(r'"您好，我是 Mika 的 AI 电话助手。"'),
    # Apache-2.0 upstream attribution in LicensesScreen.kt & THIRD_PARTY_NOTICES.md
    re.compile(r'Mika \(Upstream\)|Based on Mika|https://github\.com/wangzan101/mika|Copyright 2026 wangzan101|Copyright \(c\) 2026 Mika authors|FlashPhone'),
    # Technical comment / test-only check for old package migration? Only exact constants listed above
]

# Allowlisted exact matches in Kotlin string literals where 'Mika' is part of an internal key/token
KOTLIN_STRING_ALLOWLIST = {
    "MikaBridge",
}

KT_STRING_RE = re.compile(r'"""(.*?)"""|"((?:[^"\\]|\\.)*)"', re.DOTALL)


def _strip_allowed_segments(line: str, rel: str) -> str:
    s = line
    # Always allow preserved lowercase internal protocol tokens if somehow mixed
    if rel.endswith(".kt"):
        # Only inspect string literals in Kotlin files so comments, class names, package/imports aren't false positives
        literals = []
        for m in KT_STRING_RE.finditer(s):
            lit = m.group(0)
            if any(p.search(lit) for p in ALLOW_LINE_PATTERNS):
                continue
            literals.append(lit)
        return " ".join(literals)
    if any(p.search(s) for p in ALLOW_LINE_PATTERNS):
        return ""
    return s


def _iter_kotlin_strings(text: str) -> list[tuple[int, str]]:
    """Extract Kotlin string literals accurately, ignoring // and nested /* */ comments."""
    out: list[tuple[int, str]] = []
    i = 0
    n = len(text)
    line = 1
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            i += 1
        elif text.startswith("//", i):
            nl = text.find("\n", i)
            if nl == -1:
                break
            line += 1
            i = nl + 1
        elif text.startswith("/*", i):
            depth = 1
            i += 2
            while i < n and depth > 0:
                if text.startswith("/*", i):
                    depth += 1
                    i += 2
                elif text.startswith("*/", i):
                    depth -= 1
                    i += 2
                else:
                    if text[i] == "\n":
                        line += 1
                    i += 1
        elif text.startswith('"""', i):
            start_line = line
            j = i + 3
            while j < n:
                if text.startswith('"""', j):
                    # Kotlin raw strings allow trailing quotes like """" (closing """ after a literal ")
                    while j + 3 < n and text[j + 3] == '"':
                        j += 1
                    j += 3
                    break
                if text[j] == "\n":
                    line += 1
                j += 1
            out.append((start_line, text[i:j]))
            i = j
        elif ch == '"':
            start_line = line
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    j += 1
                    break
                if text[j] == "\n":
                    line += 1
                j += 1
            out.append((start_line, text[i:j]))
            i = j
        elif ch == "'":
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "'":
                    j += 1
                    break
                j += 1
            i = j
        else:
            i += 1
    return out


def _scan_file(path: Path, rel: str) -> list[tuple[int, str, str]]:
    hits: list[tuple[int, str, str]] = []
    text = path.read_text(encoding="utf-8")
    if rel.endswith(".kt"):
        for start_line, lit in _iter_kotlin_strings(text):
            if any(p.search(lit) for p in ALLOW_LINE_PATTERNS):
                continue
            for offset, subline in enumerate(lit.splitlines()):
                for label, pat in RESIDUE_PATTERNS:
                    if pat.search(subline):
                        hits.append((start_line + offset, label, subline.strip()[:140]))
                        break
        return hits

    for lineno, line in enumerate(text.splitlines(), 1):
        check_line = line
        if rel.endswith(".xml"):
            # Strip XML comments & name="..." attribute values (resource IDs like card_back_to_mika, Theme.Mika)
            if "<!--" in check_line and "-->" in check_line:
                check_line = re.sub(r"<!--.*?-->", "", check_line)
            check_line = re.sub(r'\bname="[^"]+"', "", check_line)
            check_line = re.sub(r'@style/Theme\.Mika\b', "", check_line)
        if any(p.search(check_line) for p in ALLOW_LINE_PATTERNS):
            continue
        if not check_line.strip():
            continue
        for label, pat in RESIDUE_PATTERNS:
            if pat.search(check_line):
                hits.append((lineno, label, line.strip()[:140]))
                break
    return hits


def _collect_targets() -> list[Path]:
    targets: list[Path] = []
    fixed = [
        "app/build.gradle.kts",
        "app/src/main/assets/voice-models/catalog.json",
        "app/src/main/assets/sandbox/mika",
        "tools/release/release.py",
        "tools/voice-models/publish.py",
        ".github/workflows/test-apk.yml",
        ".github/ISSUE_TEMPLATE/bug_report.yml",
        "NOTICE",
    ]
    for rel in fixed:
        p = ROOT / rel
        if p.is_file():
            targets.append(p)

    for p in sorted((ROOT / "app/src/main/res").glob("values*/strings*.xml")):
        targets.append(p)
    for p in sorted((ROOT / "app/src/main/res").glob("values*/themes.xml")):
        targets.append(p)
    for p in sorted((ROOT / "app/src/main/java").rglob("*.kt")):
        targets.append(p)
    for p in sorted((ROOT / "core/src/main/kotlin").rglob("*.kt")):
        targets.append(p)
    for sub in ("prompts", "skills", "knowledge"):
        for p in sorted((ROOT / "core/src/main/resources" / sub).rglob("*.md")):
            targets.append(p)
    return targets


def main() -> int:
    cfg = load_config()
    expected_app_id = cfg["android"]["application_id"]
    gradle = (ROOT / "app/build.gradle.kts").read_text(encoding="utf-8")
    if f'applicationId = "{expected_app_id}"' not in gradle:
        print(f"error: app/build.gradle.kts applicationId is not {expected_app_id}", file=sys.stderr)
        return 1

    if (ROOT / "app/signing/mika.lineage").exists():
        print("error: upstream app/signing/mika.lineage still exists", file=sys.stderr)
        return 1

    icons_kt = ROOT / "app/src/main/java/com/wangzan101/mika/ui/theme/Icons.kt"
    if icons_kt.is_file() and "M12 3 l1.9 5.6 L19.5 10.5" in icons_kt.read_text(encoding="utf-8"):
        print("error: legacy 4-point Gemini star path still present in Icons.kt (MikaIcons.Spark)", file=sys.stderr)
        return 1

    all_hits: list[tuple[str, int, str, str]] = []
    for path in _collect_targets():
        rel = str(path.relative_to(ROOT))
        for lineno, label, snippet in _scan_file(path, rel):
            all_hits.append((rel, lineno, label, snippet))

    if all_hits:
        print(f"FAILED: found {len(all_hits)} unallowlisted brand residue hit(s):", file=sys.stderr)
        for rel, lineno, label, snippet in all_hits:
            print(f"  {rel}:{lineno} [{label}] {snippet}", file=sys.stderr)
        return 1

    print("check_residue.py OK: 0 unallowlisted brand residue hits.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
