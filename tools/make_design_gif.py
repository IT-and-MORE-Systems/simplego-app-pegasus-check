#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""The design image of the App, in the style of the SOS Light and Moneypenny
designs: feature column on the left, the screens on a laptop on the right.
Writes docs/screens/pegasus-check-design.en.gif and .de.gif (and a still PNG).

    python tools/render_screens.py && python tools/make_design_gif.py
"""
import pathlib
import random

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "screens" / "fonts"
SCR = ROOT / "docs" / "screens"
W, H = 1800, 1100
GOLD, GOLD2, TEXT, MUTED, DIM = (212, 175, 55), (234, 203, 107), (242, 242, 242), (156, 156, 163), (110, 110, 118)

COPY = {
    "en": {
        "label": "NEW APP FOR SIMPLEGO", "t1": "SimpleGo", "t2": "Pegasus Check",
        "tag": ["A careful look at your phone.", "An honest answer."],
        "bullets": ["Checks iPhone and Android for known spyware traces", "Works offline, results stay on your laptop", "Knowledge and help built in"],
        "section": "HONEST BY DESIGN",
        "items": [("Consent first", "Only the person who uses the phone can start a check."),
                  ("No false comfort", "\"No known traces found\", never \"safe\"."),
                  ("Delete everything", "One action removes a check for good.")],
        "close": ["When a phone may be watched,", "look closely first."], "foot": "In development  ·  simplego.dev", "indep": "Independent. Not affiliated with or endorsed by Amnesty International.",
        "frames": ["01-start", "02-consent", "05-progress", "06-result-no-known-traces", "07-result-suspicious-trace", "11-help-home"],
        "caps": ["Check a phone", "Consent first", "Offline, over USB", "No known traces found", "Suspicious trace found", "Knowledge and help"]},
    "de": {
        "label": "NEUE APP FÜR SIMPLEGO", "t1": "SimpleGo", "t2": "Pegasus Check",
        "tag": ["Ein sorgfältiger Blick aufs Telefon.", "Eine ehrliche Antwort."],
        "bullets": ["Prüft iPhone und Android auf bekannte Spyware-Spuren", "Arbeitet offline, Ergebnisse bleiben auf dem Laptop", "Wissen und Hilfe eingebaut"],
        "section": "EHRLICH VON ANFANG AN",
        "items": [("Erst die Einwilligung", "Nur die Person, die das Telefon benutzt, startet."),
                  ("Kein falscher Trost", "\"Keine bekannten Spuren\", nie \"sicher\"."),
                  ("Alles löschen", "Eine Aktion entfernt die Prüfung endgültig.")],
        "close": ["Wenn ein Telefon beobachtet sein könnte,", "erst genau hinsehen."], "foot": "In Entwicklung  ·  simplego.dev", "indep": "Unabhängig. Keine Verbindung zu Amnesty International, keine Unterstützung durch sie.",
        "frames": ["01-start", "02-consent", "05-progress", "06-result-no-known-traces", "07-result-suspicious-trace", "11-help-home"],
        "caps": ["Telefon prüfen", "Erst die Einwilligung", "Offline, per USB", "Keine bekannten Spuren gefunden", "Verdächtige Spur gefunden", "Wissen und Hilfe"]},
}


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def background(seed=11):
    img = Image.new("RGB", (W, H), (10, 10, 11))
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(260):
        x, y, s = rnd.randint(0, W), rnd.randint(0, H), rnd.choice([1, 1, 1, 2, 2, 3])
        v = rnd.randint(40, 120)
        d.ellipse([x, y, x + s, y + s], fill=(v, v, v))
    return img


def text_col(img, c):
    d = ImageDraw.Draw(img)
    x = 90
    d.text((x, 92), c["label"], font=font("Inter-SemiBold.ttf", 22), fill=GOLD)
    d.text((x, 130), c["t1"], font=font("Inter-Bold.ttf", 84), fill=TEXT)
    d.text((x, 222), c["t2"], font=font("Inter-Bold.ttf", 84), fill=GOLD2)
    y = 350
    for line in c["tag"]:
        d.text((x, y), line, font=font("Inter-Medium.ttf", 31), fill=(190, 190, 196))
        y += 44
    y += 26
    for b in c["bullets"]:
        d.ellipse([x, y + 9, x + 11, y + 20], fill=GOLD)
        d.text((x + 28, y), b, font=font("Inter-Regular.ttf", 22), fill=MUTED)
        y += 40
    y += 34
    d.text((x, y), c["section"], font=font("Inter-SemiBold.ttf", 20), fill=GOLD)
    d.line([x, y + 32, x + 620, y + 32], fill=(50, 50, 55), width=1)
    y += 52
    for head, sub in c["items"]:
        d.rectangle([x, y, x + 3, y + 50], fill=GOLD)
        d.text((x + 18, y - 3), head, font=font("Inter-SemiBold.ttf", 23), fill=TEXT)
        d.text((x + 18, y + 25), sub, font=font("Inter-Regular.ttf", 19), fill=MUTED)
        y += 68
    y += 20
    d.text((x, y), c["close"][0], font=font("Inter-SemiBold.ttf", 25), fill=TEXT)
    d.text((x, y + 34), c["close"][1], font=font("Inter-SemiBold.ttf", 25), fill=GOLD2)
    d.text((x, H - 80), c["foot"], font=font("Inter-Regular.ttf", 19), fill=DIM)
    d.text((x, H - 52), c["indep"], font=font("Inter-Regular.ttf", 17), fill=DIM)


def laptop(base, shot, caption):
    img = base.copy()
    d = ImageDraw.Draw(img)
    sw = 860
    sh = int(sw * 900 / 1440)
    lx, ly = 860, 190
    pad = 16
    # lid
    d.rounded_rectangle([lx - pad, ly - pad, lx + sw + pad, ly + sh + pad], radius=26, fill=(24, 24, 27), outline=(88, 88, 94), width=3)
    d.rounded_rectangle([lx - 4, ly - 4, lx + sw + 4, ly + sh + 4], radius=12, fill=(0, 0, 0))
    scr = shot.resize((sw, sh), Image.LANCZOS)
    img.paste(scr, (lx, ly))
    # base
    by = ly + sh + pad
    d.polygon([(lx - 70, by), (lx + sw + 70, by), (lx + sw + 40, by + 26), (lx - 40, by + 26)], fill=(38, 38, 42), outline=(88, 88, 94))
    d.rounded_rectangle([lx + sw // 2 - 90, by, lx + sw // 2 + 90, by + 9], radius=5, fill=(20, 20, 22))
    cf = font("Inter-SemiBold.ttf", 26)
    tw = d.textlength(caption, font=cf)
    d.text((lx + sw // 2 - tw / 2, by + 62), caption, font=cf, fill=GOLD2)
    return img


def main():
    for lang, c in COPY.items():
        base = background()
        text_col(base, c)
        frames = []
        for name, cap in zip(c["frames"], c["caps"]):
            shot = Image.open(SCR / ("%s.%s.png" % (name, lang))).convert("RGB")
            frames.append(laptop(base, shot, cap))
        frames[0].save(SCR / ("pegasus-check-design.%s.png" % lang), optimize=True)
        pal = [f.convert("P", palette=Image.ADAPTIVE, colors=96, dither=Image.Dither.NONE) for f in frames]
        pal[0].save(SCR / ("pegasus-check-design.%s.gif" % lang), save_all=True, append_images=pal[1:], duration=2200, loop=0, optimize=True)
        print("wrote pegasus-check-design.%s.gif/.png" % lang)


if __name__ == "__main__":
    main()
