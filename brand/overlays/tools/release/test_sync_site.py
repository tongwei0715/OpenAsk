import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import sync_site

SAMPLE_HTML = """<!doctype html>
<html>
  <body>
    <span class="hero-version-tag tabular" id="hero-version-tag">v0.1.60</span>
    <span class="release-version-badge tabular" id="changelog-latest-version">v0.1.60</span>
    <time class="release-date tabular" id="changelog-latest-date" datetime="2026-12-01">2026-12-01</time>
    <ul class="release-highlights" id="changelog-highlights-list">
      <li class="release-highlight-item">old</li>
    </ul>
    <span class="archive-count tabular" id="archive-count">0 个版本</span>
    <span class="dl-btn-tag tabular" id="dl-primary-meta">v0.1.60</span>
    <script>
      // AUTO_RELEASE_INFO_START
      const DEFAULT_RELEASE_DATA = {"schemaVersion": 1, "latest": {"version": "0.1.60"}, "history": []};
      // AUTO_RELEASE_INFO_END
    </script>
  </body>
</html>
"""

BILINGUAL_NOTES = """### 中文
- 后台虚拟屏与悬浮胶囊：独立运行不占主屏。
- 安全门禁默认开启：验证码与剪贴板默认关闭。

### English
- Isolated background screen & floating capsule: keeps your main screen free.
- Safety gates enabled by default: SMS OTP and clipboard stay off until enabled.
"""


class SyncSiteTest(unittest.TestCase):
    def test_parse_bilingual_notes_requires_both_languages(self):
        parsed = sync_site.parse_bilingual_notes(BILINGUAL_NOTES)
        self.assertEqual(len(parsed["zh"]), 2)
        self.assertEqual(len(parsed["en"]), 2)
        with self.assertRaises(sync_site.SyncSiteError):
            sync_site.parse_bilingual_notes("### 中文\n- 仅中文\n")

    def test_pending_replace_latest_keeps_history_clean_and_clears_apk_url(self):
        with tempfile.TemporaryDirectory() as td:
            site = Path(td)
            (site / "index.html").write_text(SAMPLE_HTML, encoding="utf-8")
            initial = {
                "schemaVersion": 1,
                "packageName": "ai.openask.app",
                "releasesPageUrl": "https://github.com/tongwei0715/OpenAsk/releases",
                "latest": {"version": "0.1.67", "tag": "v0.1.67", "date": "2026-12-17", "highlights": {"zh": ["旧"], "en": ["old"]}},
                "history": [{"version": "0.1.61", "tag": "v0.1.61", "date": "2026-12-10", "size": "", "highlights": {"zh": ["a"], "en": ["a"]}}],
            }
            (site / "releases.json").write_text(json.dumps(initial), encoding="utf-8")

            sync_site.sync_site(
                site_dir=site,
                version="0.1.67-oa.1",
                date_str="2026-12-18",
                notes_text=BILINGUAL_NOTES,
                pending=True,
                replace_latest=True,
                package_name="ai.openask.app",
                github_repo="tongwei0715/OpenAsk",
            )

            rel = json.loads((site / "releases.json").read_text(encoding="utf-8"))
            self.assertEqual(rel["latest"]["version"], "0.1.67-oa.1")
            self.assertEqual(rel["latest"]["tag"], "v0.1.67-oa.1")
            self.assertEqual(rel["latest"]["apkUrl"], "")
            self.assertEqual(rel["latest"]["sha256"], "")
            self.assertEqual([h["version"] for h in rel["history"]], ["0.1.61"])

            upd = json.loads((site / "update.json").read_text(encoding="utf-8"))
            self.assertEqual(upd["version"], "0.1.67-oa.1")
            self.assertEqual(upd["assets"]["arm64"]["size"], 0)
            self.assertEqual(upd["assets"]["arm64"]["url"], "")

            html_out = (site / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="hero-version-tag">v0.1.67-oa.1<', html_out)
            self.assertIn('id="changelog-latest-date" datetime="2026-12-18">2026-12-18<', html_out)
            self.assertIn('id="archive-count">1 个版本<', html_out)
            self.assertIn("<strong>后台虚拟屏与悬浮胶囊：</strong>", html_out)
            self.assertIn('"0.1.67-oa.1"', html_out)

    def test_release_with_apk_rotates_history_and_computes_sha256(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            site = root / "site"
            site.mkdir()
            (site / "index.html").write_text(SAMPLE_HTML, encoding="utf-8")
            (site / "releases.json").write_text(
                json.dumps(
                    {
                        "schemaVersion": 1,
                        "latest": {
                            "version": "0.1.67-oa.1",
                            "tag": "v0.1.67-oa.1",
                            "date": "2026-12-18",
                            "size": "",
                            "highlights": {"zh": ["首版"], "en": ["initial"]},
                        },
                        "history": [],
                    }
                ),
                encoding="utf-8",
            )
            apk = root / "OpenAsk-v0.1.68-oa.1-arm64.apk"
            payload = b"PK\x03\x04" + b"\xab" * (2 * 1024 * 1024 + 512)
            apk.write_bytes(payload)
            expected_sha = hashlib.sha256(payload).hexdigest()

            sync_site.sync_site(
                site_dir=site,
                version="0.1.68-oa.1",
                date_str="2026-12-20",
                notes_text=BILINGUAL_NOTES,
                apk_path=apk,
                package_name="ai.openask.app",
                github_repo="tongwei0715/OpenAsk",
            )

            rel = json.loads((site / "releases.json").read_text(encoding="utf-8"))
            self.assertEqual(rel["latest"]["version"], "0.1.68-oa.1")
            self.assertEqual(rel["latest"]["sha256"], expected_sha)
            self.assertEqual(rel["latest"]["size"], "2.0 MB")
            self.assertEqual(
                rel["latest"]["apkUrl"],
                "https://github.com/tongwei0715/OpenAsk/releases/download/v0.1.68-oa.1/OpenAsk-v0.1.68-oa.1-arm64.apk",
            )
            self.assertEqual([h["version"] for h in rel["history"]], ["0.1.67-oa.1"])

            upd = json.loads((site / "update.json").read_text(encoding="utf-8"))
            self.assertEqual(upd["assets"]["arm64"]["size"], len(payload))
            self.assertEqual(upd["assets"]["arm64"]["sha256"], expected_sha)

            html_out = (site / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="dl-primary-meta">v0.1.68-oa.1 · 2.0 MB<', html_out)
            self.assertIn('id="archive-count">1 个版本<', html_out)

    def test_static_download_anchors_sync_between_ready_and_pending(self):
        rich_html = """<!doctype html>
<html>
  <body>
    <a class="btn" href="#download" data-apk-download>获取客户端</a>
    <span class="hero-version-tag tabular" id="hero-version-tag">v0.1.67-oa.1</span>
    <span class="release-version-badge tabular" id="changelog-latest-version">v0.1.67-oa.1</span>
    <time class="release-date tabular" id="changelog-latest-date" datetime="2026-12-18">2026-12-18</time>
    <span class="release-status-badge tabular" id="changelog-latest-status" data-ready="false">首发打包中</span>
    <ul class="release-highlights" id="changelog-highlights-list">
      <li class="release-highlight-item">old</li>
    </ul>
    <span class="archive-count tabular" id="archive-count">0 个版本</span>
    <p class="closing-status-pill tabular" id="download-status-pill" data-ready="false">待发布</p>
    <a class="btn" id="dl-cn-primary" href="#changelog" data-channel-state="pending">
      <span class="dl-btn-tag tabular" id="dl-primary-meta">v0.1.67-oa.1</span>
    </a>
    <a class="btn" id="dl-cn-backup" href="#changelog" data-channel-state="pending">backup</a>
    <a class="btn" id="dl-global" href="https://github.com/tongwei0715/OpenAsk/releases" target="_blank" rel="noopener noreferrer" data-channel-state="releases">global</a>
    <p class="closing-sha256 tabular" id="download-sha256" hidden></p>
    <script>
      // AUTO_RELEASE_INFO_START
      const DEFAULT_RELEASE_DATA = {"schemaVersion": 1, "latest": {"version": "0.1.67-oa.1"}, "history": []};
      // AUTO_RELEASE_INFO_END
    </script>
  </body>
</html>
"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            site = root / "site"
            site.mkdir()
            (site / "index.html").write_text(rich_html, encoding="utf-8")
            apk = root / "OpenAsk-v0.1.68-oa.1-arm64.apk"
            apk.write_bytes(b"PK\x03\x04" + b"\x00" * 1048576)

            sync_site.sync_site(
                site_dir=site,
                version="0.1.68-oa.1",
                date_str="2026-12-20",
                notes_text=BILINGUAL_NOTES,
                apk_path=apk,
                package_name="ai.openask.app",
                github_repo="tongwei0715/OpenAsk",
            )
            ready_html = (site / "index.html").read_text(encoding="utf-8")
            expected_url = "https://github.com/tongwei0715/OpenAsk/releases/download/v0.1.68-oa.1/OpenAsk-v0.1.68-oa.1-arm64.apk"
            self.assertIn(f'href="https://edgeone.gh-proxy.org/{expected_url}"', ready_html)
            self.assertIn(f'href="https://gh-proxy.com/{expected_url}"', ready_html)
            self.assertIn(f'id="dl-global" href="{expected_url}"', ready_html)
            self.assertIn('id="changelog-latest-status" data-ready="true">1.0 MB · 可直链下载<', ready_html)
            self.assertIn('id="download-status-pill" data-ready="true">v0.1.68-oa.1 正式版已就绪', ready_html)
            self.assertIn('id="download-sha256">SHA-256: ', ready_html)
            self.assertNotIn('target="_blank"', ready_html)

            sync_site.sync_site(
                site_dir=site,
                version="0.1.68-oa.1",
                date_str="2026-12-20",
                notes_text=BILINGUAL_NOTES,
                pending=True,
                replace_latest=True,
                package_name="ai.openask.app",
                github_repo="tongwei0715/OpenAsk",
            )
            pending_html = (site / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="dl-cn-primary" href="#changelog"', pending_html)
            self.assertIn('id="dl-cn-backup" href="#changelog"', pending_html)
            self.assertNotIn('href="#download" download', pending_html)
            self.assertIn('href="#download" data-apk-download', pending_html)
            self.assertIn('id="changelog-latest-status" data-ready="false">首发打包中<', pending_html)
            self.assertIn('id="download-sha256" hidden></p>', pending_html)


if __name__ == "__main__":
    unittest.main()
