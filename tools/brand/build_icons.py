#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate OpenAsk Brand Mark v2 (Reciprocal Dialogue Waves) vector and raster assets from brand/openask.yaml."""

from __future__ import annotations

import argparse
import io
import math
import sys
import xml.etree.ElementTree as ET

from brand_config import ROOT, load_config

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"

# Canonical 100x100 geometry centered at (50, 50) with 180-deg rotational symmetry
SW = 6.8
R_IN = 16.5
R_OUT = 29.7
CX1, CY1 = 23.0, 77.0
CX2, CY2 = 77.0, 23.0

# Context scales
SCALE_APP = 1.08
SCALE_ADAPTIVE = 0.78
SCALE_MARK = 1.28


def _rgba(hex_color: str) -> tuple[int, int, int, int]:
    h = hex_color.strip().lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Expected 6-digit hex color, got {hex_color!r}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255


def _argb_hex(hex_color: str) -> str:
    h = hex_color.strip().lstrip("#").upper()
    if len(h) != 6:
        raise ValueError(f"Expected 6-digit hex color, got {hex_color!r}")
    return f"#FF{h}"


def _transform_pt(x: float, y: float, scale: float, center: float = 50.0) -> tuple[float, float]:
    return (
        center + (x - 50.0) * scale,
        center + (y - 50.0) * scale,
    )


def _arc_endpoints(cx: float, cy: float, r: float, deg_start: float, deg_end: float) -> tuple[float, float, float, float]:
    a0 = math.radians(deg_start)
    a1 = math.radians(deg_end)
    return (
        cx + r * math.cos(a0),
        cy + r * math.sin(a0),
        cx + r * math.cos(a1),
        cy + r * math.sin(a1),
    )


def _canonical_arcs(scale: float, center: float) -> list[dict]:
    """Return the 4 canonical wave arcs transformed to target viewport."""
    specs = (
        ("ll_outer", CX1, CY1, R_OUT, 270.0, 360.0),
        ("ll_inner", CX1, CY1, R_IN, 270.0, 360.0),
        ("ur_outer", CX2, CY2, R_OUT, 90.0, 180.0),
        ("ur_inner", CX2, CY2, R_IN, 90.0, 180.0),
    )
    out = []
    for name, cx, cy, r, d0, d1 in specs:
        tcx, tcy = _transform_pt(cx, cy, scale, center)
        tr = r * scale
        tsw = SW * scale
        x0, y0, x1, y1 = _arc_endpoints(tcx, tcy, tr, d0, d1)
        out.append({
            "name": name,
            "cx": tcx,
            "cy": tcy,
            "r": tr,
            "sw": tsw,
            "deg_start": d0,
            "deg_end": d1,
            "x0": x0,
            "y0": y0,
            "x1": x1,
            "y1": y1,
            "path": f"M {x0:.4f} {y0:.4f} A {tr:.4f} {tr:.4f} 0 0 1 {x1:.4f} {y1:.4f}",
        })
    return out


def _build_android_vector(comment: str, size_dp: int, scale: float, stroke_hex: str) -> str:
    arcs = _canonical_arcs(scale=scale, center=size_dp / 2.0)
    sw = arcs[0]["sw"]
    argb = _argb_hex(stroke_hex)
    paths = "\n".join(
        "    <path\n"
        '        android:fillColor="#00000000"\n'
        f'        android:pathData="{a["path"]}"\n'
        f'        android:strokeColor="{argb}"\n'
        '        android:strokeLineCap="round"\n'
        f'        android:strokeWidth="{sw:.4f}" />'
        for a in arcs
    )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f"<!-- {comment} 由 tools/brand/build_icons.py 生成，不要手改 -->\n"
        '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
        f'    android:width="{size_dp}dp"\n'
        f'    android:height="{size_dp}dp"\n'
        f'    android:viewportWidth="{size_dp}"\n'
        f'    android:viewportHeight="{size_dp}">\n'
        f"{paths}\n"
        "</vector>\n"
    )


def _build_logo_svg(bg_hex: str, cobalt_hex: str) -> str:
    arcs = _canonical_arcs(scale=SCALE_APP, center=50.0)
    sw = arcs[0]["sw"]
    paths = "\n".join(f'    <path d="{a["path"]}" />' for a in arcs)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">\n'
        f'  <rect width="100" height="100" rx="22.5" fill="{bg_hex}" />\n'
        f'  <g fill="none" stroke="{cobalt_hex}" stroke-width="{sw:.4f}" stroke-linecap="round">\n'
        f"{paths}\n"
        "  </g>\n"
        "</svg>\n"
    )


def _draw_thick_arc(draw, cx: float, cy: float, r: float, sw: float, deg_start: float, deg_end: float, fill: tuple[int, int, int, int], steps: int = 180) -> None:
    """Draw a smooth constant-width circular arc with semicircular end-caps via annulus polygon."""
    r_out = r + sw / 2.0
    r_in = max(0.0, r - sw / 2.0)
    a0 = math.radians(deg_start)
    a1 = math.radians(deg_end)

    outer_pts = []
    inner_pts = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * (i / steps)
        ct, st = math.cos(t), math.sin(t)
        outer_pts.append((cx + r_out * ct, cy + r_out * st))
        inner_pts.append((cx + r_in * ct, cy + r_in * st))

    draw.polygon(outer_pts + list(reversed(inner_pts)), fill=fill)

    cap_r = sw / 2.0
    for angle in (a0, a1):
        px = cx + r * math.cos(angle)
        py = cy + r * math.sin(angle)
        draw.ellipse((px - cap_r, py - cap_r, px + cap_r, py + cap_r), fill=fill)


def _render_v2_master(bg_hex: str, cobalt_hex: str, size: int = 1024, ss: int = 4):
    """Render deterministic 4x-supersampled OpenAsk Brand Mark v2 square raster."""
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError("Pillow is required to generate OpenAsk PNG/JPG assets") from exc

    canvas_px = size * ss
    bg = _rgba(bg_hex)
    mark = _rgba(cobalt_hex)
    img = Image.new("RGBA", (canvas_px, canvas_px), bg)
    draw = ImageDraw.Draw(img)
    k = canvas_px / 100.0
    for arc in _canonical_arcs(scale=SCALE_APP, center=50.0):
        _draw_thick_arc(
            draw,
            arc["cx"] * k,
            arc["cy"] * k,
            arc["r"] * k,
            arc["sw"] * k,
            arc["deg_start"],
            arc["deg_end"],
            mark,
            steps=180,
        )
    return img.resize((size, size), Image.Resampling.LANCZOS)


def _write_text(rel: str, text: str, *, verify: bool = False, diffs: list[str] | None = None) -> None:
    path = ROOT / rel
    if verify:
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            if diffs is not None:
                diffs.append(rel)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.write_text(text, encoding="utf-8")
    print("wrote", rel)


def _write_bytes(rel: str, data: bytes, *, verify: bool = False, diffs: list[str] | None = None) -> None:
    path = ROOT / rel
    if verify:
        if not path.is_file() or path.read_bytes() != data:
            if diffs is not None:
                diffs.append(rel)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == data:
        return
    path.write_bytes(data)
    print("wrote", rel)


def _encode_png(im) -> bytes:
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _generate_rasters(cfg: dict, *, verify: bool = False, diffs: list[str] | None = None) -> None:
    from PIL import Image

    colors = cfg["colors"]
    bg_hex = colors["launcher_bg"].upper()
    cobalt_hex = colors["cobalt"].upper()
    launcher_bg_rgb = _rgba(bg_hex)[:3]

    master_1024 = _render_v2_master(bg_hex, cobalt_hex, size=1024, ss=4)
    art_512 = master_1024.resize((512, 512), Image.Resampling.LANCZOS)
    desk_108 = master_1024.resize((108, 108), Image.Resampling.LANCZOS)

    png_1024 = _encode_png(master_1024)
    png_512 = _encode_png(art_512)
    png_108 = _encode_png(desk_108)

    _write_bytes("brand/assets/openask-icon-1024.png", png_1024, verify=verify, diffs=diffs)
    _write_bytes("brand/assets/mika_launcher_art.png", png_512, verify=verify, diffs=diffs)
    _write_bytes("app/src/main/res/drawable-nodpi/mika_launcher_art.png", png_512, verify=verify, diffs=diffs)
    _write_bytes("brand/assets/logo.png", png_512, verify=verify, diffs=diffs)
    _write_bytes("docs/media/logo.png", png_512, verify=verify, diffs=diffs)
    _write_bytes("brand/assets/mika-logo.png", png_108, verify=verify, diffs=diffs)
    _write_bytes("companions/mika/scripts/mika_desk/mika-logo.png", png_108, verify=verify, diffs=diffs)

    qr_placeholder = Image.new("RGB", (256, 256), launcher_bg_rgb)
    mark_160 = master_1024.convert("RGB").resize((160, 160), Image.Resampling.LANCZOS)
    qr_placeholder.paste(mark_160, (48, 48))
    buf = io.BytesIO()
    qr_placeholder.save(buf, format="JPEG", quality=92, optimize=True)
    _write_bytes("app/src/main/res/drawable-nodpi/wechat_qr.jpg", buf.getvalue(), verify=verify, diffs=diffs)


def _max_envelope_radius(scale: float, viewport: float) -> float:
    center = viewport / 2.0
    max_r = 0.0
    for arc in _canonical_arcs(scale=scale, center=center):
        cap_r = arc["sw"] / 2.0
        for step in range(91):
            ang = math.radians(arc["deg_start"] + (arc["deg_end"] - arc["deg_start"]) * step / 90.0)
            px = arc["cx"] + arc["r"] * math.cos(ang)
            py = arc["cy"] + arc["r"] * math.sin(ang)
            d = math.hypot(px - center, py - center) + cap_r
            if d > max_r:
                max_r = d
    return max_r


def self_test() -> int:
    """Verify v2 dialogue-wave arc geometry, adaptive safe-zone bounds, and generated assets."""
    cfg = load_config()
    cobalt_argb = _argb_hex(cfg["colors"]["cobalt"])

    arcs_108 = _canonical_arcs(scale=SCALE_APP * SCALE_ADAPTIVE, center=54.0)
    assert len(arcs_108) == 4
    assert [a["name"] for a in arcs_108] == ["ll_outer", "ll_inner", "ur_outer", "ur_inner"]
    assert arcs_108[0]["path"] == "M 31.2552 51.7255 A 25.0193 25.0193 0 0 1 56.2745 76.7448"
    max_env = _max_envelope_radius(SCALE_APP * SCALE_ADAPTIVE, 108.0)
    assert max_env < 33.0, f"Adaptive icon outer envelope {max_env:.2f}dp exceeds 33.0dp safe circle"

    for obsolete in (
        ROOT / "app/src/main/res/drawable-nodpi/mika_launcher_foreground.png",
        ROOT / "app/src/main/res/drawable/mika_launcher_background.xml",
    ):
        assert not obsolete.exists(), f"Obsolete asset must be removed: {obsolete}"

    launcher_xml = ROOT / "app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml"
    launcher_text = launcher_xml.read_text(encoding="utf-8")
    assert "@color/mika_launcher_background" in launcher_text
    assert "@drawable/mika_launcher_foreground" in launcher_text
    assert "@drawable/mika_launcher_monochrome" in launcher_text

    expected_vectors = (
        ("app/src/main/res/drawable/mika_launcher_foreground.xml", "108dp", cobalt_argb),
        ("app/src/main/res/drawable/mika_launcher_monochrome.xml", "108dp", "#FFFFFFFF"),
        ("app/src/main/res/drawable/ic_notification.xml", "24dp", "#FFFFFFFF"),
        ("app/src/main/res/drawable/ic_openask_mark.xml", "24dp", cobalt_argb),
    )
    for rel, expected_dp, expected_stroke in expected_vectors:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "Mika" not in text, f"Unexpected 'Mika' text in {rel}"
        vec = ET.fromstring(text)
        assert vec.tag == "vector", f"Invalid root tag in {rel}"
        assert vec.attrib.get(f"{ANDROID_NS}width") == expected_dp
        assert vec.attrib.get(f"{ANDROID_NS}height") == expected_dp
        paths = [c for c in vec if c.tag == "path"]
        assert len(paths) == 4, f"Expected 4 wave paths in {rel}, got {len(paths)}"
        for p in paths:
            assert p.attrib.get(f"{ANDROID_NS}strokeLineCap") == "round", rel
            assert p.attrib.get(f"{ANDROID_NS}strokeColor") == expected_stroke, f"{rel}: {p.attrib.get(f'{ANDROID_NS}strokeColor')} != {expected_stroke}"

    from PIL import Image

    art_png = ROOT / "app/src/main/res/drawable-nodpi/mika_launcher_art.png"
    assert art_png.is_file(), f"Missing {art_png}"
    with Image.open(art_png) as im:
        assert im.size == (512, 512), f"Expected 512x512 art PNG, got {im.size}"
        rgb = im.convert("RGB")
        for corner in ((8, 8), (503, 8), (8, 503), (503, 503)):
            r, g, b = rgb.getpixel(corner)
            assert r > 245 and g > 245 and b > 245, f"Corner {corner} is not white: {(r, g, b)}"
        cobalt_found = any(
            rgb.getpixel((x, y))[2] > 180 and rgb.getpixel((x, y))[2] > rgb.getpixel((x, y))[0] + 120
            for x in range(120, 391, 2)
            for y in range(120, 391, 2)
        )
        assert cobalt_found, "Expected Cobalt wave pixels in center region of mika_launcher_art.png"

    print("build_icons.py --self-test OK.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="Run internal path-transform and drawable checks.")
    parser.add_argument("--verify", action="store_true", help="Read-only check that all generated assets exist and match byte-for-byte.")
    args = parser.parse_args([] if argv is None else argv)
    if args.self_test:
        return self_test()

    verify = args.verify
    diffs: list[str] = []

    cfg = load_config()
    brand_name = cfg["brand"]["name"]
    colors = cfg["colors"]
    cobalt_hex = colors["cobalt"].upper()
    launcher_bg = colors["launcher_bg"].upper()
    splash_light = colors["splash_light"].upper()
    splash_dark = colors["splash_dark"].upper()

    for obsolete in (
        ROOT / "app/src/main/res/drawable-nodpi/mika_launcher_foreground.png",
        ROOT / "app/src/main/res/drawable/mika_launcher_background.xml",
    ):
        if obsolete.exists():
            if verify:
                diffs.append(f"obsolete:{obsolete.relative_to(ROOT)}")
            else:
                obsolete.unlink()
                print("removed", obsolete.relative_to(ROOT))

    adaptive_scale = SCALE_APP * SCALE_ADAPTIVE
    mark_scale = 0.24 * SCALE_MARK

    fg_xml = _build_android_vector(
        f"{brand_name} 桌面自适应图标前景层 v2 (108dp 双声共鸣波)。",
        size_dp=108,
        scale=adaptive_scale,
        stroke_hex=cobalt_hex,
    )
    _write_text("app/src/main/res/drawable/mika_launcher_foreground.xml", fg_xml, verify=verify, diffs=diffs)
    _write_text("brand/assets/mika_launcher_foreground.xml", fg_xml, verify=verify, diffs=diffs)

    mono_xml = _build_android_vector(
        f"{brand_name} Android 13+ 主题单色图标层 v2 (108dp)。",
        size_dp=108,
        scale=adaptive_scale,
        stroke_hex="#FFFFFF",
    )
    _write_text("app/src/main/res/drawable/mika_launcher_monochrome.xml", mono_xml, verify=verify, diffs=diffs)
    _write_text("brand/assets/mika_launcher_monochrome.xml", mono_xml, verify=verify, diffs=diffs)

    notif_xml = _build_android_vector(
        f"{brand_name} 通知栏小图标 v2 (24dp)。",
        size_dp=24,
        scale=mark_scale,
        stroke_hex="#FFFFFF",
    )
    _write_text("app/src/main/res/drawable/ic_notification.xml", notif_xml, verify=verify, diffs=diffs)
    _write_text("brand/assets/ic_notification.xml", notif_xml, verify=verify, diffs=diffs)

    mark_xml = _build_android_vector(
        f"{brand_name} 应用内品牌图形标 v2 (24dp 可着色矢量)。",
        size_dp=24,
        scale=mark_scale,
        stroke_hex=cobalt_hex,
    )
    _write_text("app/src/main/res/drawable/ic_openask_mark.xml", mark_xml, verify=verify, diffs=diffs)
    _write_text("brand/assets/ic_openask_mark.xml", mark_xml, verify=verify, diffs=diffs)

    _write_text(
        "app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml",
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<!-- 由 tools/brand/build_icons.py 生成；纯色底、108dp 矢量前景与 Android 13+ 单色层分别定义 -->\n"
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@color/mika_launcher_background" />\n'
        '    <foreground android:drawable="@drawable/mika_launcher_foreground" />\n'
        '    <monochrome android:drawable="@drawable/mika_launcher_monochrome" />\n'
        "</adaptive-icon>\n",
        verify=verify,
        diffs=diffs,
    )

    colors_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<!-- 桌面图标底色；由 tools/brand/build_icons.py 生成 -->\n"
        "<resources>\n"
        f'    <color name="mika_launcher_background">{launcher_bg}</color>\n'
        "</resources>\n"
    )
    _write_text("app/src/main/res/values/colors_launcher.xml", colors_xml, verify=verify, diffs=diffs)
    _write_text("brand/assets/colors_launcher.xml", colors_xml, verify=verify, diffs=diffs)

    # Splash screen window backgrounds (keep Theme.Mika & mika_bg resource IDs for zero-intrusion)
    _write_text(
        "app/src/main/res/values/themes.xml",
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        "    <!-- 主界面的窗口底色与 Porcelain 浅瓷底色一致；深色见 values-night -->\n"
        '    <style name="Theme.Mika" parent="@android:style/Theme.Material.Light.NoActionBar">\n'
        '        <item name="android:windowBackground">@color/mika_bg</item>\n'
        "    </style>\n"
        f'    <color name="mika_bg">{splash_light}</color>\n'
        "</resources>\n",
        verify=verify,
        diffs=diffs,
    )
    _write_text(
        "app/src/main/res/values-night/themes.xml",
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        '    <style name="Theme.Mika" parent="@android:style/Theme.Material.NoActionBar">\n'
        '        <item name="android:windowBackground">@color/mika_bg</item>\n'
        "    </style>\n"
        f'    <color name="mika_bg">{splash_dark}</color>\n'
        "</resources>\n",
        verify=verify,
        diffs=diffs,
    )

    svg_text = _build_logo_svg(launcher_bg, cobalt_hex)
    _write_text("brand/assets/logo.svg", svg_text, verify=verify, diffs=diffs)
    _write_text("docs/media/logo.svg", svg_text, verify=verify, diffs=diffs)
    _generate_rasters(cfg, verify=verify, diffs=diffs)

    if verify:
        if diffs:
            print("ERROR: build_icons.py --verify detected missing or out-of-sync assets:", file=sys.stderr)
            for item in diffs:
                print(f"  - {item}", file=sys.stderr)
            return 1
        print("build_icons.py --verify OK: all generated assets match.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
