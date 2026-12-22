#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for auto_sync_upstream pure helpers."""

import unittest

import auto_sync_upstream as mod


class AutoSyncUpstreamTest(unittest.TestCase):
    def test_parse_github_slug_supports_https_and_ssh(self):
        self.assertEqual(
            mod.parse_github_slug("https://github.com/example-org/upstream-app.git"),
            "example-org/upstream-app",
        )
        self.assertEqual(
            mod.parse_github_slug("git@github.com:example-org/upstream-app.git"),
            "example-org/upstream-app",
        )
        with self.assertRaises(mod.AutoSyncError):
            mod.parse_github_slug("https://gitlab.com/example-org/upstream-app.git")

    def test_parse_base_semver_rejects_prerelease_tags(self):
        self.assertEqual(mod.parse_base_semver("0.1.67-oa.1"), (0, 1, 67))
        self.assertEqual(mod.parse_base_semver("v0.1.68"), (0, 1, 68))
        for bad in ("v0.1.68-rc1", "v0.1.68-beta.1", "0.2", "invalid"):
            with self.assertRaises(mod.AutoSyncError, msg=bad):
                mod.parse_base_semver(bad)

    def test_compute_sync_plan_handles_up_to_date_newer_and_prereleases(self):
        up_to_date = mod.compute_sync_plan(
            "0.1.67-oa.1",
            72,
            {"tag_name": "v0.1.67", "draft": False, "prerelease": False},
        )
        self.assertFalse(up_to_date["needs_sync"])

        draft = mod.compute_sync_plan(
            "0.1.67-oa.1",
            72,
            {"tag_name": "v0.1.68", "draft": True, "prerelease": False},
        )
        self.assertFalse(draft["needs_sync"])

        prerelease = mod.compute_sync_plan(
            "0.1.67-oa.1",
            72,
            {"tag_name": "v0.1.68-rc1", "draft": False, "prerelease": True},
        )
        self.assertFalse(prerelease["needs_sync"])

        newer = mod.compute_sync_plan(
            "0.1.67-oa.1",
            72,
            {
                "tag_name": "v0.1.68",
                "draft": False,
                "prerelease": False,
                "published_at": "2026-12-20T00:00:00Z",
                "html_url": "https://github.com/example-org/upstream-app/releases/tag/v0.1.68",
                "body": "Release notes",
            },
        )
        self.assertTrue(newer["needs_sync"])
        self.assertEqual(newer["upstream_tag"], "v0.1.68")
        self.assertEqual(newer["target_version"], "0.1.68-oa.1")
        self.assertEqual(newer["target_version_code"], 73)

    def test_update_openask_yaml_version_replaces_exact_fields(self):
        sample = (
            "android:\n"
            '  application_id: "ai.openask.app"\n'
            '  version_name: "0.1.67-oa.1"\n'
            "  version_code: 72\n"
        )
        out = mod.update_openask_yaml_version(sample, "0.1.68-oa.1", 73)
        self.assertIn('  version_name: "0.1.68-oa.1"', out)
        self.assertIn("  version_code: 73", out)

    def test_find_forbidden_staged_files_allows_deletions_and_blocks_secrets(self):
        sample = "\n".join(
            [
                "M\tbrand/openask.yaml",
                "D\tapp/signing/mika.lineage",
                "A\tsecret/release.p12",
                "M\t.env.local",
                "A\tconfig/.env.production",
                "A\tapp/build/outputs/apk/release/app.apk",
            ]
        )
        bad = mod.find_forbidden_staged_files(sample)
        self.assertEqual(
            bad,
            [
                "A\tsecret/release.p12",
                "M\t.env.local",
                "A\tconfig/.env.production",
                "A\tapp/build/outputs/apk/release/app.apk",
            ],
        )


if __name__ == "__main__":
    unittest.main()
