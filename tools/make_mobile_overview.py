#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Overview picture of the mobile screens: docs/screens/mobile/overview.en.png (English, the presentation set)
and overview.de.png (the translation set).

    python tools/render_mobile.py && python tools/make_mobile_overview.py
"""
import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "screens" / "fonts"
DIR = ROOT / "docs" / "screens" / "mobile"
GOLD, GOLD2, TEXT, MUTED = (212, 175, 55), (234, 203, 107), (242, 242, 242), (156, 156, 163)
NAMES = ["01-start", "02-consent", "03-quick-check-running", "04-result-nothing-suspicious", "05-result-suspicious-entry", "06-help-home", "07-help-article", "08-indicator-lists"]
CAPS = {"en": ["Start", "Consent first", "Quick check running", "Nothing suspicious found", "Suspicious entry found", "Knowledge and help", "A help article", "Indicator lists"],
        "de": ["Start", "Erst die Einwilligung", "Schnellprüfung läuft", "Nichts Verdächtiges gefunden", "Verdächtiger Eintrag gefunden", "Wissen und Hilfe", "Ein Hilfetext", "Indikatorlisten"]}
HEAD = {"en": ("SimpleGo Pegasus Check, mobile", "A quick look at the phone. The thorough check stays on the laptop."),
        "de": ("SimpleGo Pegasus Check, mobil", "Ein schneller Blick aufs Telefon. Die gründliche Prüfung bleibt auf dem Laptop.")}


def font(n, s):
    return ImageFont.truetype(str(FONTS / n), s)


def main():
    for lang in ("en", "de"):
        tw, th, gap = 300, 650, 36
        W = 8 * tw + 9 * gap
        H = th + 270
        img = Image.new("RGB", (W, H), (10, 10, 11))
        d = ImageDraw.Draw(img)
        import random
        rnd = random.Random(4)
        for _ in range(180):
            x, y, s = rnd.randint(0, W), rnd.randint(0, H), rnd.choice([1, 1, 2])
            v = rnd.randint(40, 110)
            d.ellipse([x, y, x + s, y + s], fill=(v, v, v))
        d.text((gap, 34), "APP FOR SIMPLEGO", font=font("Inter-SemiBold.ttf", 20), fill=GOLD)
        d.text((gap, 64), HEAD[lang][0], font=font("Inter-Bold.ttf", 44), fill=TEXT)
        d.text((gap, 124), HEAD[lang][1], font=font("Inter-Medium.ttf", 24), fill=MUTED)
        for i, (n, cap) in enumerate(zip(NAMES, CAPS[lang])):
            shot = Image.open(DIR / lang / (n + ".png")).convert("RGB").resize((tw, th), Image.LANCZOS)
            x, y = gap + i * (tw + gap), 190
            d.rounded_rectangle([x - 6, y - 6, x + tw + 6, y + th + 6], radius=26, fill=(24, 24, 27), outline=(88, 88, 94), width=2)
            img.paste(shot, (x, y))
            f = font("Inter-SemiBold.ttf", 20)
            d.text((x + tw / 2 - d.textlength(cap, font=f) / 2, y + th + 22), cap, font=f, fill=GOLD2)
        img.save(DIR / ("overview.%s.png" % lang), optimize=True)
        print("wrote overview.%s.png" % lang, img.size)


if __name__ == "__main__":
    main()
