#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Automated upstream release detection, OpenAsk sync, release packaging, and openask.ai deploy pipeline.

Commands:
  precheck   Zero-token check: exit 0 only when upstream has a newer formal release tag not yet tagged on origin.
  status     Print JSON comparing current brand/openask.yaml baseline vs latest upstream formal release.
  sync       Replay upstream tag via sync_upstream.sh, bump brand/openask.yaml, run all gates & sign Release APKs.
  publish    Re-verify, commit/tag/push OpenAsk, create GitHub Release, sync & deploy openask-site, purge CDN & verify.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.error
from urllib.parse import urlparse
import urllib.request

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
DEFAULT_SITE_REPO = REPO_ROOT.parent / "openask-site"
BASE_SEMVER_RE = re.compile(r"^v?(?P<major>[0-9]+)\.(?P<minor>[0-9]+)\.(?P<patch>[0-9]+)(?:-oa\.(?P<oa>[0-9]+))?$")
FORBIDDEN_STAGED_RE = re.compile(r"(\.p12$|\.jks$|\.keystore$|(?:^|/)\.env(?:\.|$)|(?:^|/)\.wrangler(?:/|$)|(?:^|/)\.gemini|mika\.lineage$|\.apk$)")


class AutoSyncError(RuntimeError):
    pass


# ---- pure helpers (unit-tested) ----

def parse_github_slug(remote_url: str) -> str:
    """Extract owner/repo slug from an HTTPS or SSH GitHub remote URL."""
    raw = remote_url.strip()
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", raw)
    if not m:
        raise AutoSyncError(f"Unsupported GitHub remote URL: {remote_url!r}")
    return m.group(1)


def parse_base_semver(version_or_tag: str) -> tuple[int, int, int]:
    """Parse X.Y.Z or vX.Y.Z(-oa.N) into (major, minor, patch); reject pre-release/non-standard tags."""
    raw = version_or_tag.strip()
    m = BASE_SEMVER_RE.fullmatch(raw)
    if not m:
        raise AutoSyncError(f"Non-standard or pre-release version/tag {version_or_tag!r}")
    return int(m.group("major")), int(m.group("minor")), int(m.group("patch"))


def compute_sync_plan(current_version: str, current_code: int, release_json: dict) -> dict:
    """Determine whether upstream release_json warrants syncing and the next OpenAsk version/code."""
    cur_tuple = parse_base_semver(current_version)
    tag_name = str(release_json.get("tag_name") or "").strip()
    base_result = {
        "needs_sync": False,
        "reason": "",
        "current_version": current_version,
        "current_version_code": current_code,
        "upstream_tag": tag_name,
        "target_version": "",
        "target_version_code": current_code,
        "published_at": str(release_json.get("published_at") or "").strip(),
        "upstream_url": str(release_json.get("html_url") or "").strip(),
        "upstream_body": str(release_json.get("body") or "").strip(),
    }
    if release_json.get("draft"):
        base_result["reason"] = f"upstream release {tag_name or '<unknown>'} is draft"
        return base_result
    if release_json.get("prerelease"):
        base_result["reason"] = f"upstream release {tag_name or '<unknown>'} is prerelease"
        return base_result
    if not tag_name:
        raise AutoSyncError("Upstream release payload missing tag_name")

    try:
        up_tuple = parse_base_semver(tag_name)
    except AutoSyncError as exc:
        base_result["reason"] = str(exc)
        return base_result

    clean_up = f"{up_tuple[0]}.{up_tuple[1]}.{up_tuple[2]}"
    canonical_tag = f"v{clean_up}"
    base_result["upstream_tag"] = canonical_tag
    if up_tuple <= cur_tuple:
        base_result["reason"] = f"up-to-date (current={current_version}, upstream={canonical_tag})"
        return base_result

    base_result["needs_sync"] = True
    base_result["reason"] = f"newer upstream tag available: {canonical_tag} > {'.'.join(map(str, cur_tuple))}"
    base_result["target_version"] = f"{clean_up}-oa.1"
    base_result["target_version_code"] = current_code + 1
    return base_result


def update_openask_yaml_version(yaml_text: str, new_version: str, new_code: int) -> str:
    """Update android.version_name and android.version_code inside brand/openask.yaml cleanly."""
    if not BASE_SEMVER_RE.fullmatch(new_version) or new_code <= 0:
        raise AutoSyncError(f"Invalid target version/code: {new_version!r} ({new_code})")
    updated, ver_count = re.subn(
        r'^(\s*version_name:\s*)"[^"]+"\s*$',
        lambda m: f'{m.group(1)}"{new_version}"',
        yaml_text,
        count=1,
        flags=re.MULTILINE,
    )
    if ver_count != 1:
        raise AutoSyncError(f"Expected 1 version_name line in brand/openask.yaml, found {ver_count}")
    updated, code_count = re.subn(
        r'^(\s*version_code:\s*)[0-9]+\s*$',
        lambda m: f"{m.group(1)}{new_code}",
        updated,
        count=1,
        flags=re.MULTILINE,
    )
    if code_count != 1:
        raise AutoSyncError(f"Expected 1 version_code line in brand/openask.yaml, found {code_count}")
    return updated


def find_forbidden_staged_files(name_status_output: str) -> list[str]:
    """Return non-deleted staged paths matching secrets, caches, lineage, or APK patterns."""
    bad: list[str] = []
    for row in name_status_output.splitlines():
        row = row.strip()
        if not row:
            continue
        if "\t" in row:
            status, path = row.split("\t", 1)
        else:
            parts = row.split(None, 1)
            status, path = parts[0], parts[1] if len(parts) > 1 else ""
        if status.startswith("D"):
            continue
        if FORBIDDEN_STAGED_RE.search(path):
            bad.append(f"{status}\t{path}")
    return bad


# ---- environment & subprocess helpers ----

def ensure_runtime_env(need_cloudflare: bool = False) -> dict[str, str]:
    """Construct daemon-safe PATH, JAVA_HOME, and optional CLOUDFLARE_API_TOKEN without echoing secrets."""
    env = dict(os.environ)
    env.setdefault("PYTHONUNBUFFERED", "1")
    extra_bins = [
        "/Users/stark-tw/homebrew/bin",
        "/Users/stark-tw/.local/bin",
        "/opt/homebrew/bin",
        "/usr/local/bin",
    ]
    java_home = env.get("JAVA_HOME") or "/Users/stark-tw/dev/jdk-17/Contents/Home"
    if Path(java_home).is_dir():
        env["JAVA_HOME"] = java_home
        extra_bins.insert(0, str(Path(java_home) / "bin"))

    cur_parts = [p for p in env.get("PATH", "").split(":") if p]
    merged_parts: list[str] = []
    for d in extra_bins + cur_parts:
        if Path(d).is_dir() and d not in merged_parts:
            merged_parts.append(d)
    env["PATH"] = ":".join(merged_parts)

    if need_cloudflare and not env.get("CLOUDFLARE_API_TOKEN"):
        marker_start = "__CF_TOKEN_MARKER__"
        marker_end = "__END_CF__"
        probe = subprocess.run(
            ["/bin/zsh", "-ic", f'printf "{marker_start}%s{marker_end}" "${{CLOUDFLARE_API_TOKEN:-}}"'],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        m = re.search(rf"{re.escape(marker_start)}(.*?){re.escape(marker_end)}", probe.stdout or "", re.DOTALL)
        tok = m.group(1).strip() if m else ""
        if not tok:
            raise AutoSyncError("CLOUDFLARE_API_TOKEN is missing from environment and interactive zsh")
        env["CLOUDFLARE_API_TOKEN"] = tok
    return env


def run(
    cmd: list[str],
    *,
    cwd: Path = REPO_ROOT,
    env: dict[str, str] | None = None,
    capture: bool = True,
) -> str:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        text=True,
        capture_output=capture,
        check=False,
    )
    if proc.returncode != 0:
        detail = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip() if capture else ""
        raise AutoSyncError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{detail}".strip())
    return proc.stdout if capture else ""


def load_openask_config(repo_root: Path = REPO_ROOT) -> dict:
    """Read required fields from brand/openask.yaml using stdlib only."""
    cfg_path = repo_root / "brand" / "openask.yaml"
    if not cfg_path.is_file():
        raise AutoSyncError(f"Missing brand config: {cfg_path}")
    text = cfg_path.read_text(encoding="utf-8")

    def _str(key: str) -> str:
        m = re.search(rf'^\s*{re.escape(key)}:\s*"([^"]+)"\s*$', text, re.MULTILINE)
        if not m:
            raise AutoSyncError(f"Missing {key} in {cfg_path}")
        return m.group(1)

    def _int(key: str) -> int:
        m = re.search(rf'^\s*{re.escape(key)}:\s*([0-9]+)\s*$', text, re.MULTILINE)
        if not m:
            raise AutoSyncError(f"Missing integer {key} in {cfg_path}")
        return int(m.group(1))

    return {
        "application_id": _str("application_id"),
        "version_name": _str("version_name"),
        "version_code": _int("version_code"),
        "apk_prefix": _str("apk_prefix"),
        "github_repo": _str("github_repo"),
        "website": _str("website"),
    }


def upstream_slug(env: dict[str, str]) -> str:
    url = run(["git", "remote", "get-url", "upstream"], env=env).strip()
    return parse_github_slug(url)


def fetch_latest_upstream_release(slug: str, env: dict[str, str]) -> dict:
    raw = run(["gh", "api", f"repos/{slug}/releases/latest"], env=env)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AutoSyncError(f"Invalid GitHub release JSON for {slug}: {exc}") from exc


def origin_tag_exists(tag: str, env: dict[str, str], *, cwd: Path = REPO_ROOT) -> bool:
    out = run(["git", "ls-remote", "--tags", "origin", f"refs/tags/{tag}"], cwd=cwd, env=env)
    return bool(out.strip())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def _cf_api(method: str, path: str, *, token: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4{path}",
        data=data,
        method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if not payload.get("success"):
        raise AutoSyncError(f"Cloudflare API {method} {path} returned success=false")
    return payload


def _http_probe(method: str, url: str) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(
        url,
        method=method,
        headers={"Cache-Control": "no-cache", "User-Agent": "OpenAsk-AutoSync/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        headers = {k.lower(): v for k, v in resp.headers.items()}
        body = b"" if method == "HEAD" else resp.read()
        return resp.status, headers, body


# ---- subcommands ----

def cmd_precheck(_args: argparse.Namespace) -> int:
    env = ensure_runtime_env(need_cloudflare=False)
    cfg = load_openask_config()
    slug = upstream_slug(env)
    rel = fetch_latest_upstream_release(slug, env)
    plan = compute_sync_plan(cfg["version_name"], cfg["version_code"], rel)
    if not plan["needs_sync"]:
        print(f"precheck skip: {plan['reason']}")
        return 1
    target_tag = f"v{plan['target_version']}"
    if origin_tag_exists(target_tag, env):
        print(f"precheck skip: {target_tag} already tagged on origin")
        return 1
    print(
        f"precheck trigger: {plan['current_version']} -> {plan['target_version']} "
        f"(upstream {slug} {plan['upstream_tag']})"
    )
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    env = ensure_runtime_env(need_cloudflare=False)
    cfg = load_openask_config()
    slug = upstream_slug(env)
    rel = fetch_latest_upstream_release(slug, env)
    plan = compute_sync_plan(cfg["version_name"], cfg["version_code"], rel)
    target_tag = f"v{plan['target_version']}" if plan["target_version"] else ""
    already_tagged = origin_tag_exists(target_tag, env) if target_tag else False
    out = {
        **plan,
        "upstream_repo": slug,
        "github_repo": cfg["github_repo"],
        "already_tagged_on_origin": already_tagged,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    env = ensure_runtime_env(need_cloudflare=False)
    cfg = load_openask_config()
    site_repo = Path(args.site_repo).expanduser().resolve()

    if run(["git", "status", "--porcelain"], cwd=REPO_ROOT, env=env).strip():
        raise AutoSyncError(f"Client repo working tree is not clean: {REPO_ROOT}")
    if not (site_repo / "site" / "index.html").is_file():
        raise AutoSyncError(f"Site repo missing site/index.html: {site_repo}")
    if run(["git", "status", "--porcelain"], cwd=site_repo, env=env).strip():
        raise AutoSyncError(f"Site repo working tree is not clean: {site_repo}")

    push_url = run(["git", "remote", "get-url", "--push", "upstream"], env=env).strip()
    if push_url != "DISABLE":
        raise AutoSyncError(f"upstream push URL must be DISABLE, got {push_url!r}")

    cur_tag = f"v{cfg['version_name']}"
    if not origin_tag_exists(cur_tag, env):
        raise AutoSyncError(f"D21 guard: current tag {cur_tag} is not pushed to origin")

    slug = upstream_slug(env)
    if args.tag:
        maj, minor, patch = parse_base_semver(args.tag)
        tag = f"v{maj}.{minor}.{patch}"
        cur_tuple = parse_base_semver(cfg["version_name"])
        if (maj, minor, patch) <= cur_tuple:
            raise AutoSyncError(f"Requested tag {tag} is not newer than {cfg['version_name']}")
        target_version = f"{maj}.{minor}.{patch}-oa.1"
        target_code = cfg["version_code"] + 1
    else:
        rel = fetch_latest_upstream_release(slug, env)
        plan = compute_sync_plan(cfg["version_name"], cfg["version_code"], rel)
        if not plan["needs_sync"]:
            raise AutoSyncError(f"No sync needed: {plan['reason']}")
        tag = plan["upstream_tag"]
        target_version = plan["target_version"]
        target_code = plan["target_version_code"]

    target_tag = f"v{target_version}"
    if origin_tag_exists(target_tag, env):
        raise AutoSyncError(f"Target tag {target_tag} already exists on origin")

    branch = f"openask/sync-{tag}"
    existing_branch = subprocess.run(
        ["git", "rev-parse", "--verify", f"refs/heads/{branch}"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        check=False,
    )
    if existing_branch.returncode == 0:
        raise AutoSyncError(f"Branch {branch} already exists locally")

    print(f"==> Fetching upstream tags from {slug} ({tag})...")
    run(["git", "fetch", "upstream", "--tags"], env=env, capture=False)

    print(f"==> Replaying OpenAsk vault & patches onto {tag}...")
    run(["bash", "tools/brand/sync_upstream.sh", tag], env=env, capture=False)

    yaml_path = REPO_ROOT / "brand" / "openask.yaml"
    yaml_path.write_text(
        update_openask_yaml_version(yaml_path.read_text(encoding="utf-8"), target_version, target_code),
        encoding="utf-8",
    )
    run(["git", "checkout", "HEAD", "--", "tools/release/release.py"], env=env, capture=False)
    run([sys.executable, "tools/brand/apply_brand.py"], env=env, capture=False)

    checks = [
        [sys.executable, "tools/brand/apply_brand.py", "--verify"],
        [sys.executable, "tools/brand/manage_patches.py", "--verify", "--base", tag],
        [sys.executable, "tools/brand/check_residue.py", "--self-test"],
        [sys.executable, "tools/brand/check_residue.py"],
        [sys.executable, "tools/i18n/translations.py", "check"],
        ["./gradlew", ":core:repoTest"],
        ["./tools/check.sh", "core"],
        ["./tools/check.sh", "cli"],
        ["./tools/check.sh", "app"],
        ["./gradlew", ":app:assembleRelease"],
        [sys.executable, "tools/release/release.py", "verify", target_version],
    ]
    for cmd in checks:
        print(f"==> Running: {' '.join(cmd)}")
        run(cmd, env=env, capture=False)

    apk_dir = REPO_ROOT / "app/build/outputs/apk/release"
    arm64_apk = apk_dir / f"{cfg['apk_prefix']}-v{target_version}-arm64.apk"
    universal_apk = apk_dir / f"{cfg['apk_prefix']}-v{target_version}.apk"
    summary = {
        "upstream_tag": tag,
        "branch": branch,
        "version": target_version,
        "version_code": target_code,
        "arm64_apk": str(arm64_apk),
        "arm64_size": arm64_apk.stat().st_size,
        "arm64_sha256": sha256_file(arm64_apk),
        "universal_apk": str(universal_apk),
        "universal_size": universal_apk.stat().st_size,
        "universal_sha256": sha256_file(universal_apk),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    import sync_site

    env = ensure_runtime_env(need_cloudflare=True)
    cfg = load_openask_config()
    version = sync_site.normalize_version(args.version)
    if version != cfg["version_name"]:
        raise AutoSyncError(
            f"--version {version} does not match brand/openask.yaml version_name {cfg['version_name']}"
        )

    notes_path = Path(args.notes_file).expanduser().resolve()
    if not notes_path.is_file():
        raise AutoSyncError(f"Release notes file not found: {notes_path}")
    notes_text = notes_path.read_text(encoding="utf-8")
    sync_site.parse_bilingual_notes(notes_text)

    base_maj, base_min, base_patch = parse_base_semver(version)
    base_tag = f"v{base_maj}.{base_min}.{base_patch}"
    expected_branch = f"openask/sync-{base_tag}"
    current_branch = run(["git", "branch", "--show-current"], env=env).strip()
    if current_branch != expected_branch:
        raise AutoSyncError(f"Expected branch {expected_branch}, got {current_branch!r}")

    site_repo = Path(args.site_repo).expanduser().resolve()
    site_dir = site_repo / "site"
    if not (site_dir / "index.html").is_file():
        raise AutoSyncError(f"Website directory missing index.html: {site_dir}")
    if run(["git", "status", "--porcelain"], cwd=site_repo, env=env).strip():
        raise AutoSyncError(f"Site repo must be clean before publish: {site_repo}")
    site_branch = run(["git", "branch", "--show-current"], cwd=site_repo, env=env).strip()
    if site_branch != "main":
        raise AutoSyncError(f"Site repo must be on main, got {site_branch!r}")

    for cmd in (
        [sys.executable, "tools/brand/apply_brand.py", "--verify"],
        [sys.executable, "tools/brand/manage_patches.py", "--verify", "--base", base_tag],
        [sys.executable, "tools/brand/check_residue.py"],
        ["./gradlew", ":core:repoTest"],
        [sys.executable, "tools/release/release.py", "verify", version],
    ):
        run(cmd, env=env, capture=False)

    apk_dir = REPO_ROOT / "app/build/outputs/apk/release"
    arm64_apk = apk_dir / f"{cfg['apk_prefix']}-v{version}-arm64.apk"
    universal_apk = apk_dir / f"{cfg['apk_prefix']}-v{version}.apk"
    tag = f"v{version}"
    github_repo = cfg["github_repo"]

    if origin_tag_exists(tag, env):
        raise AutoSyncError(f"Tag {tag} already exists on origin")

    run(["git", "add", "-A"], env=env)
    staged_status = run(["git", "diff", "--cached", "--name-status"], env=env)
    forbidden = find_forbidden_staged_files(staged_status)
    if forbidden:
        raise AutoSyncError(f"Forbidden files staged: {forbidden}")

    has_staged = subprocess.run(
        ["git", "diff", "--cached", "--quiet"], cwd=str(REPO_ROOT), env=env, check=False
    ).returncode != 0
    if has_staged:
        run(["git", "commit", "-m", f"release: OpenAsk {tag} (auto-sync upstream {base_tag})"], env=env, capture=False)

    local_tag = subprocess.run(
        ["git", "rev-parse", "--verify", f"refs/tags/{tag}"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        check=False,
    )
    if local_tag.returncode != 0:
        run(["git", "tag", "-a", tag, "-m", f"OpenAsk {tag}"], env=env, capture=False)

    run(["git", "push", "origin", expected_branch, tag], env=env, capture=False)

    run(
        [
            "gh", "release", "create", tag,
            "--repo", github_repo,
            "--target", expected_branch,
            "--title", f"OpenAsk {tag}",
            "--notes-file", str(notes_path),
            "--latest",
            str(arm64_apk),
            str(universal_apk),
        ],
        env=env,
        capture=False,
    )

    rel_meta = json.loads(
        run(["gh", "release", "view", tag, "--repo", github_repo, "--json", "tagName,assets"], env=env)
    )
    uploaded = {a["name"]: (int(a["size"]), a["state"]) for a in rel_meta.get("assets", [])}
    for apk in (arm64_apk, universal_apk):
        if uploaded.get(apk.name) != (apk.stat().st_size, "uploaded"):
            raise AutoSyncError(f"Uploaded asset mismatch for {apk.name}: {uploaded.get(apk.name)}")
    latest_tag = run(["gh", "api", f"repos/{github_repo}/releases/latest", "-q", ".tag_name"], env=env).strip()
    if latest_tag != tag:
        raise AutoSyncError(f"GitHub latest release is {latest_tag}, expected {tag}")

    run(["git", "pull", "--ff-only", "origin", "main"], cwd=site_repo, env=env, capture=False)
    sync_data = sync_site.sync_site(
        site_dir=site_dir,
        version=version,
        date_str=args.date,
        notes_text=notes_text,
        apk_path=arm64_apk,
        package_name=cfg["application_id"],
        github_repo=github_repo,
    )
    run(["git", "add", "site/index.html", "site/releases.json", "site/update.json"], cwd=site_repo, env=env)
    site_dirty = subprocess.run(
        ["git", "diff", "--cached", "--quiet"], cwd=str(site_repo), env=env, check=False
    ).returncode != 0
    if site_dirty:
        run(
            ["git", "commit", "-m", f"release: sync OpenAsk {tag} APK downloads and changelog"],
            cwd=site_repo,
            env=env,
            capture=False,
        )
        run(["git", "push", "origin", "main"], cwd=site_repo, env=env, capture=False)

    run(
        ["npx", "wrangler", "pages", "deploy", "site", "--project-name", "openask", "--branch", "main"],
        cwd=site_repo,
        env=env,
        capture=False,
    )

    cf_token = env["CLOUDFLARE_API_TOKEN"]
    domain = urlparse(cfg["website"]).netloc or "openask.ai"
    zones = _cf_api("GET", f"/zones?name={domain}", token=cf_token).get("result", [])
    if not zones:
        raise AutoSyncError(f"Cloudflare zone not found for {domain}")
    zone_id = zones[0]["id"]
    _cf_api("POST", f"/zones/{zone_id}/purge_cache", token=cf_token, body={"purge_everything": True})

    apk_url = sync_data["latest"]["apkUrl"]
    expected_sha = sync_data["latest"]["sha256"]
    expected_size = arm64_apk.stat().st_size
    mirror_urls = [
        f"https://edgeone.gh-proxy.org/{apk_url}",
        f"https://gh-proxy.com/{apk_url}",
        apk_url,
    ]
    last_err = ""
    for attempt in range(3):
        try:
            _, _, rel_body = _http_probe("GET", f"https://{domain}/releases.json")
            _, _, upd_body = _http_probe("GET", f"https://{domain}/update.json")
            rel_json = json.loads(rel_body.decode("utf-8"))
            upd_json = json.loads(upd_body.decode("utf-8"))
            if rel_json.get("latest", {}).get("version") != version or rel_json.get("latest", {}).get("sha256") != expected_sha:
                raise AutoSyncError(f"Live releases.json mismatch: {rel_json.get('latest', {}).get('version')}")
            if upd_json.get("version") != version or upd_json.get("assets", {}).get("arm64", {}).get("size") != expected_size:
                raise AutoSyncError(f"Live update.json mismatch: {upd_json.get('version')}")
            for url in mirror_urls:
                status, headers, _ = _http_probe("HEAD", url)
                if status != 200 or int(headers.get("content-length", "0")) != expected_size:
                    raise AutoSyncError(f"Mirror check failed for {url}: status={status}, length={headers.get('content-length')}")
            last_err = ""
            break
        except (AutoSyncError, urllib.error.URLError, json.JSONDecodeError, ValueError) as exc:
            last_err = str(exc)
            if attempt < 2:
                time.sleep(3)
    if last_err:
        raise AutoSyncError(f"Live site verification failed after retries: {last_err}")

    print(
        json.dumps(
            {
                "published_tag": tag,
                "release_url": f"https://github.com/{github_repo}/releases/tag/{tag}",
                "site_url": f"https://{domain}/",
                "arm64_apk_url": apk_url,
                "arm64_size": expected_size,
                "arm64_sha256": expected_sha,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("precheck").set_defaults(func=cmd_precheck)
    sub.add_parser("status").set_defaults(func=cmd_status)

    p_sync = sub.add_parser("sync")
    p_sync.add_argument("--tag", default="", help="Optional explicit upstream tag vX.Y.Z")
    p_sync.add_argument("--site-repo", default=str(DEFAULT_SITE_REPO), help="Path to openask-site repository")
    p_sync.set_defaults(func=cmd_sync)

    p_pub = sub.add_parser("publish")
    p_pub.add_argument("--version", required=True, help="Target OpenAsk version X.Y.Z-oa.N")
    p_pub.add_argument("--notes-file", required=True, help="Markdown file with ### 中文 and ### English bullets")
    p_pub.add_argument("--site-repo", default=str(DEFAULT_SITE_REPO), help="Path to openask-site repository")
    p_pub.add_argument(
        "--date",
        default=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        help="Release date YYYY-MM-DD (default: today UTC)",
    )
    p_pub.set_defaults(func=cmd_publish)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except AutoSyncError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2 if args.command == "precheck" else 1


if __name__ == "__main__":
    sys.exit(main())
