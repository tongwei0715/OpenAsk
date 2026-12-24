#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate OpenAsk README dual-theme SVG CTA buttons into docs/media/openask/."""

from __future__ import annotations

import html

from brand_config import ROOT, load_config

OUT_REL = "docs/media/openask"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Noto Sans CJK SC', 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "light": {
        "pri_fg": "#FFFFFF",
        "pri_sub": "#D7E1FF",
        "sec_bg": "#FFFFFF",
        "sec_fg": "#0B1B33",
        "sec_sub": "#516178",
        "sec_border": "#C5D0DF",
    },
    "dark": {
        "pri_fg": "#05070B",
        "pri_sub": "#0E1D3B",
        "sec_bg": "#0F141D",
        "sec_fg": "#F5F5F5",
        "sec_sub": "#A4B2C4",
        "sec_border": "#313D50",
    },
}


def render_button(
    kind: str,
    lang: str,
    theme_name: str,
    version: str,
    site_label: str,
    *,
    brand_name: str,
    cobalt: str,
) -> str:
    t = THEMES[theme_name]
    w, h = 360, 76
    esc_brand = html.escape(brand_name)
    esc_cobalt = html.escape(cobalt)
    esc_ver = html.escape(version)
    esc_site = html.escape(site_label)
    if kind == "download":
        bg, fg, sub, border = esc_cobalt, t["pri_fg"], t["pri_sub"], esc_cobalt
        if lang == "en":
            kicker, label = "ANDROID 10+ · ARM64 APK", f"Download v{esc_ver}"
            title = f"Download {esc_brand} APK v{esc_ver}"
        else:
            kicker, label = "ANDROID 10+ · ARM64 安装包", f"下载 APK v{esc_ver}"
            title = f"下载 {esc_brand} 安卓安装包 v{esc_ver}"
        icon = (
            f'<g fill="none" stroke="{fg}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M 38 25 V 45 M 30 37 L 38 45 L 46 37 M 28 51 H 48" /></g>'
        )
        arrow = (
            f'<path fill="none" stroke="{fg}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" '
            f'd="M 328 28 V 46 M 321 39 L 328 46 L 335 39" />'
        )
    else:
        bg, fg, sub, border = t["sec_bg"], t["sec_fg"], t["sec_sub"], t["sec_border"]
        if lang == "en":
            kicker, label = "OFFICIAL WEBSITE · 3 CHANNELS", f"Visit {esc_site}"
            title = f"Visit {esc_brand} official website {esc_site}"
        else:
            kicker, label = "官方网站 · 三通道直链下载", f"访问 {esc_site} 官网"
            title = f"访问 {esc_brand} 官方网站 {esc_site}"
        icon = (
            f'<g transform="translate(20 20) scale(0.36)" fill="none" stroke="{esc_cobalt}" stroke-width="8.5" stroke-linecap="round">'
            f'<path d="M 20.84 47.08 A 32.08 32.08 0 0 1 52.92 79.16" />'
            f'<path d="M 20.84 61.34 A 17.82 17.82 0 0 1 38.66 79.16" />'
            f'<path d="M 79.16 52.92 A 32.08 32.08 0 0 1 47.08 20.84" />'
            f'<path d="M 79.16 38.66 A 17.82 17.82 0 0 1 61.34 20.84" /></g>'
        )
        arrow = (
            f'<path fill="none" stroke="{fg}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" '
            f'd="M 322 44 L 334 32 M 325 32 H 334 V 41" />'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-labelledby="btn-title btn-desc">\n'
        f'  <title id="btn-title">{title}</title>\n'
        f'  <desc id="btn-desc">{label} — {kicker}</desc>\n'
        f'  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="{bg}" stroke="{border}" stroke-width="1.5" />\n'
        f'  {icon}\n'
        f'  <text x="68" y="29" font-family="{MONO}" font-size="12.5" font-weight="600" letter-spacing="0.4" fill="{sub}">{kicker}</text>\n'
        f'  <text x="68" y="55" font-family="{SANS}" font-size="21" font-weight="700" fill="{fg}">{label}</text>\n'
        f'  {arrow}\n'
        f'</svg>\n'
    )


def render_all(cfg: dict) -> dict[str, str]:
    """Return {repo_relative_path: svg_text} for all 8 dual-theme EN/ZH CTA buttons."""
    brand_name = str(cfg["brand"]["name"])
    version = str(cfg["android"]["version_name"])
    site_label = str(cfg["links"]["website_label"])
    cobalts = {
        "light": str(cfg["colors"]["cobalt"]),
        "dark": str(cfg["colors"]["dark_cobalt"]),
    }
    out: dict[str, str] = {}
    for kind in ("website", "download"):
        for lang in ("en", "zh"):
            for theme in ("light", "dark"):
                rel = f"{OUT_REL}/btn-{kind}-{lang}-{theme}.svg"
                out[rel] = render_button(
                    kind,
                    lang,
                    theme,
                    version,
                    site_label,
                    brand_name=brand_name,
                    cobalt=cobalts[theme],
                )
    return out


def main() -> None:
    cfg = load_config()
    for rel, svg in render_all(cfg).items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(svg, encoding="utf-8")
        print(rel)


if __name__ == "__main__":
    main()
