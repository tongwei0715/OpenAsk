#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Brand residue gate for OpenAsk.

Scans build config, Android strings, voice catalog, sandbox CLI, prompts/skills/knowledge,
CI/release/issue files, and Kotlin string literals in app/ and core/ for unallowlisted
Mika / wangzan101 / upstream URL / old applicationId residue. Exits 1 on any hit.
"""

from __future__ import annotations

import argparse
import json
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
    ("mika_ug", re.compile(r"مۇكا")),
    ("mika_ug_latn", re.compile(r"\bMuka")),
]

# Whole-line skip only for Gradle/Kotlin package, import, and preserved namespace declarations
ALLOW_NON_KT_WHOLE_LINE_PATTERNS = [
    re.compile(r"^\s*(?:package|import)\s+"),
    re.compile(r'^\s*namespace\s*=\s*"com\.wangzan101\.mika"'),
]

# Substring-only masking for non-Kotlin files (so co-occurring unallowlisted Mika/wangzan101 on the same line is caught!)
ALLOW_NON_KT_SUBSTRING_PATTERNS = [
    re.compile(r"(?:app/src/(?:main|test)/java|core/src/(?:main|test)/kotlin)/com/wangzan101/mika/"),
    re.compile(r"com\.wangzan101\.mika\.(?:mcp\.(?:McpService|USB_ON|USB_OFF)|ui\.MainActivity|a11y\.MikaAccessibilityService)"),
]

# Explicit, narrow allowlist for preserved internal protocols, component classes,
# log tags, and Apache-2.0 upstream attribution notices.
ALLOW_SHARED_PATTERNS = [
    # Preserved component class names, actions, and internal flags
    re.compile(
        r'"com\.wangzan101\.mika\.(?:SCHEDULE|CALL_REQUEST_TOKEN|SMS_SENT\.|'
        r'selfcheck\.SelfCheckTargetActivity|shell\.HelperMain|a11y\.MikaAccessibilityService|ui\.MainActivity|'
        r'quiet|task\.|calls\.|discord\.|slack\.|telegram\.|wechat\.|mcp\.|chatgpt\.|teach\.|voicecall\.)'
    ),
    # Android Log tags & WakeLock names
    re.compile(r'"Mika(?:Log|App|Main|Task|Trigger|Outbox|RunStore|Plugin|ChatGpt|Desk|Import|Voice|Mcp|Startup|Chat|AutoUpdate|AssistScreen|Assistant|UserBrowser|PageChat|CallMedia|CallRecorder|CallMute|Persona|Screen|ScreenCapture|Splash|Overlay|A11y|Pairing|BuiltinShell|RestoreWish|Shizuku|UsbStart|Shell|HelperHub|SystemSpeech|Cascade|Proactive|NoticeHint|Discord|Slack|Telegram|Wechat|Timeline|Allowance)"'),
    re.compile(r'"Mika:(?:task|trigger-handoff|LockedDial|ActiveCall|ScreenOffSelfCheck|run)"'),
    # Preserved bridge / miniapp / legacy compatibility constants
    re.compile(r'"MikaBridge"'),
    re.compile(r'"您好，我是 Mika 的 AI 电话助手。"'),
    # Upstream-maintained Skydive client-version endpoint (avoids 404 when OpenAsk has no fork copy)
    re.compile(r'"https://raw\.githubusercontent\.com/wangzan101/Mika/main/docs/skydive-client\.json"'),
    # Apache-2.0 upstream attribution in LicensesScreen.kt & THIRD_PARTY_NOTICES.md
    re.compile(r'Mika \(Upstream\)|Based on Mika|https://github\.com/wangzan101/mika|Copyright 2026 wangzan101|Copyright \(c\) 2026 Mika authors|FlashPhone'),
]

ALLOW_NON_KT_MASK_PATTERNS = ALLOW_NON_KT_SUBSTRING_PATTERNS + ALLOW_SHARED_PATTERNS


def _scan_raw_string(text: str, i: int, n: int, line: int, out: list[tuple[int, str]]) -> tuple[int, int]:
    """Scan a Kotlin raw string (`\"\"\"...\"\"\"`), recursing into `${...}` interpolations."""
    start_line = line
    j = i + 3
    buf = ['"""']
    while j < n:
        if text.startswith('"""', j):
            end = j + 3
            # Kotlin raw strings allow trailing quotes like """" (closing """ after a literal ")
            while end < n and text[end] == '"':
                buf.append('"')
                end += 1
            buf.append('"""')
            out.append((start_line, "".join(buf)))
            return end, line
        if text.startswith("${", j):
            expr_start_line = line
            j, line = _scan_kotlin_code(text, j + 2, n, line, out, stop_on_rbrace=True)
            buf.append("${" + ("\n" * max(0, line - expr_start_line)) + "}")
            continue
        ch = text[j]
        if ch == "\n":
            line += 1
        buf.append(ch)
        j += 1
    out.append((start_line, "".join(buf)))
    return j, line


def _scan_quoted_string(text: str, i: int, n: int, line: int, out: list[tuple[int, str]]) -> tuple[int, int]:
    """Scan a Kotlin quoted string (`"..."`), tracking escapes and `${...}` interpolations."""
    start_line = line
    j = i + 1
    buf = ['"']
    while j < n:
        ch = text[j]
        if ch == "\\":
            if j + 1 < n:
                if text[j + 1] == "\n":
                    line += 1
                buf.append(text[j : j + 2])
                j += 2
            else:
                buf.append(ch)
                j += 1
            continue
        if text.startswith("${", j):
            expr_start_line = line
            j, line = _scan_kotlin_code(text, j + 2, n, line, out, stop_on_rbrace=True)
            buf.append("${" + ("\n" * max(0, line - expr_start_line)) + "}")
            continue
        if ch == '"':
            buf.append('"')
            j += 1
            out.append((start_line, "".join(buf)))
            return j, line
        if ch == "\n":
            line += 1
        buf.append(ch)
        j += 1
    out.append((start_line, "".join(buf)))
    return j, line


def _scan_kotlin_code(
    text: str,
    i: int,
    n: int,
    line: int,
    out: list[tuple[int, str]],
    *,
    stop_on_rbrace: bool = False,
) -> tuple[int, int]:
    """Scan Kotlin source code or a `${...}` template expression, extracting all string literals."""
    brace_depth = 0
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            i += 1
        elif text.startswith("//", i):
            nl = text.find("\n", i)
            if nl == -1:
                return n, line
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
            i, line = _scan_raw_string(text, i, n, line, out)
        elif ch == '"':
            i, line = _scan_quoted_string(text, i, n, line, out)
        elif ch == "'":
            i += 1
            while i < n:
                if text[i] == "\\":
                    if i + 1 < n and text[i + 1] == "\n":
                        line += 1
                    i += 2
                    continue
                if text[i] == "'":
                    i += 1
                    break
                if text[i] == "\n":
                    line += 1
                    i += 1
                    break
                i += 1
        elif stop_on_rbrace and ch == "{":
            brace_depth += 1
            i += 1
        elif stop_on_rbrace and ch == "}":
            if brace_depth == 0:
                return i + 1, line
            brace_depth -= 1
            i += 1
        else:
            i += 1
    return i, line


def _iter_kotlin_strings(text: str) -> list[tuple[int, str]]:
    """Extract Kotlin string literals accurately, ignoring comments and recursing into `${...}`."""
    out: list[tuple[int, str]] = []
    _scan_kotlin_code(text, 0, len(text), 1, out, stop_on_rbrace=False)
    return out


def _scan_text(text: str, rel: str) -> list[tuple[int, str, str]]:
    hits: list[tuple[int, str, str]] = []
    if rel.endswith(".kt"):
        for start_line, lit in _iter_kotlin_strings(text):
            for offset, subline in enumerate(lit.splitlines()):
                if any(p.search(subline) for p in ALLOW_SHARED_PATTERNS):
                    continue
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
        if any(p.search(check_line) for p in ALLOW_NON_KT_WHOLE_LINE_PATTERNS):
            continue
        # P1-3: mask only allowlisted substrings so any co-occurring unallowlisted residue on the same line is still caught
        for pat in ALLOW_NON_KT_MASK_PATTERNS:
            check_line = pat.sub("", check_line)
        if not check_line.strip():
            continue
        for label, pat in RESIDUE_PATTERNS:
            if pat.search(check_line):
                hits.append((lineno, label, line.strip()[:140]))
                break
    return hits


def _scan_file(path: Path, rel: str) -> list[tuple[int, str, str]]:
    return _scan_text(path.read_text(encoding="utf-8"), rel)


def _collect_targets() -> list[Path]:
    targets: list[Path] = []
    fixed = [
        "README.md",
        "README.zh-CN.md",
        "README.en.md",
        "app/build.gradle.kts",
        "app/src/main/assets/voice-models/catalog.json",
        "app/src/main/assets/voice-models/tts_catalog.json",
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

    for p in sorted((ROOT / "docs").glob("*.md")):
        targets.append(p)
    readme_dir = ROOT / "docs/readme"
    if readme_dir.is_dir():
        for p in sorted(readme_dir.rglob("*.md")):
            targets.append(p)
    openask_media = ROOT / "docs/media/openask"
    if openask_media.is_dir():
        for p in sorted(openask_media.glob("*.svg")):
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


def _self_test() -> int:
    # 1. Single nested template literal
    h1 = _scan_text('val a = "Hello ${x ?: "Mika"}"\n', "Test.kt")
    assert h1 == [(1, "brand_word", '"Mika"')], f"case1: {h1}"

    # 2. Doubly nested template literal
    h2 = _scan_text('val b = "Outer ${a ?: "Inner ${b ?: "wangzan101"}"}"\n', "Test.kt")
    assert h2 == [(1, "upstream_author", '"wangzan101"')], f"case2: {h2}"

    # 3. Raw string multiline lines starting with package / import must not be allowlisted
    h3 = _scan_text('val c = """\n  package Mika\n  import com.wangzan101.mika.Foo\n"""\n', "Test.kt")
    assert h3 == [
        (2, "brand_word", "package Mika"),
        (3, "upstream_author", "import com.wangzan101.mika.Foo"),
    ], f"case3: {h3}"

    # 4. Comment with stray quote inside ${...}, allowlisted log tag, package decl, line comment -> 0 hits
    h4 = _scan_text(
        'package com.wangzan101.mika\n'
        '// Mika comment\n'
        'const val TAG = "MikaLog"\n'
        'val d = "safe ${/* " */ com.wangzan101.mika.Foo.bar}"\n',
        "Test.kt",
    )
    assert h4 == [], f"case4: {h4}"

    # 5. Escaped quotes inside escaped template literal
    h5 = _scan_text(r'val e = "escaped \${\"Mika\"}"' + "\n", "Test.kt")
    assert h5 == [(1, "brand_word", r'"escaped \${\"Mika\"}"')], f"case5: {h5}"

    # 6. Non-Kotlin mixed line: allowlisted source path + unallowlisted Mika on the same line MUST be caught
    h6 = _scan_text(
        "- `app/src/main/java/com/wangzan101/mika/backup/BackupEngine.kt`: used by Mika\n",
        "docs/backup-export-import.en.md",
    )
    assert h6 == [(1, "brand_word", "- `app/src/main/java/com/wangzan101/mika/backup/BackupEngine.kt`: used by Mika")], f"case6: {h6}"

    print("check_residue.py --self-test OK: 6/6 lexer & masking assertions passed.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="Run Kotlin lexer self-tests and exit.")
    args = parser.parse_args(argv)
    if args.self_test:
        return _self_test()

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

    expected_voice_release = (
        f"https://github.com/{cfg['links']['github_repo']}/releases/download/{cfg['links']['voice_models_tag']}/"
    )
    for catalog_rel in (
        "app/src/main/assets/voice-models/catalog.json",
        "app/src/main/assets/voice-models/tts_catalog.json",
    ):
        catalog_path = ROOT / catalog_rel
        if not catalog_path.is_file():
            print(f"error: missing voice catalog {catalog_rel}", file=sys.stderr)
            return 1
        actual_release = json.loads(catalog_path.read_text(encoding="utf-8")).get("release")
        if actual_release != expected_voice_release:
            print(
                f"error: {catalog_rel} release is {actual_release!r}, expected {expected_voice_release!r}",
                file=sys.stderr,
            )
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
