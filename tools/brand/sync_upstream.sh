#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Clean upstream tag replay for OpenAsk (never uses `git merge upstream/*`).
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <upstream-tag>   (e.g. $0 v0.1.60)" >&2
  exit 2
fi

TAG="$1"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

if ! git rev-parse --verify "refs/tags/${TAG}" >/dev/null 2>&1; then
  echo "ERROR: tag '${TAG}' not found. Run 'git fetch upstream --tags' first." >&2
  exit 1
fi

if [[ -n "$(git status --porcelain)" ]]; then
  echo "ERROR: working tree is not clean. Commit or stash your OpenAsk state before syncing." >&2
  exit 1
fi

SOURCE_REF="$(git rev-parse --verify HEAD)"
SOURCE_LABEL="$(git rev-parse --abbrev-ref HEAD)"
TARGET_BRANCH="openask/sync-${TAG}"

if git rev-parse --verify "refs/heads/${TARGET_BRANCH}" >/dev/null 2>&1; then
  echo "ERROR: branch '${TARGET_BRANCH}' already exists." >&2
  exit 1
fi

# Verify mandatory OpenAsk vault directories exist on current HEAD before switching branches.
for required in brand tools/brand; do
  if ! git cat-file -e "${SOURCE_REF}:${required}" 2>/dev/null; then
    echo "ERROR: mandatory vault path '${required}' not committed on ${SOURCE_LABEL} (${SOURCE_REF})." >&2
    exit 1
  fi
done

if ! python3 -c "import yaml, PIL" >/dev/null 2>&1; then
  echo "ERROR: python3 requires PyYAML (yaml) and Pillow (PIL) before syncing upstream." >&2
  exit 1
fi

echo "==> Creating clean branch '${TARGET_BRANCH}' from '${TAG}' (preserving OpenAsk vault from '${SOURCE_LABEL}')"
git checkout -b "${TARGET_BRANCH}" "${TAG}"

# Restore OpenAsk vault, tooling, and governance docs from previous commit.
REQUIRED_VAULT_PATHS=(
  brand
  tools/brand
)
OPTIONAL_DOC_PATHS=(
  AGENTS.md
  AI_DEV_HANDOFF.md
  PROJECT_DEV_SPEC.md
  DEVELOPMENT_LOG.md
  docs/openask
)
for p in "${REQUIRED_VAULT_PATHS[@]}"; do
  git checkout "${SOURCE_REF}" -- "${p}"
done
for p in "${OPTIONAL_DOC_PATHS[@]}"; do
  if git cat-file -e "${SOURCE_REF}:${p}" 2>/dev/null; then
    git checkout "${SOURCE_REF}" -- "${p}"
  fi
done

echo "==> Step 1/4: apply_brand.py (Layer 1 icons + rebrand + brand/overlays/)"
python3 tools/brand/apply_brand.py

echo "==> Step 2/4: build_icons --self-test"
python3 tools/brand/build_icons.py --self-test

echo "==> Step 3/4: apply Layer 2 UI patches (brand/patches/*.patch)"
shopt -s nullglob
PATCHES=(brand/patches/*.patch)
shopt -u nullglob
for patch in "${PATCHES[@]}"; do
  if [[ -s "$patch" ]]; then
    echo "    applying ${patch}"
    if ! git apply --check "$patch"; then
      echo "ERROR: patch '${patch}' drifted against upstream ${TAG}." >&2
      echo "Resolve conflicts with: git apply --reject ${patch} && python3 tools/brand/manage_patches.py export --base ${TAG}" >&2
      exit 1
    fi
    git apply "$patch"
  fi
done

echo "==> Step 4/4: brand, vault, residue & i18n verification"
python3 tools/brand/apply_brand.py --verify
python3 tools/brand/manage_patches.py --verify --base "${TAG}"
python3 tools/brand/check_residue.py
python3 tools/i18n/translations.py check

echo ""
echo "Sync replay onto ${TAG} succeeded on branch '${TARGET_BRANCH}'."
echo "Next steps:"
echo "  1. Update version_name / version_code in brand/openask.yaml and re-run python3 tools/brand/apply_brand.py"
echo "  2. Run ./tools/check.sh core, ./tools/check.sh cli, ./tools/check.sh app sequentially"
echo "  3. Build debug APK and complete real-device verification before pushing."
