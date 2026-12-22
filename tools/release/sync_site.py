#!/usr/bin/env python3
"""Sync OpenAsk website changelog & multi-channel download metadata (openask.ai).

Updates three files under <site_dir>:
  1. releases.json (structured changelog ledger + channel links)
  2. update.json   (updater-compatible JSON feed)
  3. index.html    (inline DEFAULT_RELEASE_DATA fallback + static pre-JS HTML anchors)

Standard library only. Fails loud on missing anchors, malformed dates/versions, or missing bilingual notes.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
VERSION_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-oa\.[0-9]+)?")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


class SyncSiteError(Exception):
    pass


def load_brand_defaults(repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """Read application_id, version_name, and github_repo from brand/openask.yaml without external YAML libs."""
    cfg_path = repo_root / "brand" / "openask.yaml"
    if not cfg_path.is_file():
        raise SyncSiteError(f"Missing brand config: {cfg_path}")
    text = cfg_path.read_text(encoding="utf-8")

    def _grab(key: str) -> str:
        m = re.search(rf'^\s*{re.escape(key)}:\s*"([^"]+)"\s*$', text, re.MULTILINE)
        if not m:
            raise SyncSiteError(f"Missing {key} in {cfg_path}")
        return m.group(1)

    return {
        "package_name": _grab("application_id"),
        "version": _grab("version_name"),
        "github_repo": _grab("github_repo"),
    }


def normalize_version(raw: str) -> str:
    clean = raw.strip().lstrip("vV")
    if not VERSION_RE.fullmatch(clean):
        raise SyncSiteError(f"Invalid version {raw!r}: expected X.Y.Z or X.Y.Z-oa.N")
    return clean


def format_size_label(size_bytes: int) -> str:
    if size_bytes <= 0:
        return ""
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    if size_bytes >= 1024:
        return f"{round(size_bytes / 1024)} KB"
    return f"{size_bytes} B"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def parse_bilingual_notes(notes_text: str) -> dict[str, list[str]]:
    """Parse Markdown notes with ### 中文 and ### English sections into structured highlights."""
    if not notes_text or not notes_text.strip():
        raise SyncSiteError("Release notes text is empty")
    buckets: dict[str, list[str]] = {"zh": [], "en": []}
    current: str | None = None
    for raw_line in notes_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^#{2,4}\s*(?:中文|zh|简体中文)\b", line, re.IGNORECASE):
            current = "zh"
            continue
        if re.match(r"^#{2,4}\s*(?:english|en)\b", line, re.IGNORECASE):
            current = "en"
            continue
        if re.match(r"^#{1,4}\s+", line):
            current = None
            continue
        if current is None:
            continue
        cleaned = re.sub(r"^(?:[-*•]|\d+\.)\s+", "", line).strip()
        if cleaned:
            buckets[current].append(cleaned)
    if not buckets["zh"] or not buckets["en"]:
        raise SyncSiteError(
            "Release notes must contain non-empty ### 中文 and ### English bullet sections"
        )
    return buckets


def _render_highlight_li(text: str, idx: int) -> str:
    zh_sep = text.find("：")
    en_sep = text.find(": ")
    if 0 < zh_sep <= 28:
        lead = html.escape(text[: zh_sep + 1], quote=False)
        body = html.escape(text[zh_sep + 1 :], quote=False)
        rendered = f"<strong>{lead}</strong>{body}"
    elif 0 < en_sep <= 52:
        lead = html.escape(text[: en_sep + 2], quote=False)
        body = html.escape(text[en_sep + 2 :], quote=False)
        rendered = f"<strong>{lead}</strong>{body}"
    else:
        rendered = html.escape(text, quote=False)
    num = f"{idx + 1:02d}"
    return (
        '              <li class="release-highlight-item">\n'
        f'                <span class="release-highlight-idx tabular">{num}</span>\n'
        f'                <p class="release-highlight-text">{rendered}</p>\n'
        "              </li>"
    )


def _require_subn(pattern: str, repl: str, text: str, label: str, flags: int = 0) -> str:
    updated, count = re.subn(pattern, repl, text, count=1, flags=flags)
    if count != 1:
        raise SyncSiteError(f"Expected 1 match for {label} in index.html, found {count}")
    return updated


def _set_tag_attr(attrs: str, name: str, value: str | None) -> str:
    """Set, replace, or remove an HTML attribute inside an opening tag."""
    pattern = rf'\s+{re.escape(name)}(?:="[^"]*")?'
    if value is None:
        return re.sub(pattern, "", attrs)
    attr_text = name if value == "" else f'{name}="{html.escape(value, quote=True)}"'
    if re.search(pattern, attrs):
        return re.sub(pattern, lambda _m: f" {attr_text}", attrs, count=1)
    return f"{attrs} {attr_text}"


def _update_static_download_elements(
    updated: str,
    *,
    tag: str,
    size_label: str,
    sha256_hex: str,
    resolved_apk_url: str,
    releases_page_url: str,
) -> str:
    """Keep static pre-JS HTML download anchors, pills, and SHA-256 aligned when present."""
    has_direct = bool(resolved_apk_url)
    cn_primary = f"https://edgeone.gh-proxy.org/{resolved_apk_url}" if has_direct else ""
    cn_backup = f"https://gh-proxy.com/{resolved_apk_url}" if has_direct else ""
    global_url = resolved_apk_url or releases_page_url

    def _rewrite_anchor(attrs: str, *, href: str, channel_state: str | None, external_blank: bool) -> str:
        attrs = _set_tag_attr(attrs, "href", href)
        if has_direct and not external_blank:
            attrs = _set_tag_attr(attrs, "download", "")
            attrs = _set_tag_attr(attrs, "target", None)
            attrs = _set_tag_attr(attrs, "rel", None)
        elif external_blank:
            attrs = _set_tag_attr(attrs, "download", None)
            attrs = _set_tag_attr(attrs, "target", "_blank")
            attrs = _set_tag_attr(attrs, "rel", "noopener noreferrer")
        else:
            attrs = _set_tag_attr(attrs, "download", None)
            attrs = _set_tag_attr(attrs, "target", None)
            attrs = _set_tag_attr(attrs, "rel", None)
        if channel_state is not None:
            attrs = _set_tag_attr(attrs, "data-channel-state", channel_state)
        return attrs

    updated = re.sub(
        r'<a\b([^>]*\bid="dl-cn-primary"[^>]*)>',
        lambda m: "<a" + _rewrite_anchor(
            m.group(1),
            href=cn_primary if has_direct else "#changelog",
            channel_state="active" if has_direct else "pending",
            external_blank=False,
        ) + ">",
        updated,
        count=1,
    )
    updated = re.sub(
        r'<a\b([^>]*\bid="dl-cn-backup"[^>]*)>',
        lambda m: "<a" + _rewrite_anchor(
            m.group(1),
            href=cn_backup if has_direct else "#changelog",
            channel_state="active" if has_direct else "pending",
            external_blank=False,
        ) + ">",
        updated,
        count=1,
    )
    updated = re.sub(
        r'<a\b([^>]*\bid="dl-global"[^>]*)>',
        lambda m: "<a" + _rewrite_anchor(
            m.group(1),
            href=global_url,
            channel_state="active" if has_direct else "releases",
            external_blank=not has_direct,
        ) + ">",
        updated,
        count=1,
    )
    updated = re.sub(
        r'<a\b([^>]*\bdata-apk-download\b[^>]*)>',
        lambda m: "<a" + _rewrite_anchor(
            m.group(1),
            href=cn_primary if has_direct else "#download",
            channel_state=None,
            external_blank=False,
        ) + ">",
        updated,
    )

    cl_status_text = (
        f"{size_label} · 可直链下载" if (has_direct and size_label)
        else ("可直链下载" if has_direct else (f"{size_label} · 首发打包中" if size_label else "首发打包中"))
    )
    updated = re.sub(
        r'<span\b([^>]*\bid="changelog-latest-status"[^>]*)>[^<]*</span>',
        lambda m: f'<span{_set_tag_attr(m.group(1), "data-ready", "true" if has_direct else "false")}>{html.escape(cl_status_text, quote=False)}</span>',
        updated,
        count=1,
    )

    dl_pill_text = (
        (f"{tag} 正式版已就绪 · 三通道支持一键直下 · {size_label}" if size_label else f"{tag} 正式版已就绪 · 三通道支持一键直下")
        if has_direct
        else "首发签名安装包准备中 · 上传后自动开启直下"
    )
    updated = re.sub(
        r'<p\b([^>]*\bid="download-status-pill"[^>]*)>[^<]*</p>',
        lambda m: f'<p{_set_tag_attr(m.group(1), "data-ready", "true" if has_direct else "false")}>{html.escape(dl_pill_text, quote=False)}</p>',
        updated,
        count=1,
    )

    if sha256_hex:
        updated = re.sub(
            r'<p\b([^>]*\bid="download-sha256"[^>]*)>[^<]*</p>',
            lambda m: f'<p{_set_tag_attr(m.group(1), "hidden", None)}>SHA-256: {html.escape(sha256_hex, quote=False)}</p>',
            updated,
            count=1,
        )
    else:
        updated = re.sub(
            r'<p\b([^>]*\bid="download-sha256"[^>]*)>[^<]*</p>',
            lambda m: f'<p{_set_tag_attr(m.group(1), "hidden", "")}></p>',
            updated,
            count=1,
        )
    return updated


def _update_index_html(
    html_text: str,
    release_data: dict,
    *,
    tag: str,
    date_str: str,
    size_label: str,
    sha256_hex: str,
    resolved_apk_url: str,
    releases_page_url: str,
    zh_highlights: list[str],
    history_count: int,
) -> str:
    # 1. Replace AUTO_RELEASE_INFO inline JSON fallback
    start_marker = "// AUTO_RELEASE_INFO_START"
    end_marker = "// AUTO_RELEASE_INFO_END"
    s_idx = html_text.find(start_marker)
    e_idx = html_text.find(end_marker)
    if s_idx < 0 or e_idx < 0 or e_idx <= s_idx:
        raise SyncSiteError("Missing AUTO_RELEASE_INFO_START / AUTO_RELEASE_INFO_END markers in index.html")
    line_start = html_text.rfind("\n", 0, s_idx) + 1
    indent = html_text[line_start:s_idx]
    json_blob = json.dumps(release_data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    indented_lines = [f"{indent}{line}" if line else "" for line in json_blob.splitlines()]
    indented_blob = "\n".join(indented_lines)
    replacement = f"{indent}{start_marker}\n{indent}const DEFAULT_RELEASE_DATA = {indented_blob.lstrip()};\n{indent}{end_marker}"
    line_end = html_text.find("\n", e_idx)
    if line_end < 0:
        line_end = len(html_text)
    updated = html_text[:line_start] + replacement + html_text[line_end:]

    # 2. Keep static pre-JS fallback DOM elements aligned
    updated = _require_subn(
        r'(<span[^>]*id="hero-version-tag"[^>]*>)[^<]*(</span>)',
        lambda m: f"{m.group(1)}{html.escape(tag, quote=False)}{m.group(2)}",
        updated,
        "#hero-version-tag",
    )
    updated = _require_subn(
        r'(<span[^>]*id="changelog-latest-version"[^>]*>)[^<]*(</span>)',
        lambda m: f"{m.group(1)}{html.escape(tag, quote=False)}{m.group(2)}",
        updated,
        "#changelog-latest-version",
    )
    updated = _require_subn(
        r'<time class="release-date tabular" id="changelog-latest-date" datetime="[^"]*">[^<]*</time>',
        f'<time class="release-date tabular" id="changelog-latest-date" datetime="{date_str}">{date_str}</time>',
        updated,
        "#changelog-latest-date",
    )
    primary_meta = f"{tag} · {size_label}" if size_label else tag
    updated = _require_subn(
        r'(<span[^>]*id="dl-primary-meta"[^>]*>)[^<]*(</span>)',
        lambda m: f"{m.group(1)}{html.escape(primary_meta, quote=False)}{m.group(2)}",
        updated,
        "#dl-primary-meta",
    )
    li_block = "\n".join(_render_highlight_li(line, i) for i, line in enumerate(zh_highlights))
    updated = _require_subn(
        r'(<ul[^>]*id="changelog-highlights-list"[^>]*>)\s*.*?\s*(</ul>)',
        lambda m: f"{m.group(1)}\n{li_block}\n            {m.group(2)}",
        updated,
        "#changelog-highlights-list",
        flags=re.DOTALL,
    )
    updated = _require_subn(
        r'(<span[^>]*id="archive-count"[^>]*>)[^<]*(</span>)',
        lambda m: f"{m.group(1)}{history_count} 个版本{m.group(2)}",
        updated,
        "#archive-count",
    )
    return _update_static_download_elements(
        updated,
        tag=tag,
        size_label=size_label,
        sha256_hex=sha256_hex,
        resolved_apk_url=resolved_apk_url,
        releases_page_url=releases_page_url,
    )


def sync_site(
    *,
    site_dir: Path,
    version: str,
    date_str: str,
    notes_text: str,
    apk_path: Path | None = None,
    apk_url: str = "",
    pending: bool = False,
    replace_latest: bool = False,
    package_name: str | None = None,
    github_repo: str | None = None,
) -> dict:
    """Update releases.json, update.json, and index.html in <site_dir> atomically."""
    if not site_dir.is_dir():
        raise SyncSiteError(f"Website site/ directory not found: {site_dir}")

    defaults = None
    if package_name is None or github_repo is None:
        defaults = load_brand_defaults()
    pkg = package_name or defaults["package_name"]
    repo = github_repo or defaults["github_repo"]

    clean_ver = normalize_version(version)
    clean_date = date_str.strip()
    if not DATE_RE.fullmatch(clean_date):
        raise SyncSiteError(f"Invalid date {date_str!r}: expected YYYY-MM-DD")

    highlights = parse_bilingual_notes(notes_text)
    tag = f"v{clean_ver}"

    if pending or (apk_path is None and not apk_url.strip()):
        asset_name = ""
        size_bytes = 0
        size_label = ""
        sha256_hex = ""
        resolved_apk_url = ""
    elif apk_path is not None:
        if not apk_path.is_file():
            raise SyncSiteError(f"APK file not found: {apk_path}")
        size_bytes = apk_path.stat().st_size
        size_label = format_size_label(size_bytes)
        sha256_hex = sha256_file(apk_path)
        asset_name = apk_path.name
        resolved_apk_url = (
            apk_url.strip()
            or f"https://github.com/{repo}/releases/download/{tag}/{asset_name}"
        )
    else:
        resolved_apk_url = apk_url.strip()
        asset_name = resolved_apk_url.rstrip("/").rsplit("/", 1)[-1]
        size_bytes = 0
        size_label = ""
        sha256_hex = ""

    releases_path = site_dir / "releases.json"
    update_path = site_dir / "update.json"
    index_path = site_dir / "index.html"
    if not index_path.is_file():
        raise SyncSiteError(f"Missing website entrypoint: {index_path}")

    existing_releases: dict = {}
    if releases_path.is_file():
        try:
            existing_releases = json.loads(releases_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise SyncSiteError(f"Invalid JSON in {releases_path}: {exc}") from exc

    raw_history = existing_releases.get("history")
    history: list[dict] = list(raw_history) if isinstance(raw_history, list) else []

    prev_latest = existing_releases.get("latest")
    if isinstance(prev_latest, dict):
        prev_ver = str(prev_latest.get("version", "")).strip()
        if prev_ver and prev_ver != clean_ver and not replace_latest:
            archived = {
                "version": prev_ver,
                "tag": prev_latest.get("tag") or f"v{prev_ver}",
                "date": prev_latest.get("date", ""),
                "size": prev_latest.get("size", ""),
                "highlights": prev_latest.get("highlights", {"zh": [], "en": []}),
            }
            history.insert(0, archived)

    deduped_history: list[dict] = []
    seen_versions: set[str] = {clean_ver}
    for item in history:
        if not isinstance(item, dict):
            continue
        ver = str(item.get("version", "")).strip()
        if not ver or ver in seen_versions:
            continue
        seen_versions.add(ver)
        deduped_history.append(item)

    release_data = {
        "schemaVersion": 1,
        "packageName": pkg,
        "releasesPageUrl": f"https://github.com/{repo}/releases",
        "latest": {
            "version": clean_ver,
            "tag": tag,
            "date": clean_date,
            "size": size_label,
            "sha256": sha256_hex,
            "apkUrl": resolved_apk_url,
            "channels": {
                "cnPrimary": "",
                "cnBackup": "",
                "global": "",
            },
            "highlights": highlights,
        },
        "history": deduped_history,
    }

    update_data = {
        "version": clean_ver,
        "tag": tag,
        "publishedAt": f"{clean_date}T00:00:00Z",
        "notes": notes_text.strip(),
        "assets": {
            "arm64": {
                "name": asset_name,
                "size": size_bytes,
                "sha256": sha256_hex,
                "url": resolved_apk_url,
            }
        },
    }

    updated_html = _update_index_html(
        index_path.read_text(encoding="utf-8"),
        release_data,
        tag=tag,
        date_str=clean_date,
        size_label=size_label,
        sha256_hex=sha256_hex,
        resolved_apk_url=resolved_apk_url,
        releases_page_url=release_data["releasesPageUrl"],
        zh_highlights=highlights["zh"],
        history_count=len(deduped_history),
    )

    releases_path.write_text(
        json.dumps(release_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    update_path.write_text(
        json.dumps(update_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    index_path.write_text(updated_html, encoding="utf-8")
    return release_data


def try_sync_after_publish(
    *,
    version: str,
    notes_path: Path,
    apks: list[Path],
    github_repo: str,
) -> None:
    """Optional post-publish hook called by release.py to keep openask-site/site aligned."""
    env_dir = os.environ.get("OPENASK_SITE_DIR", "").strip()
    if env_dir:
        site_dir = Path(env_dir).expanduser()
        if not site_dir.is_dir():
            raise SyncSiteError(f"OPENASK_SITE_DIR does not exist: {site_dir}")
    else:
        site_dir = REPO_ROOT.parent / "openask-site" / "site"
        if not (site_dir / "index.html").is_file():
            print(f"skip website sync (not checked out at {site_dir})")
            return

    arm64 = [p for p in apks if p.name.endswith("-arm64.apk")]
    chosen = arm64[0] if arm64 else (apks[0] if apks else None)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sync_site(
        site_dir=site_dir,
        version=version,
        date_str=today,
        notes_text=notes_path.read_text(encoding="utf-8"),
        apk_path=chosen,
        github_repo=github_repo,
    )
    print(f"synced website {site_dir} -> v{normalize_version(version)}")


def main(argv: list[str] | None = None) -> int:
    defaults = load_brand_defaults()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--site-dir",
        default=os.environ.get("OPENASK_SITE_DIR", str(REPO_ROOT.parent / "openask-site" / "site")),
        help="Path to website site/ directory containing index.html",
    )
    parser.add_argument("--version", default=defaults["version"], help="Release version (e.g. 0.1.67-oa.1)")
    parser.add_argument(
        "--date",
        default=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        help="Release date in YYYY-MM-DD (default: today UTC)",
    )
    parser.add_argument("--notes-file", required=True, help="Markdown file with ### 中文 and ### English sections")
    parser.add_argument("--apk", default=None, help="Optional local APK file to hash and size")
    parser.add_argument("--apk-url", default="", help="Optional override download URL")
    parser.add_argument("--pending", action="store_true", help="Keep apkUrl empty for pre-release pending state")
    parser.add_argument(
        "--replace-latest",
        action="store_true",
        help="Replace existing latest without archiving the old latest entry into history",
    )
    args = parser.parse_args(argv)

    notes_path = Path(args.notes_file)
    if not notes_path.is_file():
        print(f"error: notes file not found: {notes_path}", file=sys.stderr)
        return 1

    try:
        data = sync_site(
            site_dir=Path(args.site_dir).expanduser(),
            version=args.version,
            date_str=args.date,
            notes_text=notes_path.read_text(encoding="utf-8"),
            apk_path=Path(args.apk).expanduser() if args.apk else None,
            apk_url=args.apk_url,
            pending=args.pending,
            replace_latest=args.replace_latest,
            package_name=defaults["package_name"],
            github_repo=defaults["github_repo"],
        )
    except SyncSiteError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    latest = data["latest"]
    print(
        f"sync_site OK: {latest['tag']} ({latest['date']}) "
        f"apkUrl={latest['apkUrl'] or '<pending>'} history={len(data['history'])}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
