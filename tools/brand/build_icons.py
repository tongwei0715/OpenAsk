#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Mika authors
"""从一份几何定义生成 Open Ask 标志的全部资源。

标志:开口的 O(缺口在右上方,代表 Open),环内一个问号(代表 Ask),
问号的点是朱砂红。改标志只改这里的常量,再跑一遍本脚本,所有地方一起更新:

  app/src/main/res/drawable/mika_launcher_foreground.xml   桌面图标前景(自适应图标,也作主题图标的单色层)
  app/src/main/res/values/colors_launcher.xml              桌面图标底色
  app/src/main/res/drawable/ic_notification.xml            通知栏小图标
  app/src/main/res/drawable-nodpi/mika_launcher_art.png    App 内的 logo(胶囊、侧栏、欢迎页、关于页)
  docs/media/logo.svg / logo.png                           README 用的圆角方块 logo
  companions/mika/scripts/mika_desk/mika-logo.png          电脑端页面的图标

文件名沿用上游的 mika_* 以减小与上游的 diff;内容是 Open Ask 标志。
PNG 需要 Pillow;矢量文件不需要。用法:python3 tools/brand/build_icons.py
"""

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

BACKGROUND = "#141414"   # 墨黑
MARK = "#F7F3EA"         # 宣纸白
DOT = "#FF4A1F"          # 朱砂红(问号的点)

# 标志几何(100 单位设计空间,与 Open Ask 图标母版一致)
RING_C, RING_R, RING_W = (50, 50), 30, 11.5
GAP_CENTER, GAP_WIDTH = -60, 48          # 缺口中心角与宽度(度,屏幕坐标,y 向下,顺时针为正)
Q_C, Q_R, Q_W = (50, 40), 8.5, 6.5       # 问号弧
Q_STEM_END = 54                          # 问号竖段下端 y
DOT_C, DOT_R = (50, 63.5), 4
MARK_SPAN = 2 * RING_R + RING_W          # 标志含描边的总宽(71.5)

# 标志在各处占画布宽度的比例
LAUNCHER_LAYER = 0.52    # 自适应图标 108dp 图层;桌面只露出中间 72dp,相当于占可见区 78%
VISIBLE = 0.78           # App 内、README、电脑端:画布就是看得到的区域
NOTIFICATION = 0.86      # 通知图标 24dp 画布


def _pt(c, rad, a):
    return c[0] + rad * math.cos(math.radians(a)), c[1] + rad * math.sin(math.radians(a))


def _n(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _scale(canvas, width_frac):
    """设计空间 -> 画布的缩放与平移:标志居中,总宽占画布 width_frac。"""
    k = canvas * width_frac / MARK_SPAN
    off = canvas / 2 - 50 * k
    return k, off


def _arc_path(c, r, a0, a1, k, off):
    """圆弧的 pathData(顺时针,a1 > a0)。"""
    x0, y0 = _pt(c, r, a0)
    x1, y1 = _pt(c, r, a1)
    large = 1 if (a1 - a0) > 180 else 0
    return (f"M{_n(x0 * k + off)},{_n(y0 * k + off)}"
            f"A{_n(r * k)},{_n(r * k)} 0 {large},1 {_n(x1 * k + off)},{_n(y1 * k + off)}")


def mark_paths(canvas, width_frac):
    """三条描边路径的 pathData:(圆环, 问号, 问号点圆心与半径)。"""
    k, off = _scale(canvas, width_frac)
    ring = _arc_path(RING_C, RING_R, GAP_CENTER + GAP_WIDTH / 2,
                     GAP_CENTER - GAP_WIDTH / 2 + 360, k, off)
    # 问号:从弧左端(180°)顺时针绕过顶部到弧底(90°+360),再竖直向下
    q = _arc_path(Q_C, Q_R, 180, 450, k, off)
    q += f"L{_n(Q_C[0] * k + off)},{_n(Q_STEM_END * k + off)}"
    dot = (DOT_C[0] * k + off, DOT_C[1] * k + off, DOT_R * k)
    return ring, q, dot, k


def vector_xml(comment, size_dp, viewport, canvas, width_frac, mark_color, dot_color):
    ring, q, (dx, dy, dr), k = mark_paths(canvas, width_frac)
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<!-- {comment}由 tools/brand/build_icons.py 生成,不要手改 -->\n'
            f'<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            f'    android:width="{size_dp}dp"\n    android:height="{size_dp}dp"\n'
            f'    android:viewportWidth="{viewport}"\n    android:viewportHeight="{viewport}">\n'
            f'    <path\n        android:strokeColor="{mark_color}"\n'
            f'        android:strokeWidth="{_n(RING_W * k)}"\n'
            f'        android:strokeLineCap="round"\n        android:pathData="{ring}" />\n'
            f'    <path\n        android:strokeColor="{mark_color}"\n'
            f'        android:strokeWidth="{_n(Q_W * k)}"\n'
            f'        android:strokeLineCap="round"\n        android:pathData="{q}" />\n'
            f'    <path\n        android:fillColor="{dot_color}"\n'
            f'        android:pathData="M{_n(dx - dr)},{_n(dy)}'
            f'a{_n(dr)},{_n(dr)} 0 1,0 {_n(2 * dr)},0'
            f'a{_n(dr)},{_n(dr)} 0 1,0 {_n(-2 * dr)},0" />\n</vector>\n')


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def raster(px, width_frac, rounded_corner=None, ss=4):
    from PIL import Image, ImageDraw
    n = px * ss
    k, off = _scale(n, width_frac)

    def xy(c):
        return c[0] * k + off, c[1] * k + off

    def bbox(c, r):
        x, y = xy(c)
        return [x - r * k, y - r * k, x + r * k, y + r * k]

    im = Image.new("RGBA", (n, n), rgb(BACKGROUND) + (255,))
    d = ImageDraw.Draw(im)
    # 圆环:缺口在右上方;PIL 的 arc 角度从 3 点钟顺时针计
    # PIL 的 arc 描边从 bbox 向内生长,bbox 取外半径
    d.arc(bbox(RING_C, RING_R + RING_W / 2), GAP_CENTER + GAP_WIDTH / 2,
          GAP_CENTER - GAP_WIDTH / 2 + 360, fill=rgb(MARK), width=round(RING_W * k))
    for a in (GAP_CENTER + GAP_WIDTH / 2, GAP_CENTER - GAP_WIDTH / 2):
        x, y = _pt(RING_C, RING_R, a)
        x, y = x * k + off, y * k + off
        r = RING_W * k / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=rgb(MARK))
    # 问号弧 + 竖段
    d.arc(bbox(Q_C, Q_R + Q_W / 2), 180, 450, fill=rgb(MARK), width=round(Q_W * k))
    for a in (180,):
        x, y = _pt(Q_C, Q_R, a)
        x, y = x * k + off, y * k + off
        r = Q_W * k / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=rgb(MARK))
    x = Q_C[0] * k + off
    d.line([x, (Q_C[1] + Q_R) * k + off, x, Q_STEM_END * k + off],
           fill=rgb(MARK), width=round(Q_W * k))
    r = Q_W * k / 2
    y = Q_STEM_END * k + off
    d.ellipse([x - r, y - r, x + r, y + r], fill=rgb(MARK))
    # 朱砂点
    x, y = xy(DOT_C)
    r = DOT_R * k
    d.ellipse([x - r, y - r, x + r, y + r], fill=rgb(DOT))
    if rounded_corner is not None:
        shape = Image.new("L", (n, n), 0)
        ImageDraw.Draw(shape).rounded_rectangle((0, 0, n - 1, n - 1), rounded_corner * n, fill=255)
        im.putalpha(shape)
    im = im.resize((px, px), Image.LANCZOS)
    return im if rounded_corner is not None else im.convert("RGB")


def write(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    print("wrote", rel)


def main():
    # 前景带朱砂点;作主题图标单色层时系统按 alpha 着色,点会一并变色,形状不受影响
    write("app/src/main/res/drawable/mika_launcher_foreground.xml",
          vector_xml("桌面图标前景(108dp 自适应图层),也作安卓 13+ 主题图标的单色层。", 108, 108,
                     108, LAUNCHER_LAYER, MARK.replace("#", "#FF"), DOT.replace("#", "#FF")))
    write("app/src/main/res/values/colors_launcher.xml",
          '<?xml version="1.0" encoding="utf-8"?>\n<!-- 桌面图标底色;由 tools/brand/build_icons.py 生成 -->\n'
          f'<resources>\n    <color name="mika_launcher_background">{BACKGROUND}</color>\n</resources>\n')
    write("app/src/main/res/drawable/ic_notification.xml",
          vector_xml("通知小图标:Open Ask 标志;状态栏只显示形状,颜色由系统决定。", 24, 24,
                     24, NOTIFICATION, "#FFFFFFFF", "#FFFFFFFF"))
    corner = 0.225
    ring, q, (dx, dy, dr), k = mark_paths(512, VISIBLE)
    write("docs/media/logo.svg",
          '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">\n'
          f'  <rect width="512" height="512" rx="{_n(512 * corner)}" fill="{BACKGROUND}"/>\n'
          f'  <g fill="none" stroke="{MARK}" stroke-linecap="round">\n'
          f'    <path stroke-width="{_n(RING_W * k)}" d="{ring}"/>\n'
          f'    <path stroke-width="{_n(Q_W * k)}" d="{q}"/>\n'
          f'  </g>\n  <circle cx="{_n(dx)}" cy="{_n(dy)}" r="{_n(dr)}" fill="{DOT}"/>\n</svg>\n')
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("没装 Pillow,跳过 PNG")
        return
    for rel, im in [("app/src/main/res/drawable-nodpi/mika_launcher_art.png", raster(512, VISIBLE)),
                    ("docs/media/logo.png", raster(512, VISIBLE, rounded_corner=corner)),
                    ("companions/mika/scripts/mika_desk/mika-logo.png", raster(108, VISIBLE))]:
        im.save(ROOT / rel, optimize=True)
        print("wrote", rel)


if __name__ == "__main__":
    main()
