import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK = "#153C39"
TEAL = "#006B59"
MINT = "#D6F1E5"
PAPER = "#F5F6EF"
AMBER = "#FFD685"
ROSE = "#FFDED3"
WHITE = "#FFFFFF"
GRAY = "#536762"


@lru_cache(None)
def font(size):
    for path in [
        os.getenv("PINE_FONT"),
        "/maixapp/share/font/SourceHanSansCN-Regular.otf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "/System/Library/Fonts/PingFang.ttc",
    ]:
        if path and os.path.isfile(path):
            return ImageFont.truetype(path, size)
    raise RuntimeError("请设置 PINE_FONT 指向中文字体 .ttf / .otf / .ttc")


def lines(text, width=552, size=24):
    out = []
    for p in str(text).splitlines():
        line = ""
        for c in p:
            if font(size).getlength(line + c) > width:
                out.append(line)
                line = ""
            line += c
        out.append(line)
    return out or [""]


class Screen:
    def __init__(self):
        self.img = Image.new("RGB", (640, 480), PAPER)
        self.d = ImageDraw.Draw(self.img)
        self.hits = []

    def text(self, x, y, s, size=24, color=INK, width=600, center=False):
        s = str(s)
        f = font(size)
        if f.getlength(s) > width:
            s = s[: max(1, int(width / size * 2))]
            while s and f.getlength(s + "…") > width:
                s = s[:-1]
            s += "…"
        self.d.text((x, y), s, font=f, fill=color, anchor="mm" if center else "lm")

    def box(self, x, y, w, h, color=WHITE, r=17):
        self.d.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=r, fill=color)

    def button(self, x, y, w, h, label, action, bg=WHITE, size=23):
        self.box(x, y, w, h, bg)
        self.text(
            x + w // 2,
            y + h // 2,
            label,
            size,
            WHITE if bg == TEAL else INK,
            w - 14,
            True,
        )
        self.hits.append((x, y, w, h, action))

    def row(self, items, y=402, h=62):
        w = 610 // len(items)
        for i, (label, fn, bg) in enumerate(items):
            self.button(20 + i * w, y, w - 10, h, label, fn, bg)

    def click(self, x, y):
        for a, b, w, h, fn in reversed(self.hits):
            if a <= x < a + w and b <= y < b + h:
                fn()
                return

    def array(self):
        return np.ascontiguousarray(np.asarray(self.img)[:, :, ::-1])
