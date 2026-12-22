#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export and verify Layer-2 OpenAsk UI patches against clean upstream + Layer-1 rebrand.

How the three-layer vault protects deep customizations across upstream tag syncs:
  Layer 1: brand/openask.yaml + brand/assets/ + brand/overlays/ -> tools/brand/apply_brand.py
  Layer 2: brand/patches/*.patch -> minimal hooks & style diffs on upstream files

Usage:
  python3 tools/brand/manage_patches.py export             # regenerate 01-openask-gemini-ui.patch
  python3 tools/brand/manage_patches.py --verify           # fail loud on any unaccounted diff
  python3 tools/brand/manage_patches.py --verify --base v0.1.59
"""

from __future__ import annotations

import argparse
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from brand_config import ROOT, load_config

PATCH_DIR = ROOT / "brand/patches"
UI_PATCH = PATCH_DIR / "01-openask-gemini-ui.patch"
GOLDEN_PATCH = PATCH_DIR / "02-core-test-goldens.patch"
SCOPED_PREFIXES = ("app/", "core/")


class PatchError(RuntimeError):
    pass


def _run(cmd: list[str], *, cwd: Path, check: bool = True, capture: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        check=False,
    )
    if check and proc.returncode != 0:
        raise PatchError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr or proc.stdout}")
    return proc


def _resolve_base_ref(explicit: str | None) -> str:
    if explicit:
        _run(["git", "rev-parse", "--verify", explicit], cwd=ROOT)
        return explicit
    cfg = load_config()
    ver = str(cfg["android"]["version_name"])
    upstream_tag = "v" + ver.split("-oa.", 1)[0]
    branch_proc = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, check=False)
    branch = branch_proc.stdout.strip() if branch_proc.returncode == 0 else ""
    if branch.startswith("openask/sync-v"):
        branch_tag = branch.removeprefix("openask/sync-")
        if branch_tag != upstream_tag:
            raise PatchError(
                f"Branch '{branch}' targets '{branch_tag}', but brand/openask.yaml version_name '{ver}' "
                f"resolves to '{upstream_tag}'. Update brand/openask.yaml or pass --base {branch_tag}."
            )
    probe = _run(["git", "rev-parse", "--verify", f"refs/tags/{upstream_tag}"], cwd=ROOT, check=False)
    if probe.returncode == 0:
        return upstream_tag
    raise PatchError(
        f"Upstream base tag '{upstream_tag}' not found locally. "
        "Run 'git fetch upstream --tags' or pass --base <tag>."
    )


def _list_scoped_tracked(base_ref: str) -> list[str]:
    proc = _run(["git", "ls-tree", "-r", "--name-only", base_ref, "--", *SCOPED_PREFIXES], cwd=ROOT)
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def _prepare_layer1_sandbox(tmp: Path, base_ref: str) -> None:
    archive = subprocess.run(
        ["git", "archive", base_ref],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if archive.returncode != 0:
        raise PatchError(f"git archive {base_ref} failed: {archive.stderr.decode('utf-8', 'replace')}")
    with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:") as tf:
        tf.extractall(path=tmp)

    # Copy current brand/ and tools/brand/ so sandbox runs exact current Layer-1 rules.
    for rel in ("brand", "tools/brand"):
        src = ROOT / rel
        dst = tmp / rel
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)

    # Initialize throwaway git repo so git diff / git apply work cleanly inside sandbox.
    _run(["git", "init", "-q"], cwd=tmp)
    _run(["git", "config", "user.name", "openask-patch-tool"], cwd=tmp)
    _run(["git", "config", "user.email", "patch@openask.local"], cwd=tmp)
    _run(["git", "config", "commit.gpgsign", "false"], cwd=tmp)

    # Run Layer-1 rebrand (icons + YAML rules + overlays) completely inside sandbox.
    proc = _run([sys.executable, str(tmp / "tools/brand/apply_brand.py")], cwd=tmp)
    _ = proc

    # Commit the Layer-1 baseline in sandbox.
    _run(["git", "add", "-A"], cwd=tmp)
    _run(["git", "commit", "-q", "-m", "layer1-baseline"], cwd=tmp)


def _sync_workspace_scoped_into_sandbox(tmp: Path, tracked_scoped: list[str]) -> list[str]:
    """Copy modified tracked files from workspace into sandbox; return list of differing paths."""
    changed: list[str] = []
    for rel in tracked_scoped:
        ws_file = ROOT / rel
        sb_file = tmp / rel
        if not ws_file.exists():
            if sb_file.exists():
                sb_file.unlink()
                changed.append(rel)
            continue
        ws_bytes = ws_file.read_bytes()
        sb_bytes = sb_file.read_bytes() if sb_file.exists() else None
        if ws_bytes != sb_bytes:
            sb_file.parent.mkdir(parents=True, exist_ok=True)
            sb_file.write_bytes(ws_bytes)
            changed.append(rel)
    return changed


def _list_workspace_scoped_files() -> set[str]:
    """Return every non-ignored existing file under SCOPED_PREFIXES (both tracked and untracked)."""
    roots = [p.rstrip("/") for p in SCOPED_PREFIXES]
    proc = _run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", *roots],
        cwd=ROOT,
    )
    return {
        line.strip()
        for line in proc.stdout.splitlines()
        if line.strip() and (ROOT / line.strip()).is_file()
    }


def _list_sandbox_scoped_files(tmp: Path) -> set[str]:
    out: set[str] = set()
    for prefix in SCOPED_PREFIXES:
        root = tmp / prefix.rstrip("/")
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            rel = p.relative_to(tmp)
            if p.is_file() and p.name != ".DS_Store" and "build" not in rel.parts:
                out.add(str(rel))
    return out


def _find_unmanaged_new_files(tmp: Path, tracked_scoped: list[str]) -> list[str]:
    """Fail if any non-ignored file under SCOPED_PREFIXES (even if already git-added/committed)
    does not come from base_ref or Layer-1 rebrand/icons/overlays."""
    tracked_set = set(tracked_scoped)
    unmanaged: list[str] = []
    for rel in sorted(_list_workspace_scoped_files()):
        if rel in tracked_set:
            continue
        sb_file = tmp / rel
        ws_file = ROOT / rel
        if not sb_file.is_file() or sb_file.read_bytes() != ws_file.read_bytes():
            unmanaged.append(rel)
    return unmanaged


def do_export(base_ref: str) -> int:
    tracked_scoped = _list_scoped_tracked(base_ref)
    with tempfile.TemporaryDirectory(prefix="openask-patch-") as td:
        tmp = Path(td)
        _prepare_layer1_sandbox(tmp, base_ref)
        unmanaged = _find_unmanaged_new_files(tmp, tracked_scoped)
        if unmanaged:
            print("ERROR: Found new source files not registered in brand/overlays/:", file=sys.stderr)
            for p in unmanaged:
                print(f"  - {p}", file=sys.stderr)
            return 1
        changed = _sync_workspace_scoped_into_sandbox(tmp, tracked_scoped)

        core_main_edits = [p for p in changed if p.startswith("core/src/main/")]
        if core_main_edits:
            print("ERROR: Red Line 2 violation — Layer-2 diff found under core/src/main/:", file=sys.stderr)
            for p in core_main_edits:
                print(f"  - {p}", file=sys.stderr)
            return 1

        ui_changed = [p for p in changed if p.startswith("app/")]
        golden_changed = [p for p in changed if p.startswith("core/src/test/")]
        other_changed = [p for p in changed if p not in ui_changed and p not in golden_changed]
        if other_changed:
            print("ERROR: Unexpected Layer-2 diff outside app/ and core/src/test/:", file=sys.stderr)
            for p in other_changed:
                print(f"  - {p}", file=sys.stderr)
            return 1

        PATCH_DIR.mkdir(parents=True, exist_ok=True)
        ui_patch_text = _run(["git", "diff", "--binary", "--", "app/"], cwd=tmp).stdout
        UI_PATCH.write_text(ui_patch_text, encoding="utf-8")

        golden_patch_text = _run(["git", "diff", "--binary", "--", "core/src/test/"], cwd=tmp).stdout
        if golden_patch_text.strip():
            GOLDEN_PATCH.write_text(golden_patch_text, encoding="utf-8")
        elif GOLDEN_PATCH.exists():
            GOLDEN_PATCH.unlink()

        # Reset sandbox back to Layer-1 baseline and verify clean git apply for all patches.
        _run(["git", "checkout", "--", "."], cwd=tmp)
        for patch in sorted(PATCH_DIR.glob("*.patch")):
            if patch.read_text(encoding="utf-8").strip():
                _run(["git", "apply", "--check", str(patch)], cwd=tmp)
                _run(["git", "apply", str(patch)], cwd=tmp)

        print(f"manage_patches.py export OK: {len(ui_changed)} app file(s) -> {UI_PATCH.relative_to(ROOT)}")
        for p in ui_changed:
            print(f"  * {p}")
        if golden_changed:
            print(f"manage_patches.py export OK: {len(golden_changed)} core test golden(s) -> {GOLDEN_PATCH.relative_to(ROOT)}")
    return 0


def do_verify(base_ref: str) -> int:
    tracked_scoped = _list_scoped_tracked(base_ref)
    patches = sorted(PATCH_DIR.glob("*.patch")) if PATCH_DIR.is_dir() else []
    with tempfile.TemporaryDirectory(prefix="openask-patch-verify-") as td:
        tmp = Path(td)
        _prepare_layer1_sandbox(tmp, base_ref)
        unmanaged = _find_unmanaged_new_files(tmp, tracked_scoped)
        if unmanaged:
            print("ERROR: Unregistered new files outside brand/overlays/:", file=sys.stderr)
            for p in unmanaged:
                print(f"  - {p}", file=sys.stderr)
            return 1
        for patch in patches:
            if not patch.read_text(encoding="utf-8").strip():
                continue
            _run(["git", "apply", "--check", str(patch)], cwd=tmp)
            _run(["git", "apply", str(patch)], cwd=tmp)

        drifted: list[str] = []
        all_paths = sorted(set(tracked_scoped) | _list_workspace_scoped_files() | _list_sandbox_scoped_files(tmp))
        for rel in all_paths:
            ws_file = ROOT / rel
            sb_file = tmp / rel
            ws_bytes = ws_file.read_bytes() if ws_file.is_file() else None
            sb_bytes = sb_file.read_bytes() if sb_file.is_file() else None
            if ws_bytes != sb_bytes:
                drifted.append(rel)

        if drifted:
            print("ERROR: Workspace differs from clean(base) + apply_brand.py + brand/patches/*.patch:", file=sys.stderr)
            for p in drifted:
                print(f"  - {p}", file=sys.stderr)
            print("Run `python3 tools/brand/manage_patches.py export` to capture intended UI diffs.", file=sys.stderr)
            return 1

    print(f"manage_patches.py --verify OK: 0 unaccounted diffs (base={base_ref}, patches={len(patches)}).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=["export", "verify"], default=None)
    parser.add_argument("--verify", action="store_true", help="Verify workspace matches Layer-1 + Layer-2 patches.")
    parser.add_argument("--base", default=None, help="Upstream git ref/tag to diff against (default: auto-detect tag).")
    args = parser.parse_args(argv)

    verify_mode = args.verify or args.action == "verify"
    export_mode = args.action == "export" and not args.verify
    if not verify_mode and not export_mode:
        parser.error("Specify `export` or `--verify`.")

    base_ref = _resolve_base_ref(args.base)
    try:
        return do_verify(base_ref) if verify_mode else do_export(base_ref)
    except PatchError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
