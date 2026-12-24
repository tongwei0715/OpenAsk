import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_site

SAMPLE_HTML = """<!doctype html>
<html>
  <body>
    <a class="btn" href="#download" data-apk-primary>获取客户端</a>
    <a href="#cases" data-apk-primary-note="keep">cases</a>
    <span data-id="hero-spec-text">ignore</span>
    <span id="hero-spec-text">v0.1.60 · Android 10+ · 免 Root</span>
    <span class="release-ver-tag" id="release-ver-tag">v0.1.60</span>
    <span class="release-status-pill" id="release-status-pill">打包准备中</span>
    <time class="release-date" id="release-date" datetime="2026-12-01">2026-12-01</time>
    <ul class="release-highlights" id="release-highlights"></ul>
    <span class="archive-count tabular" id="archive-count">0 个往期版本</span>
    <a class="channel-card is-primary" id="dl-cn-primary" href="#changelog">primary</a>
    <a class="channel-card" id="dl-cn-backup" href="#changelog">backup</a>
    <a class="channel-card" id="dl-global" href="https://github.com/tongwei0715/OpenAsk/releases" download-hint="keep" target="_blank" rel="noopener noreferrer">global</a>
    <span class="sha-line" id="dl-sha" hidden></span>
    <a class="btn" id="closing-primary" href="#download" data-apk-primary>获取 Android 安装包</a>
    <script>
      // AUTO_RELEASE_INFO_START
      window.DEFAULT_RELEASE_DATA = {"schemaVersion": 1, "latest": {"version": "0.1.60"}, "history": []};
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
            self.assertIn("window.DEFAULT_RELEASE_DATA = {", html_out)
            self.assertNotIn("const DEFAULT_RELEASE_DATA", html_out)
            self.assertIn('id="hero-spec-text">v0.1.67-oa.1 · Android 10+ · 免 Root<', html_out)
            self.assertIn('id="release-ver-tag">v0.1.67-oa.1<', html_out)
            self.assertIn('id="release-status-pill">打包准备中<', html_out)
            self.assertIn('id="release-date" datetime="2026-12-18">2026-12-18<', html_out)
            self.assertIn('id="archive-count">1 个往期版本<', html_out)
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
                            "version": "0.1.68-oa.1",
                            "tag": "v0.1.68-oa.1",
                            "date": "2026-12-20",
                            "size": "151.3 MB",
                            "highlights": {"zh": ["旧版"], "en": ["prev"]},
                        },
                        "history": [],
                    }
                ),
                encoding="utf-8",
            )
            apk = root / "OpenAsk-v0.1.71-oa.1-arm64.apk"
            payload = b"PK\x03\x04" + b"\xab" * (2 * 1024 * 1024 + 512)
            apk.write_bytes(payload)
            expected_sha = hashlib.sha256(payload).hexdigest()

            sync_site.sync_site(
                site_dir=site,
                version="0.1.71-oa.1",
                date_str="2026-12-22",
                notes_text=BILINGUAL_NOTES,
                apk_path=apk,
                package_name="ai.openask.app",
                github_repo="tongwei0715/OpenAsk",
            )

            rel = json.loads((site / "releases.json").read_text(encoding="utf-8"))
            self.assertEqual(rel["latest"]["version"], "0.1.71-oa.1")
            self.assertEqual(rel["latest"]["sha256"], expected_sha)
            self.assertEqual(rel["latest"]["size"], "2.0 MB")
            self.assertEqual(
                rel["latest"]["apkUrl"],
                "https://github.com/tongwei0715/OpenAsk/releases/download/v0.1.71-oa.1/OpenAsk-v0.1.71-oa.1-arm64.apk",
            )
            self.assertEqual([h["version"] for h in rel["history"]], ["0.1.68-oa.1"])

            upd = json.loads((site / "update.json").read_text(encoding="utf-8"))
            self.assertEqual(upd["assets"]["arm64"]["size"], len(payload))
            self.assertEqual(upd["assets"]["arm64"]["sha256"], expected_sha)

            html_out = (site / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="release-status-pill">2.0 MB · 三通道可直链下载<', html_out)
            self.assertIn('id="archive-count">1 个往期版本<', html_out)
            self.assertIn(f'id="dl-sha">SHA-256: {expected_sha}<', html_out)

    def test_static_download_anchors_sync_between_ready_and_pending(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            site = root / "site"
            site.mkdir()
            (site / "index.html").write_text(SAMPLE_HTML, encoding="utf-8")
            apk = root / "OpenAsk-v0.1.71-oa.1-arm64.apk"
            apk.write_bytes(b"PK\x03\x04" + b"\x00" * 1048576)

            sync_site.sync_site(
                site_dir=site,
                version="0.1.71-oa.1",
                date_str="2026-12-22",
                notes_text=BILINGUAL_NOTES,
                apk_path=apk,
                package_name="ai.openask.app",
                github_repo="tongwei0715/OpenAsk",
            )
            ready_html = (site / "index.html").read_text(encoding="utf-8")
            expected_url = "https://github.com/tongwei0715/OpenAsk/releases/download/v0.1.71-oa.1/OpenAsk-v0.1.71-oa.1-arm64.apk"
            cn_primary = f"https://edgeone.gh-proxy.org/{expected_url}"
            self.assertEqual(
                len(re.findall(rf'<a\b[^>]*href="{re.escape(cn_primary)}"[^>]*\bdownload\b[^>]*>', ready_html)),
                3,
            )
            self.assertIn(f'href="https://gh-proxy.com/{expected_url}" download', ready_html)
            self.assertIn(f'id="dl-global" href="{expected_url}" download', ready_html)
            self.assertIn('id="release-status-pill">1.0 MB · 三通道可直链下载<', ready_html)
            self.assertIn('id="dl-sha">SHA-256: ', ready_html)
            self.assertIn('download-hint="keep"', ready_html)
            self.assertIn('data-apk-primary-note="keep">cases<', ready_html)
            self.assertIn('<span data-id="hero-spec-text">ignore</span>', ready_html)
            self.assertNotIn('target="_blank"', ready_html)

            sync_site.sync_site(
                site_dir=site,
                version="0.1.71-oa.1",
                date_str="2026-12-22",
                notes_text=BILINGUAL_NOTES,
                pending=True,
                replace_latest=True,
                package_name="ai.openask.app",
                github_repo="tongwei0715/OpenAsk",
            )
            pending_html = (site / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="dl-cn-primary" href="#changelog"', pending_html)
            self.assertIn('id="dl-cn-backup" href="#changelog"', pending_html)
            self.assertRegex(
                pending_html,
                r'<a\b[^>]*\bid="dl-global"[^>]*\bdownload-hint="keep"[^>]*\btarget="_blank"[^>]*\brel="noopener noreferrer"[^>]*>',
            )
            self.assertNotIn('href="#download" download', pending_html)
            self.assertEqual(pending_html.count('href="#download" data-apk-primary'), 2)
            self.assertIn('id="release-status-pill">打包准备中<', pending_html)
            self.assertIn('id="dl-sha" hidden></span>', pending_html)

    def test_missing_required_anchor_fails_loud(self):
        broken_html = SAMPLE_HTML.replace('id="dl-sha"', 'id="dl-sha-moved"')
        with tempfile.TemporaryDirectory() as td:
            site = Path(td)
            (site / "index.html").write_text(broken_html, encoding="utf-8")
            with self.assertRaises(sync_site.SyncSiteError) as ctx:
                sync_site.sync_site(
                    site_dir=site,
                    version="0.1.71-oa.1",
                    date_str="2026-12-22",
                    notes_text=BILINGUAL_NOTES,
                    pending=True,
                    package_name="ai.openask.app",
                    github_repo="tongwei0715/OpenAsk",
                )
            self.assertIn("#dl-sha", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
