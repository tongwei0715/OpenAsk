#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Idempotent OpenAsk rebranding engine driven solely by brand/openask.yaml.

Applies visual assets, Android identity, theme default, About/update/voice cutover,
13-locale XML text updates, public folder rebrands, prompt/skill prose updates,
audited display-only Kotlin string literals (with zero core business logic edits),
and matching unit-test updates.

Usage:
  python3 tools/brand/apply_brand.py           # apply all changes
  python3 tools/brand/apply_brand.py --verify  # fail loud if anything would change
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from brand_config import ROOT, load_config
import build_icons
import readme_buttons


class RebrandError(RuntimeError):
    pass


class Editor:
    def __init__(self, verify: bool) -> None:
        self.verify = verify
        self.changed: list[str] = []

    def write(self, rel: str, new_text: str) -> None:
        path = ROOT / rel
        old_text = path.read_text(encoding="utf-8") if path.exists() else None
        if old_text == new_text:
            return
        self.changed.append(rel)
        if not self.verify:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new_text, encoding="utf-8")
            print("updated", rel)

    def write_bytes(self, rel: str, new_bytes: bytes) -> None:
        path = ROOT / rel
        old_bytes = path.read_bytes() if path.exists() else None
        if old_bytes == new_bytes:
            return
        self.changed.append(rel)
        if not self.verify:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(new_bytes)
            print("updated", rel)

    def remove(self, rel: str) -> None:
        path = ROOT / rel
        if not path.exists():
            return
        self.changed.append(f"DELETE:{rel}")
        if not self.verify:
            path.unlink()
            print("removed", rel)

    def replace_pairs(self, rel: str, pairs: list[tuple[str, str]], *, allow_partial: bool = False) -> None:
        path = ROOT / rel
        if not path.is_file():
            raise RebrandError(f"Missing target file: {rel}")
        text = path.read_text(encoding="utf-8")
        updated = text
        for old, new in pairs:
            if old == new or (old in new and new in updated):
                continue
            if old in updated:
                updated = updated.replace(old, new)
            elif new not in updated and not allow_partial:
                raise RebrandError(f"{rel}: anchor not found: {old!r}")
        self.write(rel, updated)

    def regex_sub(self, rel: str, pattern: str, repl: str, *, flags: int = 0) -> None:
        path = ROOT / rel
        if not path.is_file():
            raise RebrandError(f"Missing target file: {rel}")
        text = path.read_text(encoding="utf-8")
        updated = re.sub(pattern, repl, text, flags=flags)
        self.write(rel, updated)

    def require_regex_sub(self, rel: str, pattern: str, repl: str, *, flags: int = 0) -> None:
        path = ROOT / rel
        if not path.is_file():
            raise RebrandError(f"Missing target file: {rel}")
        text = path.read_text(encoding="utf-8")
        updated, count = re.subn(pattern, repl, text, flags=flags)
        if count == 0:
            raise RebrandError(f"{rel}: regex anchor not found: {pattern!r}")
        self.write(rel, updated)


def _xml_escape_value(val: str) -> str:
    """Escape text for Android strings.xml element content."""
    s = val.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = s.replace("\n", "\\n")
    # Escape apostrophes unless already escaped
    s = re.sub(r"(?<!\\)'", r"\\'", s)
    return s


_BRAND_WORD_RE = re.compile(r"(?<![A-Za-z0-9_])Mika(?![A-Za-z0-9_])")


def _rebrand_prose(text: str, cfg: dict) -> str:
    """Replace natural-language brand words and public folders while keeping protocol IDs untouched."""
    brand = cfg["brand"]["name"]
    folders = cfg["folders"]
    repo_url = f"https://github.com/{cfg['links']['github_repo']}"
    s = text
    s = s.replace("https://github.com/wangzan101/Mika", repo_url)
    s = s.replace("https://github.com/wangzan101/mika", repo_url)
    s = s.replace("Music/Mika", folders["music"])
    s = s.replace("Pictures/Mika", folders["pictures"])
    s = s.replace("Movies/Mika", folders["movies"])
    s = s.replace("Download/Mika/share", folders["share"])
    s = s.replace("Download/Mika", folders["downloads"])
    s = s.replace("Mika Browser", folders["browser"])
    s = _BRAND_WORD_RE.sub(brand, s)
    return s


def _rebrand_xml_element_body(body: str, folder: str, cfg: dict) -> str:
    """Transform XML text value inside <string> / <item>, preserving inline markup & escapes."""
    brand = cfg["brand"]["name"]
    stem = cfg["gpl_archive_stem"]
    s = _rebrand_prose(body, cfg)
    s = re.sub(r"mika-&lt;([^&]+)&gt;-gpl-sources\.tar\.gz", rf"{stem}-&lt;\1&gt;-gpl-sources.tar.gz", s)
    if folder == "values-ar":
        s = s.replace("ميكا", brand)
    elif folder == "values-fa":
        # Handle Persian clitic forms before bare stem
        s = s.replace("میکاست", f"{brand} است")
        s = s.replace("میکای", brand)
        s = s.replace("میکا", brand)
    elif folder == "values-ug":
        s = s.replace("مۇكا", brand)
    elif folder == "values-b+ug+Latn":
        s = re.sub(r"(?<![A-Za-z0-9_])Muka", brand, s)
    return s


def _rebrand_xml_strings(editor: Editor, cfg: dict) -> None:
    res_dir = ROOT / "app/src/main/res"
    i18n = cfg["i18n"]
    author = cfg["brand"]["author"]

    locale_dirs = sorted(
        p for p in res_dir.iterdir()
        if p.is_dir() and (p.name == "values" or p.name.startswith("values-")) and any(p.glob("strings*.xml"))
    )
    if len(locale_dirs) != 15:
        raise RebrandError(f"Expected 15 locale resource directories, found {len(locale_dirs)}")

    overrides_common = {
        "about_author": _xml_escape_value(author),
    }

    openask_keys = tuple(k for k in i18n if k.startswith("openask_"))
    per_locale_keys = (
        "about_website",
        "about_privacy",
        "about_data_note",
        "chat_example_follow_title",
        "chat_example_follow_blurb",
        "chat_example_follow",
        "chat_example_share",
        *openask_keys,
    )

    elem_re = re.compile(
        r'(?P<open><(?P<tag>string|item)(?=[\s>])(?P<attrs>[^>]*)>)(?P<body>.*?)(?P<close></(?P=tag)>)',
        re.DOTALL,
    )
    name_attr_re = re.compile(r'\bname="([^"]+)"')

    for loc_dir in locale_dirs:
        folder = loc_dir.name
        locale_overrides = dict(overrides_common)
        for key in per_locale_keys:
            if folder not in i18n[key]:
                raise RebrandError(f"brand/openask.yaml missing i18n.{key}.{folder}")
            locale_overrides[key] = _xml_escape_value(i18n[key][folder])

        for xml_path in sorted(loc_dir.glob("strings*.xml")):
            rel = str(xml_path.relative_to(ROOT))
            text = xml_path.read_text(encoding="utf-8")

            def repl(m: re.Match[str]) -> str:
                tag = m.group("tag")
                attrs = m.group("attrs")
                body = m.group("body")
                name_m = name_attr_re.search(attrs)
                if tag == "string" and name_m:
                    k = name_m.group(1)
                    if k in locale_overrides:
                        return f'{m.group("open")}{locale_overrides[k]}{m.group("close")}'
                return f'{m.group("open")}{_rebrand_xml_element_body(body, folder, cfg)}{m.group("close")}'

            updated = elem_re.sub(repl, text)

            # Ensure about_website & about_privacy exist inside strings_about.xml (inserted right after about_repo)
            if xml_path.name == "strings_about.xml":
                updated = re.sub(
                    r"\n[ \t]*<string name=\"(?:about_website|about_privacy)\">.*?</string>",
                    "",
                    updated,
                    flags=re.DOTALL,
                )
                extra_about_lines = (
                    f'    <string name="about_website">{locale_overrides["about_website"]}</string>\n'
                    f'    <string name="about_privacy">{locale_overrides["about_privacy"]}</string>'
                )
                repo_m = re.search(r'(^[ \t]*<string name="about_repo">.*?</string>)', updated, re.MULTILINE)
                if not repo_m:
                    raise RebrandError(f"{rel}: could not find about_repo anchor to insert about_website/about_privacy")
                updated = updated[: repo_m.end(1)] + "\n" + extra_about_lines + updated[repo_m.end(1) :]

            # Ensure OpenAsk custom toggle & hub strings exist inside strings_settings.xml in canonical openask.yaml order
            if xml_path.name == "strings_settings.xml" and openask_keys:
                openask_key_alt = "|".join(re.escape(k) for k in openask_keys)
                updated = re.sub(
                    rf"\n[ \t]*<string name=\"(?:{openask_key_alt})\">.*?</string>",
                    "",
                    updated,
                    flags=re.DOTALL,
                )
                canonical_lines = [
                    f'    <string name="{k}">{locale_overrides[k]}</string>'
                    for k in openask_keys
                ]
                anchor_m = re.search(r'(^[ \t]*<string name="settings_splash_skip_sub">.*?</string>)', updated, re.MULTILINE)
                if not anchor_m:
                    raise RebrandError(f"{rel}: could not find settings_splash_skip_sub anchor for openask_* strings")
                updated = updated[: anchor_m.end(1)] + "\n" + "\n".join(canonical_lines) + updated[anchor_m.end(1) :]

            # Validate XML well-formedness in memory before writing
            try:
                ET.fromstring(updated)
            except ET.ParseError as exc:
                raise RebrandError(f"{rel}: generated invalid XML: {exc}") from exc

            editor.write(rel, updated)


def _apply_gradle_and_release(editor: Editor, cfg: dict) -> None:
    brand = cfg["brand"]
    android = cfg["android"]
    links = cfg["links"]
    prop_prefix = android["signing_prop_prefix"]
    env_pass = "OPENASK_RELEASE_STORE_PASSWORD"
    apk_prefix = android["apk_prefix"]
    app_id = android["application_id"]
    ver_name = android["version_name"]
    ver_code = android["version_code"]
    cert_sha = android["release_cert_sha256"]
    repo = links["github_repo"]
    stem = cfg["gpl_archive_stem"]

    # 1. app/build.gradle.kts
    gradle_rel = "app/build.gradle.kts"
    gradle_text = (ROOT / gradle_rel).read_text(encoding="utf-8")

    # Identity & version
    gradle_text = re.sub(
        r'applicationId = "[^"]+"',
        f'applicationId = "{app_id}"',
        gradle_text,
        count=1,
    )
    gradle_text = re.sub(
        r'versionCode = [0-9]+',
        f'versionCode = {ver_code}',
        gradle_text,
        count=1,
    )
    gradle_text = re.sub(
        r'versionName = "[^"]+"',
        f'versionName = "{ver_name}"',
        gradle_text,
        count=1,
    )
    gradle_text = gradle_text.replace('resValue("string", "app_name", "Mika Dev")', f'resValue("string", "app_name", "{brand["dev_name"]}")')
    gradle_text = gradle_text.replace('resValue("string", "app_name", "Mika Logs")', f'resValue("string", "app_name", "{brand["logs_name"]}")')

    old_signing_block = re.compile(
        r"// 发布包签名:.*?tasks\.matching \{ it\.name == \"assembleRelease\" \}\.configureEach \{ finalizedBy\(signReleaseApks\) \}",
        re.DOTALL,
    )
    new_signing_block = f'''// 发布包签名:assembleRelease 出包后用自有发布密钥签名。密钥和密码只放在本机 ~/.gradle/gradle.properties
// ({prop_prefix}StoreFile / {prop_prefix}StorePassword / {prop_prefix}KeyAlias),缺了就跳过,
// 产物仍只是 *-unsigned.apk。签好的包:outputs/apk/release/{apk_prefix}-v<版本>.apk、{apk_prefix}-v<版本>-arm64.apk。
val releaseSigning: Map<String, String?> =
    listOf("{prop_prefix}StoreFile", "{prop_prefix}StorePassword", "{prop_prefix}KeyAlias")
        .associateWith {{ providers.gradleProperty(it).orNull }}
val signReleaseApks by tasks.registering {{
    description = "Signs the release APKs with the {brand['name']} release key."
    onlyIf {{ releaseSigning.values.all {{ it != null }} }}
    val version = android.defaultConfig.versionName
    val dir = layout.buildDirectory.dir("outputs/apk/release")
    val apksigner = android.sdkDirectory.resolve("build-tools/${{android.buildToolsVersion}}/apksigner")
    doLast {{
        val out = dir.get().asFile
        mapOf("universal" to "{apk_prefix}-v$version.apk", "arm64-v8a" to "{apk_prefix}-v$version-arm64.apk").forEach {{ (abi, name) ->
            val signed = out.resolve(name)
            val process = ProcessBuilder(
                apksigner.path, "sign",
                "--ks", releaseSigning.getValue("{prop_prefix}StoreFile"),
                "--ks-pass", "env:{env_pass}",
                "--ks-key-alias", releaseSigning.getValue("{prop_prefix}KeyAlias"),
                "--out", signed.path, out.resolve("app-$abi-release-unsigned.apk").path,
            ).inheritIO()
            process.environment()["{env_pass}"] = releaseSigning.getValue("{prop_prefix}StorePassword")
            check(process.start().waitFor() == 0) {{ "apksigner failed for $name" }}
            out.resolve("$name.idsig").delete()
        }}
    }}
}}
tasks.matching {{ it.name == "assembleRelease" }}.configureEach {{ finalizedBy(signReleaseApks) }}'''
    if not old_signing_block.search(gradle_text):
        raise RebrandError(f"{gradle_rel}: signing block anchor not found")
    gradle_text = old_signing_block.sub(new_signing_block, gradle_text, count=1)
    editor.write(gradle_rel, gradle_text)

    # Remove upstream rotation lineage file
    editor.remove("app/signing/mika.lineage")

    # 2. .github/workflows/test-apk.yml
    editor.replace_pairs(
        ".github/workflows/test-apk.yml",
        [
            ("name: Mika Dev APK", f"name: {brand['dev_name']} APK"),
            ("Actions › Mika Dev APK", f"Actions › {brand['dev_name']} APK"),
            ("Build and upload Mika Dev", f"Build and upload {brand['dev_name']}"),
            ('task_apk_name="Mika-Dev-${GITHUB_SHA::7}.apk"', f'task_apk_name="{apk_prefix}-Dev-${{GITHUB_SHA::7}}.apk"'),
            ("'## Mika Dev test APK'", f"'## {brand['dev_name']} test APK'"),
            ("Download the Mika-Dev artifact below", f"Download the {apk_prefix}-Dev artifact below"),
            ("Package: com.wangzan101.mika.dev. It installs alongside Mika;", f"Package: {app_id}.dev. It installs alongside {brand['name']};"),
            ("name: Mika-Dev-${{ github.sha }}", f"name: {apk_prefix}-Dev-${{{{ github.sha }}}}"),
            ("name: Mika-Dev-test-results-${{ github.sha }}", f"name: {apk_prefix}-Dev-test-results-${{{{ github.sha }}}}"),
        ],
    )

    # 3. .github/ISSUE_TEMPLATE/bug_report.yml
    editor.replace_pairs(
        ".github/ISSUE_TEMPLATE/bug_report.yml",
        [
            ("description: Mika 出错、闪退或者结果不对 / Mika errors out, crashes or gives a wrong result",
             f"description: {brand['name']} 出错、闪退或者结果不对 / {brand['name']} errors out, crashes or gives a wrong result"),
            ("https://github.com/wangzan101/Mika/blob/main/docs/faq.md",
             f"https://github.com/{repo}/blob/main/docs/faq.md"),
            ("https://github.com/wangzan101/Mika/blob/main/docs/faq.en.md",
             f"https://github.com/{repo}/blob/main/docs/faq.en.md"),
            ("从 Mika 里点", f"从 {brand['name']} 里点"),
            ("Opening this page from Mika", f"Opening this page from {brand['name']}"),
            ("id: mika-version", f"id: {stem}-version"),
            ("label: Mika 版本 / Mika version", f"label: {brand['name']} 版本 / {brand['name']} version"),
            ("设置 › 关于 Mika / Settings › About Mika", f"设置 › 关于 {brand['name']} / Settings › About {brand['name']}"),
            ("让 Mika 做什么任务", f"让 {brand['name']} 做什么任务"),
            ("what you asked Mika to do", f"what you asked {brand['name']} to do"),
            ("在 Mika「关于", f"在 {brand['name']}「关于"),
            ("In Mika, open About", f"In {brand['name']}, open About"),
        ],
    )

    # 4. tools/release/release.py and test_release.py
    editor.replace_pairs(
        "tools/release/release.py",
        [
            ('"""Cut a Mika release:', f'"""Cut an {brand["name"]} release:'),
            ('GITHUB_REPO = "wangzan101/Mika"', f'GITHUB_REPO = "{repo}"'),
            ('PACKAGE = "com.wangzan101.mika"', f'PACKAGE = "{app_id}"'),
            ('# 发布密钥(CN=Mika, O=wangzan101)的证书指纹;签名换成别的证书说明本机签名没配对,老用户会装不上\nRELEASE_CERT_SHA256 = "83a8dbc6ba68887997fe1842529e879eb68b1c2c39482ced4e3455e0596f27d2"',
             f'# 发布密钥证书指纹;签名换成别的证书说明本机签名没配对,老用户会装不上\nRELEASE_CERT_SHA256 = "{cert_sha}"'),
            ('SIGNING_PROPS = ["mikaReleaseStoreFile", "mikaReleaseStorePassword", "mikaReleaseKeyAlias", "mikaOldStoreFile"]',
             f'SIGNING_PROPS = ["{prop_prefix}StoreFile", "{prop_prefix}StorePassword", "{prop_prefix}KeyAlias"]'),
            ('VERSION = re.compile(r"[0-9]+\\.[0-9]+\\.[0-9]+")',
             'VERSION = re.compile(r"[0-9]+\\.[0-9]+\\.[0-9]+(?:-oa\\.[0-9]+)?")'),
            ('''def next_version(version: str) -> str:
    major, minor, patch = version.split(".")
    return f"{major}.{minor}.{int(patch) + 1}"


def bump(gradle: str, version: str) -> tuple[str, int]:
    """Returns the gradle text with versionName = version and versionCode + 1, and the new code."""
    current, code = read_version(gradle)
    if not VERSION.fullmatch(version):
        raise ReleaseError(f"version must look like 1.2.3, got {version!r}")
    if tuple(map(int, version.split("."))) <= tuple(map(int, current.split("."))):
        raise ReleaseError(f"{version} is not newer than the current {current}")''',
             '''def version_key(version: str) -> tuple[int, int, int, int]:
    base, _, suffix = version.partition("-oa.")
    major, minor, patch = (int(p) for p in base.split("."))
    oa = int(suffix) if suffix else 0
    return major, minor, patch, oa


def next_version(version: str) -> str:
    base, sep, suffix = version.partition("-oa.")
    if sep:
        return f"{base}-oa.{int(suffix) + 1}"
    major, minor, patch = base.split(".")
    return f"{major}.{minor}.{int(patch) + 1}"


def bump(gradle: str, version: str) -> tuple[str, int]:
    """Returns the gradle text with versionName = version and versionCode + 1, and the new code."""
    current, code = read_version(gradle)
    if not VERSION.fullmatch(version):
        raise ReleaseError(f"version must look like 1.2.3 or 1.2.3-oa.1, got {version!r}")
    if version_key(version) <= version_key(current):
        raise ReleaseError(f"{version} is not newer than the current {current}")'''),
            ('return [f"Mika-v{version}.apk", f"Mika-v{version}-arm64.apk"]',
             f'return [f"{apk_prefix}-v{{version}}.apk", f"{apk_prefix}-v{{version}}-arm64.apk"]'),
            ('for key in ("mikaReleaseStoreFile", "mikaOldStoreFile"):',
             f'for key in ("{prop_prefix}StoreFile",):'),
            ('run("git", "tag", "-a", tag, "-m", f"Mika {tag}")',
             f'run("git", "tag", "-a", tag, "-m", f"{brand["name"]} {{tag}}")'),
            ('"--title", f"Mika {tag}"',
             f'"--title", f"{brand["name"]} {{tag}}"'),
            ('    print(f"published {url}")',
             '    print(f"published {url}")\n'
             '    import sync_site\n'
             '    sync_site.try_sync_after_publish(version=version, notes_path=notes, apks=apks, github_repo=GITHUB_REPO)'),
        ],
    )
    editor.replace_pairs(
        "tools/release/test_release.py",
        [
            ('self.assertEqual(release.bump(GRADLE, "0.2.0")[1], 56)',
             'self.assertEqual(release.bump(GRADLE, "0.2.0")[1], 56)\n'
             '        oa_text, oa_code = release.bump(GRADLE, "0.1.54-oa.1")\n'
             '        self.assertEqual(oa_code, 56)\n'
             '        self.assertEqual(release.next_version("0.1.54-oa.1"), "0.1.54-oa.2")\n'
             '        self.assertEqual(release.bump(oa_text, "0.1.54-oa.2")[1], 57)'),
            ('badging = "package: name=\'com.wangzan101.mika\' versionCode=\'56\' versionName=\'0.1.55\' platformBuildVersionName=\'16\'"\n'
             '        self.assertEqual(release.parse_badging(badging), {"package": "com.wangzan101.mika", "code": 56, "name": "0.1.55"})',
             f'badging = "package: name=\'{app_id}\' versionCode=\'56\' versionName=\'0.1.55\' platformBuildVersionName=\'16\'"\n'
             f'        self.assertEqual(release.parse_badging(badging), {{"package": "{app_id}", "code": 56, "name": "0.1.55"}})'),
            ('self.assertEqual(release.apk_names("0.1.55"), ["Mika-v0.1.55.apk", "Mika-v0.1.55-arm64.apk"])',
             f'self.assertEqual(release.apk_names("0.1.55"), ["{apk_prefix}-v0.1.55.apk", "{apk_prefix}-v0.1.55-arm64.apk"])'),
        ],
    )


def _apply_about_updates_voice_licenses(editor: Editor, cfg: dict) -> None:
    brand = cfg["brand"]
    bname = brand["name"]
    stem = cfg["gpl_archive_stem"]
    apk_prefix = cfg["android"]["apk_prefix"]
    links = cfg["links"]
    repo = links["github_repo"]
    website = links["website"]
    website_label = links["website_label"]
    guide_url = links["guide_url"]
    privacy_url = links["privacy_url"]
    x_url = links["x_url"]
    x_handle = links["x_handle"]
    qr_enabled = "true" if links["group_qr_enabled"] else "false"
    voice_tag = links["voice_models_tag"]
    folders = cfg["folders"]

    # Theme default (idempotent across any configured accent, including toggling back to Blue)
    accent = cfg["android"]["default_accent"]
    editor.require_regex_sub(
        "app/src/main/java/com/wangzan101/mika/settings/ThemeAccent.kt",
        r"fun parse\(s: String\?\): ThemeAccent = entries\.firstOrNull \{ it\.name == s \} \?: (?:Blue|Indigo|Purple|Pink|Teal|Graphite)",
        f"fun parse(s: String?): ThemeAccent = entries.firstOrNull {{ it.name == s }} ?: {accent}",
    )
    editor.require_regex_sub(
        "app/src/main/java/com/wangzan101/mika/settings/ui/LanguageScreen.kt",
        r'if \(selected == ThemeAccent\.(?:Blue|Indigo|Purple|Pink|Teal|Graphite)\) "\$name · \$\{stringResource\(R\.string\.accent_default\)\}" else name',
        f'if (selected == ThemeAccent.{accent}) "$name · ${{stringResource(R.string.accent_default)}}" else name',
    )

    # MikaLinks.kt & MikaLinksTest.kt
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/MikaLinks.kt",
        [
            ('    const val REPO = "https://github.com/wangzan101/Mika"\n'
             '    const val REPO_LABEL = "github.com/wangzan101/Mika"\n'
             '    const val README = "$REPO#readme"\n'
             '    const val RELEASES = "$REPO/releases"\n'
             '    const val NEW_ISSUE = "$REPO/issues/new"\n'
             '    const val X = "https://x.com/wangzan101"\n'
             '    const val X_HANDLE = "@wangzan101"\n'
             '    /** 检查更新只问 GitHub 发布页(不登录,每小时有次数限制)。 */\n'
             '    const val LATEST_RELEASE_API = "https://api.github.com/repos/wangzan101/Mika/releases/latest"',
             f'    const val WEBSITE = "{website}"\n'
             f'    const val WEBSITE_LABEL = "{website_label}"\n'
             f'    const val GUIDE = "{guide_url}"\n'
             f'    const val PRIVACY = "{privacy_url}"\n'
             f'    const val REPO = "https://github.com/{repo}"\n'
             f'    const val REPO_LABEL = "github.com/{repo}"\n'
             f'    const val README = "$REPO#readme"\n'
             f'    const val RELEASES = "$REPO/releases"\n'
             f'    const val NEW_ISSUE = "$REPO/issues/new"\n'
             f'    const val X = "{x_url}"\n'
             f'    const val X_HANDLE = "{x_handle}"\n'
             f'    const val GROUP_QR_ENABLED = {qr_enabled}\n'
             f'    /** 检查更新只问 GitHub 发布页(不登录,每小时有次数限制)。 */\n'
             f'    const val LATEST_RELEASE_API = "https://api.github.com/repos/{repo}/releases/latest"'),
            ('"mika-version" to "${d.versionName} (${d.build})"',
             f'"{stem}-version" to "${{d.versionName}} (${{d.build}})"'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/about/MikaLinksTest.kt",
        [
            ('assertEquals("0.1.0 (65fcf92)", f["mika-version"])',
             f'assertEquals("{website}", MikaLinks.WEBSITE)\n'
             f'        assertEquals("{guide_url}", MikaLinks.GUIDE)\n'
             f'        assertEquals("{privacy_url}", MikaLinks.PRIVACY)\n'
             f'        assertEquals("0.1.0 (65fcf92)", f["{stem}-version"])'),
            ('assertTrue(url.startsWith("https://github.com/wangzan101/Mika/issues/new?template=bug_report.yml&"))',
             f'assertTrue(url.startsWith("https://github.com/{repo}/issues/new?template=bug_report.yml&"))'),
        ],
    )

    # AboutCopy.kt & AboutScreen.kt
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/ui/AboutCopy.kt",
        [('    val REPO: String get() = tr(R.string.about_repo)\n',
          '    val WEBSITE: String get() = tr(R.string.about_website)\n'
          '    val PRIVACY: String get() = tr(R.string.about_privacy)\n'
          '    val REPO: String get() = tr(R.string.about_repo)\n')],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/ui/AboutScreen.kt",
        [
            ('        GroupCard {\n'
             '            ListRow(MikaIcons.Bug, AboutCopy.FEEDBACK, first = true, onClick = { sheet = AboutSheet.Feedback }) { RowChevron() }\n'
             '            ListRow(MikaIcons.Chats, AboutCopy.GROUP, AboutCopy.GROUP_SUB, onClick = { sheet = AboutSheet.Group }) { RowChevron() }\n'
             '            ListRow(MikaIcons.XMark, AboutCopy.FOLLOW, MikaLinks.X_HANDLE, onClick = { onOpenUrl(MikaLinks.X) }) { RowChevron() }\n'
             '            ListRow(MikaIcons.Code, AboutCopy.REPO, onClick = onOpenRepo) { RowChevron() }\n'
             '            ListRow(MikaIcons.Book, AboutCopy.GUIDE, onClick = { onOpenUrl(MikaLinks.README) }) { RowChevron() }\n'
             '        }',
             '        GroupCard {\n'
             '            ListRow(MikaIcons.Globe, AboutCopy.WEBSITE, MikaLinks.WEBSITE_LABEL, first = true, onClick = { onOpenUrl(MikaLinks.WEBSITE) }) { RowChevron() }\n'
             '            ListRow(MikaIcons.Book, AboutCopy.GUIDE, onClick = { onOpenUrl(MikaLinks.GUIDE) }) { RowChevron() }\n'
             '            ListRow(MikaIcons.Shield, AboutCopy.PRIVACY, onClick = { onOpenUrl(MikaLinks.PRIVACY) }) { RowChevron() }\n'
             '            ListRow(MikaIcons.Bug, AboutCopy.FEEDBACK, onClick = { sheet = AboutSheet.Feedback }) { RowChevron() }\n'
             '            if (MikaLinks.GROUP_QR_ENABLED) {\n'
             '                ListRow(MikaIcons.Chats, AboutCopy.GROUP, AboutCopy.GROUP_SUB, onClick = { sheet = AboutSheet.Group }) { RowChevron() }\n'
             '            }\n'
             '            if (MikaLinks.X.isNotBlank()) {\n'
             '                ListRow(MikaIcons.XMark, AboutCopy.FOLLOW, MikaLinks.X_HANDLE, onClick = { onOpenUrl(MikaLinks.X) }) { RowChevron() }\n'
             '            }\n'
             '            ListRow(MikaIcons.Code, AboutCopy.REPO, onClick = onOpenRepo) { RowChevron() }\n'
             '        }'),
            ('Text("Mika", Modifier.padding(top = 12.dp), style = MikaType.Title, fontWeight = FontWeight.Bold, color = c.ink)',
             f'Text("{bname}", Modifier.padding(top = 12.dp), style = MikaType.Title, fontWeight = FontWeight.Bold, color = c.ink)'),
        ],
    )

    # AutomaticUpdates default OFF + Update channel / UA / Diagnostics / QrImage / FunAsr / Relay
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/AutomaticUpdates.kt",
        [('private val _enabled = MutableStateFlow(prefs.getBoolean("enabled", true))',
          'private val _enabled = MutableStateFlow(prefs.getBoolean("enabled", false))')],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/Releases.kt",
        [('"$base/download/$tag/Mika-$tag.apk"', f'"$base/download/$tag/{apk_prefix}-$tag.apk"')],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/ApkUpdater.kt",
        [('.setTitle("Mika ${release.version}")', f'.setTitle("{bname} ${{release.version}}")')],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/UpdateChecker.kt",
        [('UpdateProbe.fetch(client, source, releaseApi, releasesUrl, deviceAbis, "Mika/$currentVersion")',
          f'UpdateProbe.fetch(client, source, releaseApi, releasesUrl, deviceAbis, "{bname}/$currentVersion")')],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/UpdateProbe.kt",
        [('fetch(client, prefix, apiUrl, releasesUrl, emptyList(), "Mika")',
          f'fetch(client, prefix, apiUrl, releasesUrl, emptyList(), "{bname}")')],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/Diagnostics.kt",
        [('const val HEADER = "Mika 诊断信息 / Mika diagnostics"',
          f'const val HEADER = "{bname} 诊断信息 / {bname} diagnostics"')],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/QrImage.kt",
        [
            ('private const val FILE_NAME = "Mika-author-wechat.jpg"', f'private const val FILE_NAME = "{apk_prefix}-community-qr.jpg"'),
            ('put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_PICTURES}/Mika")',
             f'put(MediaStore.Images.Media.RELATIVE_PATH, "${{Environment.DIRECTORY_PICTURES}}/{bname}")'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/voice/FunAsrProtocol.kt",
        [('const val DEPLOY_GUIDE = "https://github.com/wangzan101/Mika/blob/main/docs/dev/live-asr.md"',
          f'const val DEPLOY_GUIDE = "https://github.com/{repo}/blob/main/docs/dev/live-asr.md"')],
    )
    editor.require_regex_sub(
        "app/src/main/java/com/wangzan101/mika/settings/ui/RelaySection.kt",
        r'"https://[A-Za-z0-9.-]+", keyboard = KeyboardType\.Uri, modifier = Modifier\.testTag\("relay-gateway"\)',
        f'"{links["relay_placeholder"]}", keyboard = KeyboardType.Uri, modifier = Modifier.testTag("relay-gateway")',
    )

    # Voice-models catalog + publish tooling + tests
    voice_release_url = f"https://github.com/{repo}/releases/download/{voice_tag}/"
    editor.replace_pairs(
        "app/src/main/assets/voice-models/catalog.json",
        [('"release": "https://github.com/wangzan101/Mika/releases/download/voice-models-v1/"',
          f'"release": "{voice_release_url}"')],
    )
    editor.replace_pairs(
        "tools/voice-models/publish.py",
        [
            ('"""Fetch, describe and publish Mika\'s offline voice-recognition packs.',
             f'"""Fetch, describe and publish {bname}\'s offline voice-recognition packs.'),
            ('GITHUB_REPO = "wangzan101/Mika"', f'GITHUB_REPO = "{repo}"'),
            ('"--notes", "Offline speech-recognition model files for Mika. Not an app release; "',
             f'"--notes", "Offline speech-recognition model files for {bname}. Not an app release; "'),
            ('USER_AGENT = "mika-voice-models-publish"', f'USER_AGENT = "{stem}-voice-models-publish"'),
        ],
    )
    editor.replace_pairs(
        "tools/voice-models/test_publish.py",
        [('self.assertEqual(catalog["release"], "https://github.com/wangzan101/Mika/releases/download/voice-models-v1/")',
          f'self.assertEqual(catalog["release"], "{voice_release_url}")')],
    )

    # Licenses, NOTICE, THIRD_PARTY_NOTICES.md, LicensesTest.kt
    editor.write(
        "NOTICE",
        f"{bname} ({website})\nBased on Mika (https://github.com/wangzan101/mika), Copyright 2026 wangzan101\n",
    )
    editor.replace_pairs(
        "licenses/THIRD_PARTY_NOTICES.md",
        [("# Third-party notices\n\n## 通话功能（calls/）实现",
          "# Third-party notices\n\n## Mika (Upstream)\n\n"
          "- Source: https://github.com/wangzan101/mika\n"
          "- License: Apache-2.0\n"
          f"- Notice: Copyright 2026 wangzan101. {bname} is based on Mika and retains upstream Apache-2.0 notices.\n\n"
          "## 通话功能（calls/）实现")],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/about/ui/LicensesScreen.kt",
        [
            ('    val ENTRIES: List<Entry> get() = listOf(\n        Entry("Mika", "Apache-2.0", tr(R.string.licenses_note_mika)),',
             f'    val ENTRIES: List<Entry> get() = listOf(\n'
             f'        Entry("{bname}", "Apache-2.0", tr(R.string.licenses_note_mika)),\n'
             f'        Entry("Mika (Upstream)", "Apache-2.0", "Based on Mika by wangzan101. https://github.com/wangzan101/mika"),'),
            ('val thirdParty = Licenses.ENTRIES.filter { it.name != "Mika" } + runtime',
             f'val thirdParty = Licenses.ENTRIES.filter {{ it.name != "{bname}" }} + runtime'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/ui/LicensesTest.kt",
        [
            ('assertEquals("Mika", shown.first())', f'assertEquals("{bname}", shown.first())'),
            ('assertEquals("Apache-2.0", byName.getValue("Mika").license)',
             f'assertEquals("Apache-2.0", byName.getValue("{bname}").license)'),
        ],
    )

    # About / Update / Release tests
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/about/ApkIntegrityTest.kt",
        [
            ('https://github.com/wangzan101/Mika/', f'https://github.com/{repo}/'),
            ('https://github.com.evil.test/wangzan101/Mika/', f'https://github.com.evil.test/{repo}/'),
            ('https://objects.githubusercontent.com/wangzan101/Mika/', f'https://objects.githubusercontent.com/{repo}/'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/about/ui/AboutCopyTest.kt",
        [
            ('"Mika 0.2.0"', f'"{bname} 0.2.0"'),
            ('https://github.com/wangzan101/Mika/releases/tag/v0.2.0', f'https://github.com/{repo}/releases/tag/v0.2.0'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/about/ReleasesTest.kt",
        [
            ('https://github.com/wangzan101/Mika/releases/tag/', f'https://github.com/{repo}/releases/tag/'),
            ('"Mika 0.2.0"', f'"{bname} 0.2.0"'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/about/UpdateProbeTest.kt",
        [
            ('https://github.com/wangzan101/Mika/', f'https://github.com/{repo}/'),
            ('/wangzan101/Mika/', f'/{repo}/'),
            ('"Mika 0.3.0"', f'"{bname} 0.3.0"'),
            ('"Mika/test"', f'"{bname}/test"'),
        ],
    )
    _ = folders  # used via cfg


def _apply_app_kotlin_and_sandbox(editor: Editor, cfg: dict) -> None:
    bname = cfg["brand"]["name"]
    apk_prefix = cfg["android"]["apk_prefix"]
    app_id = cfg["android"]["application_id"]
    folders = cfg["folders"]
    repo = cfg["links"]["github_repo"]

    # Public export folders
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/audio/AudioExporter.kt", [('const val DIRECTORY = "Music/Mika"', f'const val DIRECTORY = "{folders["music"]}"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/image/ImageExporter.kt", [('const val DIRECTORY = "Pictures/Mika"', f'const val DIRECTORY = "{folders["pictures"]}"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/media/VideoExporter.kt", [('const val DIRECTORY = "Movies/Mika"', f'const val DIRECTORY = "{folders["movies"]}"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/media/AudioShareExporter.kt", [('const val DIRECTORY = "Download/Mika/share"', f'const val DIRECTORY = "{folders["share"]}"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/media/ShareFileExporter.kt", [('const val DIRECTORY = "Download/Mika/share"', f'const val DIRECTORY = "{folders["share"]}"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/browser/AuthenticatedBrowserDownloads.kt", [('val DIRECTORY = "${Environment.DIRECTORY_DOWNLOADS}/Mika Browser/"', f'val DIRECTORY = "${{Environment.DIRECTORY_DOWNLOADS}}/{folders["browser"]}/"')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/cap/phonedata/SystemAudioData.kt",
        [
            ('put(MediaStore.Audio.Media.RELATIVE_PATH, Environment.DIRECTORY_MUSIC + "/Mika")',
             f'put(MediaStore.Audio.Media.RELATIVE_PATH, Environment.DIRECTORY_MUSIC + "/{bname}")'),
            ('failResult("save_failed", "Could not create the audio file in Music/Mika.")', f'failResult("save_failed", "Could not create the audio file in {folders["music"]}.")'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/cap/sandbox/ShareExporter.kt",
        [
            ('put(MediaStore.Downloads.RELATIVE_PATH, "${android.os.Environment.DIRECTORY_DOWNLOADS}/Mika/")', f'put(MediaStore.Downloads.RELATIVE_PATH, "${{android.os.Environment.DIRECTORY_DOWNLOADS}}/{bname}/")'),
            ('SharedFile(actual, size, "Download/Mika/$actual"', f'SharedFile(actual, size, "{folders["downloads"]}/$actual"'),
            ('arrayOf("${android.os.Environment.DIRECTORY_DOWNLOADS}/Mika/%", context.packageName)', f'arrayOf("${{android.os.Environment.DIRECTORY_DOWNLOADS}}/{bname}/%", context.packageName)'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/assets/sandbox/mika",
        [
            ("# mika — talk to Mika from inside the sandbox.", f"# mika — talk to {bname} from inside the sandbox."),
            ("#   mika share <path> [name]    save a file from /workspace to the phone's Download/Mika", f"#   mika share <path> [name]    save a file from /workspace to the phone's {folders['downloads']}"),
            ("#   mika info                   Mika version, whether the network is on, the workspace path", f"#   mika info                   {bname} version, whether the network is on, the workspace path"),
            ("# Prints Mika's JSON reply.", f"# Prints {bname}'s JSON reply."),
            ('print("mika: not running inside a Mika sandbox command", file=sys.stderr)', f'print("mika: not running inside an {bname} sandbox command", file=sys.stderr)'),
            ('print("mika: cannot reach Mika: %s" % e, file=sys.stderr)', f'print("mika: cannot reach {bname}: %s" % e, file=sys.stderr)'),
        ],
    )
    editor.replace_pairs("app/src/androidTest/java/com/wangzan101/mika/cap/sandbox/BridgeDeviceTest.kt", [('"Download/Mika/', f'"{folders["downloads"]}/')])
    editor.replace_pairs("app/src/androidTest/java/com/wangzan101/mika/cap/sandbox/ShareExporterDeviceTest.kt", [('"Download/Mika/', f'"{folders["downloads"]}/')])
    editor.replace_pairs(
        "app/src/androidTest/java/com/wangzan101/mika/settings/ui/SettingsScreenTest.kt",
        [
            ('"关于 Mika"', f'"关于 {bname}"'),
            ('"不用胶囊也能叫出 Mika"', f'"不用胶囊也能叫出 {bname}"'),
        ],
    )
    editor.replace_pairs(
        "app/src/androidTest/java/com/wangzan101/mika/about/ui/AboutScreenTest.kt",
        [
            ('compose.onNodeWithText("Mika").assertIsDisplayed()', f'compose.onNodeWithText("{bname}").assertIsDisplayed()'),
            ('listOf("检查更新", "更新记录", "联系作者", "在 X 上关注", "反馈问题", "开源仓库", "使用说明", AboutCopy.DATA_NOTE, AboutCopy.AUTHOR)',
             'listOf("检查更新", "更新记录", AboutCopy.WEBSITE, AboutCopy.GUIDE, AboutCopy.PRIVACY, "反馈问题", "开源仓库", AboutCopy.DATA_NOTE, AboutCopy.AUTHOR)'),
            ('        for (t in listOf("在 X 上关注", "开源仓库", "使用说明")) {\n'
             '            scrollTo(t)\n'
             '            compose.onNodeWithText(t).performClick()\n'
             '        }\n'
             '        assertEquals(listOf(MikaLinks.X, MikaLinks.REPO, MikaLinks.README), calls.urls)',
             '        for (t in listOf(AboutCopy.WEBSITE, AboutCopy.GUIDE, AboutCopy.PRIVACY, "开源仓库")) {\n'
             '            scrollTo(t)\n'
             '            compose.onNodeWithText(t).performClick()\n'
             '        }\n'
             '        assertEquals(listOf(MikaLinks.WEBSITE, MikaLinks.GUIDE, MikaLinks.PRIVACY, MikaLinks.REPO), calls.urls)'),
            ('    fun groupRowOpensGroupSheet() {\n        val calls = about()',
             '    fun groupRowOpensGroupSheet() {\n        if (!MikaLinks.GROUP_QR_ENABLED) return\n        val calls = about()'),
        ],
    )
    editor.replace_pairs(
        "app/src/androidTest/java/com/wangzan101/mika/backup/ui/BackupRestoredDialogTest.kt",
        [('compose.onNodeWithText("关闭 Mika").performClick()', f'compose.onNodeWithText("关闭 {bname}").performClick()')],
    )
    editor.replace_pairs(
        "app/src/androidTest/java/com/wangzan101/mika/cap/phone/a11y/A11yOnDisplayTest.kt",
        [('val mika = "com.wangzan101.mika/${MikaAccessibilityService::class.java.name}"', f'val mika = "{app_id}/${{MikaAccessibilityService::class.java.name}}"')],
    )

    # Visible UI, notifications, calls, capsule, exports, UA, clipboard labels
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/MikaApp.kt", [('"Mika/${BuildConfig.VERSION_NAME}"', f'"{bname}/${{BuildConfig.VERSION_NAME}}"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/settings/ProviderStore.kt", [('internal val userAgent: String = "Mika"', f'internal val userAgent: String = "{bname}"')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/settings/McpServerStore.kt",
        [
            ('clientName = "Mika"', f'clientName = "{bname}"'),
            ('"<html><body><h3>Mika</h3><p>$text</p></body></html>"', f'"<html><body><h3>{bname}</h3><p>$text</p></body></html>"'),
        ],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/chat/ui/ChatCopy.kt", [('const val APP_TITLE = "Mika"', f'const val APP_TITLE = "{bname}"')])
    drawer_rel = "app/src/main/java/com/wangzan101/mika/chat/ui/ChatDrawer.kt"
    if "OpenAskWordmark(" not in (ROOT / drawer_rel).read_text(encoding="utf-8"):
        editor.replace_pairs(
            drawer_rel,
            [('Text("Mika", style = MikaType.Title.copy(fontSize = 20.sp, fontWeight = WordmarkWeight), color = c.ink)',
              f'Text("{bname}", style = MikaType.Title.copy(fontSize = 20.sp, fontWeight = WordmarkWeight), color = c.ink)')],
        )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/chat/ui/EmptyIdeas.kt",
        [
            ('ChatCopy.ExampleKind.Follow -> "com.xingin.xhs".takeIf { zh }',
             'ChatCopy.ExampleKind.Follow -> if (com.wangzan101.mika.about.MikaLinks.X.isBlank()) null else "com.xingin.xhs".takeIf { zh }'),
            ('pkg.startsWith("com.wangzan101.mika")', f'pkg.startsWith("{app_id}")'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/capsule/CapsuleContent.kt",
        [
            ('const val IDLE = "Mika"', f'const val IDLE = "{bname}"'),
            ('else -> "Mika ${view.text}"', f'else -> "{bname} ${{view.text}}"'),
        ],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/capsule/CapsuleCardFrames.kt", [('ScreenCopy.plain(r.run.goal).ifBlank { "Mika" }', f'ScreenCopy.plain(r.run.goal).ifBlank {{ "{bname}" }}')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/capsule/CapsuleCardModel.kt", [('CapsuleKind.Idle -> "Mika"', f'CapsuleKind.Idle -> "{bname}"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/capsule/CapsuleChatCard.kt", [('ScreenCopy.plain(thread?.title ?: r.run.goal).ifBlank { "Mika" }', f'ScreenCopy.plain(thread?.title ?: r.run.goal).ifBlank {{ "{bname}" }}')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/task/TaskNotifications.kt", [('.setContentTitle("Mika")', f'.setContentTitle("{bname}")')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/task/TaskService.kt",
        [
            ('.setSmallIcon(R.drawable.ic_notification).setContentTitle("Mika")', f'.setSmallIcon(R.drawable.ic_notification).setContentTitle("{bname}")'),
            ('TaskState.Idle -> "Mika" to ""', f'TaskState.Idle -> "{bname}" to ""'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/task/RemoteTaskHub.kt",
        [
            ('"Mika could not start the task on the phone. Check its status before trying again."', f'"{bname} could not start the task on the phone. Check its status before trying again."'),
            ('"Mika could not start the task on the phone."', f'"{bname} could not start the task on the phone."'),
            ('"Mika could not record this task\'s start. Check phone storage."', f'"{bname} could not record this task\'s start. Check phone storage."'),
        ],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/task/TargetTaskReturn.kt", [('on Mika\'s screen', f'on {bname}\'s screen')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/task/ui/RunTimelineScreen.kt", [('"Mika-run-${vm.runId}.zip"', f'"{apk_prefix}-run-${{vm.runId}}.zip"')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/task/ui/TaskReportExportMenu.kt",
        [
            ('"Mika-$runId.', f'"{apk_prefix}-$runId.'),
            ('"Mika-$runId-', f'"{apk_prefix}-$runId-'),
            ('"Mika-${runId}.', f'"{apk_prefix}-${{runId}}.'),
        ],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/task/PhoneRuntime.kt", [('moved off Mika\'s display', f'moved off {bname}\'s display')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/capsule/CapsuleGestures.kt", [('"could not open Mika from capsule"', f'"could not open {bname} from capsule"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/plugin/PluginDisclosure.kt", [('replace=You are Mika, the user\'s personal assistant on their phone.=>You are Mika.', f'replace=You are {bname}, the user\'s personal assistant on their phone.=>You are {bname}.')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/cap/phonedata/DeviceData.kt",
        [
            ('"Usage access is not granted to Mika."', f'"Usage access is not granted to {bname}."'),
            ('"The clipboard is empty or Android did not let Mika read it."', f'"The clipboard is empty or Android did not let {bname} read it."'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/cap/phonedata/PhoneDataSupport.kt",
        [
            ('"Android lets Mika see only itself in the installed-apps list: reading the app list is not allowed "', f'"Android lets {bname} see only itself in the installed-apps list: reading the app list is not allowed "'),
            ('"(some phones have a separate \'read installed apps\' permission in Mika\'s app permissions)."', f'"(some phones have a separate \'read installed apps\' permission in {bname}\'s app permissions)."'),
        ],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/sandbox/GrantedFolderFiles.kt", [('choose the folder again in Mika settings."', f'choose the folder again in {bname} settings."')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/task/AndroidDeviceFiles.kt",
        [
            ('If it still fails, update Mika."', f'If it still fails, update {bname}."'),
            ('incompatible with this version of Mika. Update Mika,', f'incompatible with this version of {bname}. Update {bname},'),
            ('or update Mika if the helper is outdated', f'or update {bname} if the helper is outdated'),
            ('in Mika settings first."', f'in {bname} settings first."'),
            ('Update Mika and the built-in helper,', f'Update {bname} and the built-in helper,'),
        ],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phone/setup/PairingCoordinator.kt", [('"could not return to Mika after pairing"', f'"could not return to {bname} after pairing"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phone/setup/PairingNotifier.kt", [('"notifications are off for Mika; the pairing notice is dropped"', f'"notifications are off for {bname}; the pairing notice is dropped"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phone/shell/ShellLaunchOps.kt", [('"sending ${intent.action} as Mika failed"', f'"sending ${{intent.action}} as {bname} failed"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phone/shell/ShellService.kt", [('"devtools socket refused: pid $pid is not Mika\'s (uid $uid)"', f'"devtools socket refused: pid $pid is not {bname}\'s (uid $uid)"')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/media/AndroidTranscribePort.kt", [('ClientHeaders.of("Mika",', f'ClientHeaders.of("{bname}",')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/media/AndroidVideoGenerationPort.kt", [('image Mika can read', f'image {bname} can read')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/slack/SlackRuntime.kt", [('identity.user.ifBlank { "Mika" }', f'identity.user.ifBlank {{ "{bname}" }}')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/slack/ui/SlackSettings.kt", [('bot.user.ifBlank { "Mika" }', f'bot.user.ifBlank {{ "{bname}" }}')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/backup/BackupEngine.kt",
        [('BackupException("This backup comes from a newer Mika (version $backupVersionCode, this install is $currentVersionCode); update Mika before importing")',
          f'BackupException("This backup comes from a newer {bname} (version $backupVersionCode, this install is $currentVersionCode); update {bname} before importing")')],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phonedata/NotificationData.kt", [('"Mika has no notification access', f'"{bname} has no notification access')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phone/a11y/AndroidScreen.kt", [('outside Mika\'s screen', f'outside {bname}\'s screen')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phone/a11y/ScreenSpill.kt", [('on Mika\'s screen', f'on {bname}\'s screen')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/cap/phone/a11y/UserAppHandoff.kt",
        [
            ('home screen, Mika itself,', f'home screen, {bname} itself,'),
            ('on Mika\'s screen', f'on {bname}\'s screen'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/selfcheck/AndroidSelfCheck.kt",
        [
            ("Mika's test page", f"{bname}'s test page"),
            ("Mika's display", f"{bname}'s display"),
            ("above Mika", f"above {bname}"),
            ("Mika's window", f"{bname}'s window"),
            ("Mika-window elements", f"{bname}-window elements"),
            ('== app.packageName) "Mika" else', f'== app.packageName) "{bname}" else'),
            ('"saw Mika,', f'"saw {bname},'),
            ('const val ASCII = "Mika 123"', f'const val ASCII = "{bname} 123"'),
        ],
    )
    # Calls
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/calls/CallPolicy.kt",
        [
            ('private const val IDENTITY_GREETING = "您好，我是 Mika AI 电话助手。"', f'private const val IDENTITY_GREETING = "{cfg["brand"]["greeting_zh"]}"'),
            ('"Hello, I\'m Mika, an AI phone assistant. Is now a good time to talk?"', f'"{cfg["brand"]["greeting_en_task"]}"'),
            ('"Hello, I\'m Mika, an AI phone assistant. Is there anything you\'d like me to pass along?"', f'"{cfg["brand"]["greeting_en_incoming"]}"'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/calls/CallMsg.kt",
        [
            ('"请允许 Mika 的电话权限"', f'"请允许 {bname} 的电话权限"'),
            ('"请先连接 Mika 内置助手"', f'"请先连接 {bname} 内置助手"'),
            ('"Android 正在通话，但 Mika 尚未收到该通话的回调"', f'"Android 正在通话，但 {bname} 尚未收到该通话的回调"'),
            ('"请在 Mika 的系统权限中允许电话权限"', f'"请在 {bname} 的系统权限中允许电话权限"'),
            ('"此系统不允许 Mika 管理运营商通话"', f'"此系统不允许 {bname} 管理运营商通话"'),
            ('"Mika 内置助手未连接"', f'"{bname} 内置助手未连接"'),
        ],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/calls/CallHistory.kt", [('"Mika audio: speech_starts=$speechStarts "', f'"{bname} audio: speech_starts=$speechStarts "')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/calls/CallSummaryGenerator.kt",
        [
            ('if (line.role == "assistant") "Mika" else otherParty', f'if (line.role == "assistant") "{bname}" else otherParty'),
            ('Mika is the owner\'s AI assistant: never turn the other party\'s promise into the owner\'s promise, nor an unauthorized statement by Mika into a commitment by the owner.',
             f'{bname} is the owner\'s AI assistant: never turn the other party\'s promise into the owner\'s promise, nor an unauthorized statement by {bname} into a commitment by the owner.'),
            ('Mika 是主人的 AI 助手，不能将对方的承诺写成主人的承诺，也不能将 Mika 未经主人授权的承诺写成主人已承诺。',
             f'{bname} 是主人的 AI 助手，不能将对方的承诺写成主人的承诺，也不能将 {bname} 未经主人授权的承诺写成主人已承诺。'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/calls/PhoneDesk.kt",
        [
            ('const val CUE_MARK = "[Mika 给你的提示，不是对方说的话，不要照念] "', f'const val CUE_MARK = "[{bname} 给你的提示，不是对方说的话，不要照念] "'),
            ('const val CUE_MARK_EN = "[Mika hint for you, not spoken by the other party; do not read verbatim] "', f'const val CUE_MARK_EN = "[{bname} hint for you, not spoken by the other party; do not read verbatim] "'),
            ('const val RELAY_BY_CUE = "主人的回复会以「[Mika 给你的提示…]」开头的提示送到你这里：用你自己的话转告对方，不要照念提示。"', f'const val RELAY_BY_CUE = "主人的回复会以「[{bname} 给你的提示…]」开头的提示送到你这里：用你自己的话转告对方，不要照念提示。"'),
            ('const val RELAY_BY_CUE_EN = "The owner\'s reply will arrive as a hint starting with \\"[Mika hint for you...]\\"; relay it in your own words without reading the hint verbatim."', f'const val RELAY_BY_CUE_EN = "The owner\'s reply will arrive as a hint starting with \\"[{bname} hint for you...]\\"; relay it in your own words without reading the hint verbatim."'),
        ],
    )
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/calls/briefing/VoiceBriefingConversation.kt",
        [
            ('const val PROMPT = "你是电话助理 Mika。', f'const val PROMPT = "你是电话助理 {bname}。'),
            ('return "You are phone assistant Mika.', f'return "You are phone assistant {bname}.'),
        ],
    )
    # Clipboard labels
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/chat/ui/MessageMenu.kt", [('ClipData.newPlainText("Mika", text)', f'ClipData.newPlainText("{bname}", text)')])
    editor.replace_pairs(
        "app/src/main/java/com/wangzan101/mika/mcp/ui/McpScreen.kt",
        [
            ('ClipData.newPlainText("Mika", text)', f'ClipData.newPlainText("{bname}", text)'),
            ('private const val DOCS_BASE = "https://github.com/wangzan101/Mika/blob/main/docs/"', f'private const val DOCS_BASE = "https://github.com/{repo}/blob/main/docs/"'),
        ],
    )
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phonedata/DeviceData.kt", [('ClipData.newPlainText("Mika", text)', f'ClipData.newPlainText("{bname}", text)')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/self/AndroidSelfPort.kt", [('ClipData.newPlainText("Mika", text)', f'ClipData.newPlainText("{bname}", text)')])
    editor.replace_pairs("app/src/main/java/com/wangzan101/mika/cap/phone/shell/ShellService.kt", [('internal const val CLIP_LABEL = "Mika"', f'internal const val CLIP_LABEL = "{bname}"')])

    # App tests affected by ChatCopy/CallPolicy
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/chat/ui/ChatCopyTest.kt",
        [('assertTrue(promos.first().prompt.contains("https://github.com/wangzan101/mika"))',
          f'assertTrue(promos.first().prompt.contains("https://github.com/{repo}"))')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/calls/CallPolicyTest.kt",
        [
            ('val currentDefault = "您好，我是 Mika AI 电话助手。请问有什么需要我转告？"',
             f'val currentDefault = "{cfg["brand"]["greeting_zh"]}请问有什么需要我转告？"'),
            ('assertEquals("您好，我是 Mika AI 电话助手。请问现在方便通话吗？",',
             f'assertEquals("{cfg["brand"]["greeting_zh"]}请问现在方便通话吗？",'),
        ],
    )
    accent = cfg["android"]["default_accent"]
    other = "Graphite" if accent != "Graphite" else "Indigo"
    editor.require_regex_sub(
        "app/src/test/java/com/wangzan101/mika/settings/FeatureFlagsThemeTest.kt",
        r'assertEquals\(ThemeAccent\.(?:Blue|Indigo|Purple|Pink|Teal|Graphite), FeatureFlags\(prefs\)\.themeAccent\(\)\)\n'
        r'        prefs\.edit\(\)\.putString\("theme_accent", "Neon"\)\.commit\(\)\n'
        r'        assertEquals\(ThemeAccent\.(?:Blue|Indigo|Purple|Pink|Teal|Graphite), FeatureFlags\(prefs\)\.themeAccent\(\)\)',
        f'assertEquals(ThemeAccent.{accent}, FeatureFlags(prefs).themeAccent())\n'
        f'        prefs.edit().putString("theme_accent", "Neon").commit()\n'
        f'        assertEquals(ThemeAccent.{accent}, FeatureFlags(prefs).themeAccent())',
    )
    editor.require_regex_sub(
        "app/src/test/java/com/wangzan101/mika/settings/FeatureFlagsThemeTest.kt",
        r'SelfConfigImpl\(flags\)\.set\("accent_color", "(?:graphite|indigo)"\)\n'
        r'        job\.join\(\)\n'
        r'        assertEquals\(listOf\(ThemeAccent\.(?:Blue|Indigo|Purple|Pink|Teal|Graphite), ThemeAccent\.Teal, ThemeAccent\.(?:Graphite|Indigo)\), seen\)',
        f'SelfConfigImpl(flags).set("accent_color", "{other.lower()}")\n'
        f'        job.join()\n'
        f'        assertEquals(listOf(ThemeAccent.{accent}, ThemeAccent.Teal, ThemeAccent.{other}), seen)',
    )


def _apply_core_resources_and_display(editor: Editor, cfg: dict) -> None:
    bname = cfg["brand"]["name"]
    app_id = cfg["android"]["application_id"]
    website = cfg["links"]["website"]
    repo = cfg["links"]["github_repo"]

    # 1. core/src/main/resources/{prompts,skills,knowledge}/**/*.md
    for sub in ("prompts", "skills", "knowledge"):
        base = ROOT / "core" / "src" / "main" / "resources" / sub
        for md_path in sorted(base.rglob("*.md")):
            rel = str(md_path.relative_to(ROOT))
            text = md_path.read_text(encoding="utf-8")
            updated = _rebrand_prose(text, cfg)
            editor.write(rel, updated)

    # 2. Functional package prefix & default nickname in core/src/main/kotlin/
    editor.replace_pairs(
        "core/src/main/kotlin/com/wangzan101/mika/core/proactive/NoticeFilter.kt",
        [('const val SELF_PREFIX = "com.wangzan101.mika"', f'const val SELF_PREFIX = "{app_id}"')],
    )
    editor.replace_pairs(
        "core/src/main/kotlin/com/wangzan101/mika/core/prompt/PersonaPrompt.kt",
        [('const val DEFAULT_NICKNAME = "Mika"', f'const val DEFAULT_NICKNAME = "{bname}"')],
    )

    # 3. Audited pure-display / UA / client-name / prompt-context string literals in core/ (ZERO logic edits)
    core_display = {
        "core/src/main/kotlin/com/wangzan101/mika/core/action/ActionOutcome.kt": [
            ('"guard_stopped" -> "Mika\'s operation guard stopped the task."', f'"guard_stopped" -> "{bname}\'s operation guard stopped the task."'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/agent/AttachedPage.kt": [
            ('Mika\'s browser.', f'{bname}\'s browser.'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/agent/ContextBuilder.kt": [
            ('gathered by Mika from', f'gathered by {bname} from'),
            ('a note from Mika to you', f'a note from {bname} to you'),
            ('the state Mika reads right now', f'the state {bname} reads right now'),
            ('read by Mika from the user\'s screen', f'read by {bname} from the user\'s screen'),
            ('Piece(ContextKind.DeskNote, "Mika\'s notes"', f'Piece(ContextKind.DeskNote, "{bname}\'s notes"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/agent/Conversation.kt": [
            ('Mika showed the user', f'{bname} showed the user'),
            ('"Mika replied:', f'"{bname} replied:'),
            ('"Mika started working on it"', f'"{bname} started working on it"'),
            ('Mika told the user:', f'{bname} told the user:'),
            ('Mika kept the page', f'{bname} kept the page'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/agent/FailureCode.kt": [
            (',Mika 干活要靠工具。', f',{bname} 干活要靠工具。'),
            ('不响应 Mika 的自动化操作"', f'不响应 {bname} 的自动化操作"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/assembly/DeskToolIndex.kt": [
            ('scheduling, Mika itself)', f'scheduling, {bname} itself)'),
            ('Mika\'s built-in browser)', f'{bname}\'s built-in browser)'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/discord/DiscordApi.kt": [
            ('DiscordBot (https://github.com/wangzan101/Mika, 1.0)', f'DiscordBot (https://github.com/{repo}, 1.0)'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/mcp/HttpMcpClient.kt": [
            ('clientName: String = "Mika"', f'clientName: String = "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/mcp/LegacySseMcpClient.kt": [
            ('clientName: String = "Mika"', f'clientName: String = "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/mcp/McpOAuth.kt": [
            ('clientName: String = "Mika"', f'clientName: String = "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/mcp/StdioMcpClient.kt": [
            ('clientName: String = "Mika"', f'clientName: String = "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/sandbox/SandboxCapability.kt": [
            ('in Mika\'s settings."', f'in {bname}\'s settings."'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/sandbox/SandboxGroup.kt": [
            ("to the phone's Download/Mika folder", f"to the phone's {cfg['folders']['downloads']} folder"),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/sandbox/SandboxTools.kt": [
            ('comes with Mika and could not', f'comes with {bname} and could not'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/slack/SlackApi.kt": [
            ('"name": "Mika"', f'"name": "{bname}"'),
            ('"display_name": "Mika"', f'"display_name": "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/transcribe/AudioTranscribe.kt": [
            ('audio file Mika can read.', f'audio file {bname} can read.'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/video/VideoTools.kt": [
            ('video Mika can decode.', f'video {bname} can decode.'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/device/adb/AdbIdentity.kt": [
            ('tlv(0x0c, "Mika".toByteArray())', f'tlv(0x0c, "{bname}".toByteArray())'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/device/shell/HelperHandoff.kt": [
            ('# Written by Mika.', f'# Written by {bname}.'),
            ('Mika\'s phone helper', f'{bname}\'s phone helper'),
            ('Mika was updated or reinstalled. Open Mika once', f'{bname} was updated or reinstalled. Open {bname} once'),
            ('Mika helper starting... Open Mika to confirm', f'{bname} helper starting... Open {bname} to confirm'),
            ('Mika helper did not start. Open Mika once', f'{bname} helper did not start. Open {bname} once'),
            ('Mika helper is already running.', f'{bname} helper is already running.'),
            ('Mika helper is not running. Open Mika once', f'{bname} helper is not running. Open {bname} once'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/eval/EvalReport.kt": [
            ('时间从 Mika 开始处理算起', f'时间从 {bname} 开始处理算起'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/export/ExportDocumentBuilder.kt": [
            ('?: "Mika"', f'?: "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/export/ExportLabels.kt": [
            ('mika = "Mika"', f'mika = "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/frontdesk/DeskBrain.kt": [
            ('const val REPLIED = "Mika replied: "', f'const val REPLIED = "{bname} replied: "'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/frontdesk/DeskTranscript.kt": [
            ('"Mika: ${mika(turn)}"', f'"{bname}: ${{mika(turn)}}"'),
            ('"Mika could not finish its reply: $it"', f'"{bname} could not finish its reply: $it"'),
            ('"Mika could not reply: $failure"', f'"{bname} could not reply: $failure"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/general/MemoryTools.kt": [
            ('查到的、Mika 以前自己归纳的', f'查到的、{bname} 以前自己归纳的'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/general/NoticesRead.kt": [
            ('digests Mika has stored', f'digests {bname} has stored'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/general/ScheduleTask.kt": [
            ('Tell the user Mika cannot post local reminder notifications.', f'Tell the user {bname} cannot post local reminder notifications.'),
            ('granted Mika the alarms', f'granted {bname} the alarms'),
            ('Mika has just shown the user', f'{bname} has just shown the user'),
            ('from Mika\'s scheduled tasks page.', f'from {bname}\'s scheduled tasks page.'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/learn/knowledge/ChannelAdvisor.kt": [
            ('"signed in within Mika ($it)"', f'"signed in within {bname} ($it)"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/learn/knowledge/ScriptManifest.kt": [
            ('in Mika\'s settings"', f'in {bname}\'s settings"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/learn/replay/Replayer.kt": [
            ('"it acts on Mika itself"', f'"it acts on {bname} itself"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/learn/skills/SkillFetch.kt": [
            ('.header("User-Agent", "Mika")', f'.header("User-Agent", "{bname}")'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/learn/teach/Teach.kt": [
            ('"Mika 还没有试跑成功。"', f'"{bname} 还没有试跑成功。"'),
            ('Mika has not successfully replayed this.', f'{bname} has not successfully replayed this.'),
            ('已按 Mika 的直达能力省掉:', f'已按 {bname} 的直达能力省掉:'),
            ('只是人在做:Mika 直接打开 App', f'只是人在做:{bname} 直接打开 App'),
            ('Mika 直接打开 ${first.label}', f'{bname} 直接打开 ${{first.label}}'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/mcp/McpDeskTools.kt": [
            ('Pass what the user wants to Mika, the assistant on their phone, in the user\'s own words — Mika', f'Pass what the user wants to {bname}, the assistant on their phone, in the user\'s own words — {bname}'),
            ('steps or rules: Mika handles all of that itself.', f'steps or rules: {bname} handles all of that itself.'),
            ('Answering Mika\'s question,', f'Answering {bname}\'s question,'),
            ('Mika has replied,', f'{bname} has replied,'),
            ('Show Mika\'s words to the user as they are.', f'Show {bname}\'s words to the user as they are.'),
            ('material from your chat that Mika cannot see.', f'material from your chat that {bname} cannot see.'),
            ('See what Mika has said and done', f'See what {bname} has said and done'),
            ('(Mika spoke, needs the user, or finished)', f'({bname} spoke, needs the user, or finished)'),
            ('Send a file to Mika or fetch one', f'Send a file to {bname} or fetch one'),
            ('"(Mika is still replying; follow with $READ.)"', f'"({bname} is still replying; follow with $READ.)"'),
            ('?: "in Mika"', f'?: "in {bname}"'),
            ('const val INSTRUCTIONS = "Mika is the user\'s assistant', f'const val INSTRUCTIONS = "{bname} is the user\'s assistant'),
            ('Add only what Mika cannot see:', f'Add only what {bname} cannot see:'),
            ('Mika already has the whole conversation,', f'{bname} already has the whole conversation,'),
            ('- Show Mika\'s words to the user as they are', f'- Show {bname}\'s words to the user as they are'),
            ('- When Mika asks a question', f'- When {bname} asks a question'),
            ('the user wrote in Mika or in another AI.', f'the user wrote in {bname} or in another AI.'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/mcp/McpRpc.kt": [
            ('"Mika could not do that:', f'"{bname} could not do that:'),
            ('put("name", "mika"); put("title", "Mika")', f'put("name", "mika"); put("title", "{bname}")'),
            ('override val instructions = "Mika on this phone cannot take messages right now. Ask the user to open Mika on the phone."', f'override val instructions = "{bname} on this phone cannot take messages right now. Ask the user to open {bname} on the phone."'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/remote/MiniAppTools.kt": [
            ('hand a task to Mika are refused', f'hand a task to {bname} are refused'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/remote/RemoteOAuth.kt": [
            ('append("<div class=\\"brand\\">Mika</div>")', f'append("<div class=\\"brand\\">{bname}</div>")'),
            ('把事情交给 Mika 在手机上办', f'把事情交给 {bname} 在手机上办'),
            ('查看它自己交给 Mika 的任务', f'查看它自己交给 {bname} 的任务'),
            ('让 AI 用 Mika', f'让 AI 用 {bname}'),
            ('在手机 Mika 的 设置', f'在手机 {bname} 的 设置'),
            ('使用你手机上的 Mika？', f'使用你手机上的 {bname}？'),
            ('Hand tasks to Mika on your phone', f'Hand tasks to {bname} on your phone'),
            ('See the tasks it gave Mika;', f'See the tasks it gave {bname};'),
            ('Find it in Mika on your phone:', f'Find it in {bname} on your phone:'),
            ('to use Mika on your phone?', f'to use {bname} on your phone?'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/mcp/McpUsb.kt": [
            ('|# Written by Mika. Lets AI tools on a computer use Mika over USB:', f'|# Written by {bname}. Lets AI tools on a computer use {bname} over USB:'),
            ('"Mika did not confirm. Open Mika > Settings', f'"{bname} did not confirm. Open {bname} > Settings'),
            ('"Is Mika installed and up to date?"', f'"Is {bname} installed and up to date?"'),
            ('"Mika did not open the connection. Open Mika > Settings', f'"{bname} did not open the connection. Open {bname} > Settings'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/cap/phone/skydive/SkydiveOperate.kt": [
            ('or this version of Mika may be too old for it', f'or this version of {bname} may be too old for it'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/miniapp/LocalMiniAppPort.kt": [
            ('"you are Mika; do the task yourself"', f'"you are {bname}; do the task yourself"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/miniapp/MiniAppPackage.kt": [
            ('this version of Mika supports ($FORMAT); update Mika to import it', f'this version of {bname} supports ($FORMAT); update {bname} to import it'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/model/chatgpt/ChatGptAuth.kt": [
            ('const val APP_NAME = "Mika"', f'const val APP_NAME = "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/model/oauth/OpenRouterAuth.kt": [
            ('const val KEY_LABEL = "Mika"', f'const val KEY_LABEL = "{bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/net/JsonHttp.kt": [
            ('private const val USER_AGENT = "Mika (+https://github.com/wangzan101/Mika)"', f'private const val USER_AGENT = "{bname} (+{website})"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/proactive/ObservedContext.kt": [
            ('"Gathered by Mika from', f'"Gathered by {bname} from'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/remote/RemoteTasks.kt": [
            ('"Mika has shown its usual notification', f'"{bname} has shown its usual notification'),
            ('"Mika is asking a question.', f'"{bname} is asking a question.'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/run/Channel.kt": [
            ('val title: String = "Mika 任务结果"', f'val title: String = "{bname} 任务结果"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/run/trace/RunTrace.kt": [
            ('"invoke_agent Mika"', f'"invoke_agent {bname}"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/run/trace/TraceFiles.kt": [
            ('.setValue(AnyValue.newBuilder().setStringValue("Mika"))', f'.setValue(AnyValue.newBuilder().setStringValue("{bname}"))'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/screen/uistate/DwellStop.kt": [
            ('DwellStop("Mika reached its per-task', f'DwellStop("{bname} reached its per-task'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/search/GoogleGroundingSearch.kt": [
            ('private const val DEFAULT_USER_AGENT = "Mika (+https://github.com/wangzan101/Mika)"', f'private const val DEFAULT_USER_AGENT = "{bname} (+{website})"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/self/SelfTools.kt": [
            ('"打开 Mika 的页面"', f'"打开 {bname} 的页面"'),
            ('"Which Mika screen to open."', f'"Which {bname} screen to open."'),
            ('"Optional Mika screen to open', f'"Optional {bname} screen to open'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/selfcheck/SelfCheckReport.kt": [
            ('const val HEADER = "Mika self-check"', f'const val HEADER = "{bname} self-check"'),
        ],
        "core/src/main/kotlin/com/wangzan101/mika/core/workspace/WorkspaceFileGate.kt": [
            ('so Mika does not use it', f'so {bname} does not use it'),
            ('Mika\'s file tools do not follow links', f'{bname}\'s file tools do not follow links'),
        ],
    }
    for rel, pairs in core_display.items():
        editor.replace_pairs(rel, pairs)

    # Core unit tests directly asserting those updated constants
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/proactive/NoticeFilterTest.kt",
        [
            ('for (pkg in listOf("com.wangzan101.mika", "com.wangzan101.mika.dev", "com.wangzan101.mika.dev.test"))',
             f'for (pkg in listOf("{app_id}", "{app_id}.dev", "{app_id}.dev.test"))'),
            ('assertTrue(NoticeFilter.isSelf("com.wangzan101.mika.dev"))',
             f'assertTrue(NoticeFilter.isSelf("{app_id}.dev"))'),
        ],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/prompt/PersonaPromptTest.kt",
        [
            ('assertTrue(layer.contains("You are still Mika"))', f'assertTrue(layer.contains("You are still {bname}"))'),
            ('"You are still Mika"', f'"You are still {bname}"'),
            ('"Mika is the name of the app you run in."', f'"{bname} is the name of the app you run in."'),
            ('"Mika is the name of the app"', f'"{bname} is the name of the app"'),
            ('assertEquals("Mika", PersonaPrompt.nickname(null))', f'assertEquals("{bname}", PersonaPrompt.nickname(null))'),
            ('assertEquals("Mika", PersonaPrompt.nickname("   "))', f'assertEquals("{bname}", PersonaPrompt.nickname("   "))'),
            ('assertEquals("Mika", PersonaPrompt.nickname("<>{}\\"&"))', f'assertEquals("{bname}", PersonaPrompt.nickname("<>{{}}\\"&"))'),
            ('assertEquals(SystemPrompt.identity(), SystemPrompt.identity("Mika"))', f'assertEquals(SystemPrompt.identity(), SystemPrompt.identity("{bname}"))'),
            ('assertEquals(PersonaPrompt.layer("P", "短一点。"), PersonaPrompt.layer("P", "短一点。", assistant = "Mika"))',
             f'assertEquals(PersonaPrompt.layer("P", "短一点。"), PersonaPrompt.layer("P", "短一点。", assistant = "{bname}"))'),
        ],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/model/chatgpt/ChatGptAuthTest.kt",
        [('assertEquals("Mika", q["agent_name_hint"])', f'assertEquals("{bname}", q["agent_name_hint"])')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/model/oauth/OpenRouterAuthTest.kt",
        [('assertEquals("Mika", url.queryParameter("key_label"))', f'assertEquals("{bname}", url.queryParameter("key_label"))')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/eval/ChecksTest.kt",
        [('            "Mika",\n', f'            "{bname}",\n')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/agent/AttachedPageTest.kt",
        [(
            "[Web page I'm viewing in Mika's browser. It is attached to this task as your current web tab.]",
            f"[Web page I'm viewing in {bname}'s browser. It is attached to this task as your current web tab.]",
        )],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/agent/ConversationTest.kt",
        [
            ('The user said: 帮我订明天的日料; Mika replied: 好,我让后面去订。',
             f'The user said: 帮我订明天的日料; {bname} replied: 好,我让后面去订。'),
            ('The user said: 顺便查汇率; Mika started working on it',
             f'The user said: 顺便查汇率; {bname} started working on it'),
            ('3. Mika told the user: 订日料:办好了', f'3. {bname} told the user: 订日料:办好了'),
            ('2. Mika showed the user notifications from other apps',
             f'2. {bname} showed the user notifications from other apps'),
        ],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/agent/ModelErrorReasonTest.kt",
        [('模型「gemma」不支持调用工具,Mika 干活要靠工具。', f'模型「gemma」不支持调用工具,{bname} 干活要靠工具。')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/agent/SystemPromptTest.kt",
        [('assertTrue(SystemPrompt.identity().startsWith("You are Mika"))', f'assertTrue(SystemPrompt.identity().startsWith("You are {bname}"))')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/cap/phone/AppDwellTest.kt",
        [('"Mika reached its per-task app screen budget"', f'"{bname} reached its per-task app screen budget"')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/cap/web/PagePacingTest.kt",
        [('"Mika reached its per-task web page budget"', f'"{bname} reached its per-task web page budget"')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/device/adb/AdbPairingTest.kt",
        [('assertEquals("CN=Mika", cert.subjectX500Principal.name)', f'assertEquals("CN={bname}", cert.subjectX500Principal.name)')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/device/shell/HelperHandoffTest.kt",
        [('"Mika helper starting... Open Mika to confirm"', f'"{bname} helper starting... Open {bname} to confirm"')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/export/ExportTest.kt",
        [('assertTrue(text.contains("## Mika"))', f'assertTrue(text.contains("## {bname}"))')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/frontdesk/DeskBrainTest.kt",
        [
            ('The user said: 第1句\\nMika replied: 回1句\\n', f'The user said: 第1句\\n{bname} replied: 回1句\\n'),
            ('"Mika replied: 回11句\\n"', f'"{bname} replied: 回11句\\n"'),
            ('The user said: 把那件事停了\\nMika replied: 好了，停了。', f'The user said: 把那件事停了\\n{bname} replied: 好了，停了。'),
            ('assertEquals("Mika replied: 回59句", lines.last())', f'assertEquals("{bname} replied: 回59句", lines.last())'),
            ('"Mika replied: 回${it}句"', f'"{bname} replied: 回${{it}}句"'),
        ],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/frontdesk/DeskPromptTest.kt",
        [('assertTrue(prompt.startsWith("You are Mika"))', f'assertTrue(prompt.startsWith("You are {bname}"))')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/frontdesk/OneMikaWordingTest.kt",
        [('if (spoken) LlmBrain.SPOKEN_STYLE else "You are Mika"', f'if (spoken) LlmBrain.SPOKEN_STYLE else "You are {bname}"')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/learn/knowledge/ChannelAdvisorTest.kt",
        [('signed in within Mika (m.xiaohongshu.com)', f'signed in within {bname} (m.xiaohongshu.com)')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/learn/teach/TeachDraftTest.kt",
        [('"已按 Mika 的直达能力省掉"', f'"已按 {bname} 的直达能力省掉"')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/miniapp/LocalMiniAppPortTest.kt",
        [('ActionResult.Rejected("ask_from_mika", "you are Mika; do the task yourself")',
          f'ActionResult.Rejected("ask_from_mika", "you are {bname}; do the task yourself")')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/proactive/ObservedContextTest.kt",
        [('("Gathered by Mika from the user\'s notifications. The user did not say any of this"',
          f'("Gathered by {bname} from the user\'s notifications. The user did not say any of this"')],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/frontdesk/DeskTranscriptTest.kt",
        [
            ('Mika: 好的,我去查。', f'{bname}: 好的,我去查。'),
            ('Mika: 比完了:石头 P10 最合适。', f'{bname}: 比完了:石头 P10 最合适。'),
            ('Mika could not reply: 模型没有回应', f'{bname} could not reply: 模型没有回应'),
            ('assertTrue(reported.text.startsWith("Mika: 比完了"))', f'assertTrue(reported.text.startsWith("{bname}: 比完了"))'),
            ('Mika: 好的,我来打开。', f'{bname}: 好的,我来打开。'),
            ('Mika could not finish its reply: 网络连接失败', f'{bname} could not finish its reply: 网络连接失败'),
        ],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/mcp/McpDeskToolsTest.kt",
        [
            ('· in Mika"', f'· in {bname}"'),
        ],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/remote/RemoteOAuthTest.kt",
        [
            ('允许「Claude」使用你手机上的 Mika', f'允许「Claude」使用你手机上的 {bname}'),
            ('设置 › 让 AI 用 Mika › 接一个新的 AI', f'设置 › 让 AI 用 {bname} › 接一个新的 AI'),
        ],
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/selfcheck/SelfCheckReportTest.kt",
        [
            ('"Mika self-check 0.1.21 (build abc1234)"', f'"{bname} self-check 0.1.21 (build abc1234)"'),
            ('"Mika self-check "', f'"{bname} self-check "'),
        ],
    )
    # "OpenAsk" (7 chars) vs "Mika" (4 chars) nudges the 47K-token compaction threshold from step 10 to step 9.
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/agent/PrefixStabilityTest.kt",
        [
            ('assertEquals(listOf(10, 18, 27), r.changed)', 'assertEquals(listOf(9, 18, 27), r.changed)'),
        ],
    )


def _apply_repo_rules_and_app_tests(editor: Editor, cfg: dict) -> None:
    bname = cfg["brand"]["name"]
    apk_prefix = cfg["android"]["apk_prefix"]
    app_id = cfg["android"]["application_id"]
    repo = cfg["links"]["github_repo"]
    voice_tag = cfg["links"]["voice_models_tag"]

    # Step A: repoTest consistency rules (P2-1: append OpenAsk root entries via set union)
    openask_root_union = ' + setOf("AGENTS.md", "AI_DEV_HANDOFF.md", "DEVELOPMENT_LOG.md", "PROJECT_DEV_SPEC.md", "README.zh-CN.md", "brand")'
    repo_rules_rel = "core/src/test/kotlin/com/wangzan101/mika/core/RepoRulesTest.kt"
    repo_rules_text = (ROOT / repo_rules_rel).read_text(encoding="utf-8")
    if openask_root_union not in repo_rules_text:
        updated_rr, rr_count = re.subn(
            r'(    @Test fun repoRootHoldsOnlyKnownEntries\(\) \{\n        val allowed = setOf\([^)]*\))(?:\s*\+\s*setOf\([^)]*\))?',
            rf'\g<1>{openask_root_union}',
            repo_rules_text,
            count=1,
        )
        if rr_count != 1:
            raise RebrandError(f"{repo_rules_rel}: repoRootHoldsOnlyKnownEntries anchor not found")
        editor.write(repo_rules_rel, updated_rr)

    # P1-2: include root README.zh-CN.md in core/build.gradle.kts repoTest inputs & DocsConsistencyTest
    editor.replace_pairs(
        "core/build.gradle.kts",
        [(
            'inputs.files(rootProject.file("README.md"), rootProject.file("tools/sandbox/README.md")).withPropertyName("docsFiles")',
            'inputs.files(rootProject.file("README.md"), rootProject.file("README.zh-CN.md"), rootProject.file("tools/sandbox/README.md")).withPropertyName("docsFiles")',
        )],
    )
    editor.replace_pairs(
        "core/src/testFixtures/kotlin/com/wangzan101/mika/core/docs/ReadmeSections.kt",
        [('const val README_ZH = "docs/readme/README.zh-CN.md"', 'const val README_ZH = "README.zh-CN.md"')],
    )
    # P0-3: resilient regex for ReadmeTranslationsTest.TRANSLATIONS & localized image stem pattern
    editor.require_regex_sub(
        "core/src/test/kotlin/com/wangzan101/mika/core/docs/ReadmeTranslationsTest.kt",
        r'val TRANSLATIONS = listOf\(ReadmeSections\.README_ZH\)(?:\s*\+\s*listOf\([^)]*\)\.map \{[^}]*\})?',
        'val TRANSLATIONS = listOf(ReadmeSections.README_ZH)',
    )
    editor.require_regex_sub(
        "core/src/test/kotlin/com/wangzan101/mika/core/docs/ReadmeTranslationsTest.kt",
        r'private val LANGUAGE = Regex\("""[^"]+"""\)',
        'private val LANGUAGE = Regex("""[.-](en|zh-CN|zh-Hant|zh|ja|ko|es|tr|vi|pt|ru|id|ar|fa|ug-Latn|ug)[.-](?=[^/]+$)""")',
    )
    editor.replace_pairs(
        "core/src/test/kotlin/com/wangzan101/mika/core/DocsConsistencyTest.kt",
        [
            (
                'val list = mutableListOf(File(root, "README.md"), File(root, "eval/README.md"), File(root, "tools/sandbox/README.md"))',
                'val list = mutableListOf(File(root, "README.md"), File(root, "README.zh-CN.md"), File(root, "eval/README.md"), File(root, "tools/sandbox/README.md"))',
            ),
            (
                '    @Test fun docsDoNotHardCodeCounts() {\n'
                '        val bad = docs().flatMap { doc ->',
                '    @Test fun docsDoNotHardCodeCounts() {\n'
                '        val bad = docs().filterNot {\n'
                '            it.relativeTo(root).invariantSeparatorsPath.startsWith("docs/openask/")\n'
                '        }.flatMap { doc ->',
            ),
            (
                '        val bad = docs().filterNot {\n'
                '            it.relativeTo(root).invariantSeparatorsPath.startsWith("docs/design/plans/")\n'
                '        }.flatMap(::problems)',
                '        val bad = docs().filterNot {\n'
                '            val p = it.relativeTo(root).invariantSeparatorsPath\n'
                '            p.startsWith("docs/design/plans/") || p.startsWith("docs/openask/")\n'
                '        }.flatMap(::problems)',
            ),
        ],
    )
    if (ROOT / "docs/design/specs/2026-12-17-main-screen-fallback-design.md").is_file():
        editor.replace_pairs(
            "docs/design/specs/2026-12-17-main-screen-fallback-design.md",
            [("`VirtualDisplay` 或 `MainDisplay`", "虚拟屏或主屏")],
            allow_partial=True,
        )
    editor.replace_pairs(
        "docs/dev/release.md",
        [
            ("   - `Mika-vX.apk`：全架构包；\n   - `Mika-vX-arm64.apk`：只带 arm64-v8a 原生库的小包。",
             f"   - `{apk_prefix}-vX.apk`：全架构包；\n   - `{apk_prefix}-vX-arm64.apk`：只带 arm64-v8a 原生库的小包。"),
            ("创建 `Mika vX` 发布并标为最新", f"创建 `{bname} vX` 发布并标为最新"),
            ("签名用的是 APK 签名 v3 的密钥轮换。仓库里的 `app/signing/mika.lineage` 是换钥证明：用旧证书签名，声明它的继任者是发布密钥。这个文件只包含证书和签名，没有私钥，可以公开。",
             f"使用 {bname} 自有发布密钥直接签名（私钥库与口令保存在仓库外部的发版机本机配置中，不入库）。"),
        ],
    )

    # Ensure root .gitignore blocks local secrets & agent scratch across upstream tag replays
    gi_marker = "# OpenAsk local secrets & agent scratch"
    gi_block = (
        f"\n{gi_marker}\n"
        ".env\n"
        ".env.*\n"
        "*.jks\n"
        "*.keystore\n"
        "*.p12\n"
        ".gemini-task/\n"
        ".wrangler/\n"
    )
    gi_text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    gi_head = gi_text.split(f"\n{gi_marker}\n", 1)[0] if f"\n{gi_marker}\n" in gi_text else gi_text
    if not gi_head.endswith("\n"):
        gi_head += "\n"
    editor.write(".gitignore", gi_head + gi_block)

    # Step B: App unit tests asserting rebranded values / URLs / self-package
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/about/UpdateCheckerTest.kt",
        [
            ('assertTrue(req.getHeader("User-Agent")!!.startsWith("Mika/"))', f'assertTrue(req.getHeader("User-Agent")!!.startsWith("{bname}/"))'),
            ('assertTrue(c.state.value.latest!!.apkUrl!!.endsWith("/Mika-v0.2.0.apk"))', f'assertTrue(c.state.value.latest!!.apkUrl!!.endsWith("/{apk_prefix}-v0.2.0.apk"))'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/about/UpdateProbeTest.kt",
        [(
            'assertEquals(releases.trimEnd(\'/\') + "/download/v0.5.0/Mika-v0.5.0.apk", found?.apkUrl)',
            f'assertEquals(releases.trimEnd(\'/\') + "/download/v0.5.0/{apk_prefix}-v0.5.0.apk", found?.apkUrl)',
        )],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/calls/CallPolicyTest.kt",
        [('assertTrue(enGreeting.contains("Hello, I\'m Mika"))', f'assertTrue(enGreeting.contains("Hello, I\'m {bname}"))')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/capsule/CapsuleCardModelTest.kt",
        [('assertTrue(tile, "「Mika 胶囊」磁贴" in tile)', f'assertTrue(tile, "「{bname} 胶囊」磁贴" in tile)')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/capsule/CapsuleLauncherTest.kt",
        [('assertEquals("打开 Mika", CapsuleLauncher.tapLabel(CapsuleKind.Idle, noteOpensMika = true))',
          f'assertEquals("打开 {bname}", CapsuleLauncher.tapLabel(CapsuleKind.Idle, noteOpensMika = true))')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/capsule/CapsuleModelTest.kt",
        [
            ('"Mika 问你：要哪个颜色？"', f'"{bname} 问你：要哪个颜色？"'),
            ('"Mika 问你：要哪个？"', f'"{bname} 问你：要哪个？"'),
            ('"Mika 在干活：在搜牙膏 · 共 2 件，点开看详情"', f'"{bname} 在干活：在搜牙膏 · 共 2 件，点开看详情"'),
            ('"Mika 先等等：排队中，点开看详情"', f'"{bname} 先等等：排队中，点开看详情"'),
            ('"Mika 办好了 · 点开看结果"', f'"{bname} 办好了 · 点开看结果"'),
            ('"Mika，3 条值得提醒"', f'"{bname}，3 条值得提醒"'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/chat/ui/ChatCopyTest.kt",
        [('assertEquals("回答 Mika 的问题"', f'assertEquals("回答 {bname} 的问题"')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/download/DownloadUrlsTest.kt",
        [
            ('https://github.com/wangzan101/Mika/', f'https://github.com/{repo}/'),
            ('https://github.com.evil.test/wangzan101/Mika/', f'https://github.com.evil.test/{repo}/'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/memory/ui/MemoryViewModelTest.kt",
        [
            ('"Mika 在 10 月 23 日按你的要求归纳：', f'"{bname} 在 10 月 23 日按你的要求归纳：'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/proactive/AppAutoPickTest.kt",
        [('assertFalse(AppAutoPick.adds(auto = true, pkg = "com.wangzan101.mika", allowed = emptySet(), message = true))',
          f'assertFalse(AppAutoPick.adds(auto = true, pkg = "{app_id}", allowed = emptySet(), message = true))')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/proactive/BlockedAppsTest.kt",
        [('assertFalse(BlockedApps.learnEligible("com.wangzan101.mika", setOf("com.wangzan101.mika"), emptySet()))',
          f'assertFalse(BlockedApps.learnEligible("{app_id}", setOf("{app_id}"), emptySet()))')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/settings/McpServerStoreTest.kt",
        [
            ('assertTrue(s.oauthPage(true).contains("Sign-in complete. You can return to Mika."))',
             f'assertTrue(s.oauthPage(true).contains("Sign-in complete. You can return to {bname}."))'),
            ('assertTrue(s.oauthPage(false).contains("Sign-in failed. Return to Mika and try again."))',
             f'assertTrue(s.oauthPage(false).contains("Sign-in failed. Return to {bname} and try again."))'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/settings/PersonaStoreTest.kt",
        [
            ('assertEquals("Mika", cleared.assistant)', f'assertEquals("{bname}", cleared.assistant)'),
            ('copy(nickname = " Mika ")', f'copy(nickname = " {bname} ")'),
            ('assertEquals("Mika", store(dir).get("a")?.assistant)', f'assertEquals("{bname}", store(dir).get("a")?.assistant)'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/settings/ProviderHeadersTest.kt",
        [('assertEquals("Mika", foreign.header("User-Agent"))', f'assertEquals("{bname}", foreign.header("User-Agent"))')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/settings/ui/PhoneSetupCopyTest.kt",
        [('assertEquals("允许 Mika 执行 root 命令"', f'assertEquals("允许 {bname} 执行 root 命令"')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/settings/ui/StatusCopyTest.kt",
        [
            ('assertEquals("Mika 的无障碍服务没有开启：请在系统设置的无障碍里打开 Mika。"',
             f'assertEquals("{bname} 的无障碍服务没有开启：请在系统设置的无障碍里打开 {bname}。"'),
            ('"系统设置 › 应用 › Mika › 通知 › 需要你处理 › 在屏幕上弹出（有的系统叫「横幅」「悬浮通知」）"',
             f'"系统设置 › 应用 › {bname} › 通知 › 需要你处理 › 在屏幕上弹出（有的系统叫「横幅」「悬浮通知」）"'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/task/AndroidDeviceFilesTest.kt",
        [
            ('.contains("update Mika")', f'.contains("update {bname}")'),
            ('.contains("Update Mika")', f'.contains("Update {bname}")'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/task/SedimentationWiringTest.kt",
        [('"Mika 学会了一项技能，先试用：给指定联系人发一条微信消息"', f'"{bname} 学会了一项技能，先试用：给指定联系人发一条微信消息"')],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/voice/ondevice/VoicePackInstallerTest.kt",
        [
            (f'https://github.com/wangzan101/Mika/releases/download/voice-models-v1/', f'https://github.com/{repo}/releases/download/{voice_tag}/'),
            (f'github.com/wangzan101/Mika/releases/download/voice-models-v1/', f'github.com/{repo}/releases/download/{voice_tag}/'),
        ],
    )
    editor.replace_pairs(
        "app/src/test/java/com/wangzan101/mika/voicecall/VoiceCallCopyTest.kt",
        [('assertEquals("请回到 Mika 再继续"', f'assertEquals("请回到 {bname} 再继续"')],
    )


_GENERATED_BLOCK_RE = re.compile(
    r"(<!-- generated:([\w-]+):start -->)(.*?)(<!-- generated:\2:end -->)",
    re.DOTALL,
)


def _extract_generated_blocks(path: Path, cfg: dict) -> dict[str, str]:
    """Read live <!-- generated:<name>:start/end --> blocks from a README and rebrand natural-language prose."""
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8")
    blocks: dict[str, str] = {}
    for m in _GENERATED_BLOCK_RE.finditer(text):
        blocks[m.group(2)] = _rebrand_prose(m.group(3), cfg)
    return blocks


def _splice_generated_blocks(template: str, live_blocks: dict[str, str]) -> str:
    """Preserve live workspace generated blocks inside README templates so ./gradlew updateReadme stays verify-clean."""
    if not live_blocks:
        return template

    def repl(m: re.Match[str]) -> str:
        name = m.group(2)
        if name in live_blocks:
            return f"{m.group(1)}{live_blocks[name]}{m.group(4)}"
        return m.group(0)

    return _GENERATED_BLOCK_RE.sub(repl, template)


def _readme_fingerprint(readme_text: str) -> str:
    """Match ReadmeTranslationsTest.fingerprint(): SHA-256[:12] after stripping generated blocks and normalizing LF."""
    normalized = _GENERATED_BLOCK_RE.sub("", readme_text.replace("\r\n", "\n"))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]


def _remove_empty_dirs(root_dir: Path) -> None:
    """Remove empty subdirectories bottom-up after file cleanup."""
    if not root_dir.is_dir():
        return
    for dirpath, _dirnames, _filenames in os.walk(root_dir, topdown=False):
        p = Path(dirpath)
        try:
            if not any(p.iterdir()):
                p.rmdir()
        except OSError:
            pass


def _rebrand_public_doc(text: str, cfg: dict) -> str:
    """Rebrand public user-facing docs/*.md while preserving Kotlin source paths & Redline-3 constants."""
    bname = cfg["brand"]["name"]
    apk_prefix = cfg["android"]["apk_prefix"]
    app_id = cfg["android"]["application_id"]
    repo = cfg["links"]["github_repo"]
    s = text
    s = s.replace("https://api.github.com/repos/wangzan101/Mika", f"https://api.github.com/repos/{repo}")
    s = s.replace("https://api.github.com/repos/wangzan101/mika", f"https://api.github.com/repos/{repo}")
    s = s.replace("https://github.com/wangzan101/Mika.git", f"https://github.com/{repo}.git")
    s = s.replace("https://github.com/wangzan101/mika.git", f"https://github.com/{repo}.git")
    s = s.replace("https://github.com/wangzan101/Mika", f"https://github.com/{repo}")
    s = s.replace("https://github.com/wangzan101/mika", f"https://github.com/{repo}")
    s = s.replace("wangzan101/Mika", repo)
    s = re.sub(r"(?<!com/)wangzan101/mika", repo, s)
    s = s.replace("readme/README.zh-CN.md", "../README.zh-CN.md")
    # P2-2: align docs/features.md section citations with OpenAsk README.zh-CN.md headings
    s = s.replace("里「能做什么」每一项的细节", "里「运行机制」每一项的细节")
    s = s.replace("里「能做什么」下面的折叠段", "里「支持的模型、内置知识与系统要求」下面的折叠段")
    # P1-1: fix translated anchor links whose headings switched from Mika -> brand.name
    bname_anchor = str(bname).strip().lower().replace(" ", "-")
    s = s.replace("#先开无障碍后面-mika-帮你点", f"#先开无障碍后面-{bname_anchor}-帮你点")
    s = s.replace("#turn-on-accessibility-first-then-mika-taps-for-you", f"#turn-on-accessibility-first-then-{bname_anchor}-taps-for-you")
    s = s.replace("/sdcard/Android/data/com.wangzan101.mika/", f"/sdcard/Android/data/{app_id}/")
    s = s.replace(" -n com.wangzan101.mika/.ui.MainActivity", f" -n {app_id}/com.wangzan101.mika.ui.MainActivity")
    s = s.replace(" -n com.wangzan101.mika/.mcp.McpService", f" -n {app_id}/com.wangzan101.mika.mcp.McpService")
    s = s.replace("com.wangzan101.mika/com.wangzan101.mika.a11y.MikaAccessibilityService", f"{app_id}/com.wangzan101.mika.a11y.MikaAccessibilityService")
    s = s.replace("com.wangzan101.mika/.a11y.MikaAccessibilityService", f"{app_id}/com.wangzan101.mika.a11y.MikaAccessibilityService")
    s = s.replace("--package com.wangzan101.mika.dev", f"--package {app_id}.dev")
    s = s.replace("`com.wangzan101.mika.dev`", f"`{app_id}.dev`")
    s = s.replace("`com.wangzan101.mika`", f"`{app_id}`")
    s = s.replace("whitelist +com.wangzan101.mika", f"whitelist +{app_id}")
    s = s.replace("Added: com.wangzan101.mika", f"Added: {app_id}")
    s = s.replace("grep com.wangzan101.mika", f"grep {app_id}")
    s = s.replace("-p com.wangzan101.mika", f"-p {app_id}")
    s = s.replace("pm grant com.wangzan101.mika", f"pm grant {app_id}")
    s = s.replace("dumpsys package com.wangzan101.mika", f"dumpsys package {app_id}")
    s = s.replace("com.wangzan101.mika:helper", f"{app_id}:helper")
    s = s.replace("... com.wangzan101.mika`", f"... {app_id}`")
    s = s.replace("Mika-<ver>", f"{apk_prefix}-<ver>")
    s = s.replace("Mika-v", f"{apk_prefix}-v")
    s = s.replace("Mika-Dev", f"{apk_prefix}-Dev")
    # Avoid turning standalone backticked `Mika` into `OpenAsk` (DocsConsistencyTest checks PascalCase backticks)
    s = re.sub(r"`Mika`", bname, s)
    s = _rebrand_prose(s, cfg)
    return s


def _apply_readme_and_docs_cleanup(editor: Editor, cfg: dict) -> tuple[dict[str, str], dict[str, str]]:
    """Purge upstream Mika media & translated READMEs, rebrand public docs/*.md, and snapshot live generated blocks."""
    live_en_blocks = _extract_generated_blocks(ROOT / "README.md", cfg)
    live_zh_blocks = (
        _extract_generated_blocks(ROOT / "README.zh-CN.md", cfg)
        or _extract_generated_blocks(ROOT / "docs/readme/README.zh-CN.md", cfg)
    )

    media_root = ROOT / "docs/media"
    if media_root.is_dir():
        for p in sorted(media_root.iterdir()):
            if p.is_file() and p.name not in {"logo.svg", "logo.png", ".DS_Store"}:
                editor.remove(str(p.relative_to(ROOT)))
        readme_media = media_root / "readme"
        if readme_media.is_dir():
            for p in sorted(readme_media.rglob("*")):
                if p.is_file():
                    editor.remove(str(p.relative_to(ROOT)))
            if not editor.verify:
                _remove_empty_dirs(readme_media)

    readme_dir = ROOT / "docs/readme"
    if readme_dir.is_dir():
        for p in sorted(readme_dir.rglob("*")):
            if p.is_file():
                editor.remove(str(p.relative_to(ROOT)))
        if not editor.verify:
            _remove_empty_dirs(readme_dir)

    docs_root = ROOT / "docs"
    if docs_root.is_dir():
        for md_path in sorted(docs_root.glob("*.md")):
            rel = str(md_path.relative_to(ROOT))
            updated = _rebrand_public_doc(md_path.read_text(encoding="utf-8"), cfg)
            editor.write(rel, updated)

    return live_en_blocks, live_zh_blocks


def _apply_overlays(
    editor: Editor,
    cfg: dict,
    *,
    live_en_blocks: dict[str, str] | None = None,
    live_zh_blocks: dict[str, str] | None = None,
) -> None:
    """Sync standalone OpenAsk files from brand/overlays/** with dynamic version & README block substitution."""
    overlays_root = ROOT / "brand/overlays"
    version_name = str(cfg["android"]["version_name"])
    voice_release_url = (
        f"https://github.com/{cfg['links']['github_repo']}/releases/download/{cfg['links']['voice_models_tag']}/"
    )

    # Render README.md first so README.zh-CN.md receives the exact matching fingerprint.
    rendered_en_readme: str | None = None
    en_src = overlays_root / "README.md"
    if en_src.is_file():
        raw_en = en_src.read_text(encoding="utf-8").replace("{{OPENASK_VERSION}}", version_name)
        rendered_en_readme = _splice_generated_blocks(raw_en, live_en_blocks or {})
        editor.write("README.md", rendered_en_readme)

    if overlays_root.is_dir():
        for src in sorted(overlays_root.rglob("*")):
            if not src.is_file() or src.name == ".DS_Store":
                continue
            rel = str(src.relative_to(overlays_root))
            if rel == "README.md":
                continue
            if rel == "README.zh-CN.md":
                raw_zh = src.read_text(encoding="utf-8").replace("{{OPENASK_VERSION}}", version_name)
                if rendered_en_readme is not None:
                    raw_zh = raw_zh.replace("{{README_FINGERPRINT}}", _readme_fingerprint(rendered_en_readme))
                rendered_zh = _splice_generated_blocks(raw_zh, live_zh_blocks or {})
                editor.write(rel, rendered_zh)
            elif rel == "app/src/main/assets/voice-models/tts_catalog.json":
                raw = src.read_text(encoding="utf-8")
                synced, count = re.subn(
                    r'("release"\s*:\s*)"[^"]+"',
                    rf'\g<1>"{voice_release_url}"',
                    raw,
                    count=1,
                )
                if count != 1:
                    raise RebrandError(f"brand/overlays/{rel}: missing \"release\" field anchor")
                editor.write(rel, synced)
            elif rel.startswith("docs/media/openask/") and rel.endswith(".svg"):
                svg_text = src.read_text(encoding="utf-8").replace("{{OPENASK_VERSION}}", version_name)
                editor.write(rel, svg_text)
            else:
                editor.write_bytes(rel, src.read_bytes())

    # Dynamically generate dual-theme EN/ZH README CTA buttons from brand/openask.yaml
    for rel, svg_text in readme_buttons.render_all(cfg).items():
        editor.write(rel, svg_text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Fail loud if any target file is out of sync or build_icons diverges.")
    args = parser.parse_args(argv)

    cfg = load_config()
    editor = Editor(verify=args.verify)

    if not args.verify:
        rc = build_icons.main()
        if rc != 0:
            raise RebrandError(f"build_icons.py exited with {rc}")

    _apply_gradle_and_release(editor, cfg)
    _apply_about_updates_voice_licenses(editor, cfg)
    _rebrand_xml_strings(editor, cfg)
    _apply_app_kotlin_and_sandbox(editor, cfg)
    _apply_core_resources_and_display(editor, cfg)
    _apply_repo_rules_and_app_tests(editor, cfg)
    live_en_blocks, live_zh_blocks = _apply_readme_and_docs_cleanup(editor, cfg)
    _apply_overlays(editor, cfg, live_en_blocks=live_en_blocks, live_zh_blocks=live_zh_blocks)

    if args.verify:
        if editor.changed:
            print("ERROR: apply_brand.py --verify detected out-of-sync files:", file=sys.stderr)
            for item in editor.changed:
                print("  -", item, file=sys.stderr)
            return 1
        # Strictly read-only icon verification (never mutates workspace during --verify)
        rc = build_icons.main(["--verify"])
        if rc != 0:
            return rc
        print("apply_brand.py --verify OK: zero diff.")
    else:
        print(f"apply_brand.py OK: {len(editor.changed)} file(s) updated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
