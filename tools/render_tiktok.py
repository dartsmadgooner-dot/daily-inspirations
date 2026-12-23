"""Render 9:16 TikTok cards for @youareenough.everyday.

Usage: python3 tools/render_tiktok.py tools/cards.tsv cards-tiktok
Each input line is: post order <tab> category <tab> thought
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
HANDLE = "@youareenough.everyday"
FONTS = "/usr/share/fonts/truetype/google-fonts/"
MAX_W = 840            # keeps text clear of TikTok's buttons on the right
TOP, BOTTOM = 470, 1330  # the quote stays between these; the caption covers the bottom

PALETTES = {  # top, bottom, accent (matches the Instagram cards)
    "Inspiring Fact": ((15, 42, 61), (27, 87, 113), (233, 195, 96)),
    "Mindset": ((26, 27, 47), (59, 46, 99), (248, 179, 104)),
    "Affirmation": ((22, 49, 44), (46, 110, 93), (246, 228, 178)),
    "Ambition": ((19, 27, 46), (42, 74, 125), (255, 182, 3)),
    "Gratitude": ((47, 36, 16), (138, 105, 36), (252, 240, 216)),
    "Health": ((14, 46, 33), (36, 126, 88), (215, 254, 235)),
    "Calm": ((20, 39, 46), (62, 121, 137), (211, 245, 247)),
    "Growth": ((31, 51, 23), (79, 124, 43), (231, 245, 166)),
    "Family": ((46, 29, 21), (153, 90, 57), (254, 233, 206)),
    "Kindness": ((58, 30, 42), (161, 76, 107), (252, 225, 234)),
    "Wonder": ((11, 15, 50), (57, 45, 121), (206, 212, 255)),
    "Purpose": ((36, 27, 58), (90, 59, 139), (255, 209, 101)),
    "Joy": ((61, 41, 4), (207, 137, 16), (254, 243, 197)),
    "Courage": ((58, 13, 18), (155, 34, 53), (253, 215, 166)),
    "Resilience": ((43, 28, 21), (121, 61, 27), (252, 210, 160)),
}


def font(name, size, wght=None):
    f = ImageFont.truetype(FONTS + name, size)
    if wght:
        f.set_variation_by_axes([wght])
    return f


def wrap(text, f):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if not cur or f.getlength(trial) <= MAX_W:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def render(job):
    idx, cat, text, outdir = job
    top, bot, accent = PALETTES[cat]
    t = np.linspace(0, 1, H)[:, None, None]
    grad = np.array(top) + (np.array(bot) - np.array(top)) * t
    noise = np.random.default_rng(int(idx)).random((H, W, 1))  # avoids visible bands
    img = Image.fromarray(np.floor(grad + noise).clip(0, 255).astype("uint8"))
    d = ImageDraw.Draw(img)
    d.text((W / 2, 260), cat.upper(), font=font("Poppins-Medium.ttf", 36), fill=accent, anchor="mm")

    size = 96
    while True:
        f = font("Lora-Variable.ttf", size, 600)
        lines = wrap(text.replace("'", "\u2019"), f)
        lh = round(size * 1.34)
        if len(lines) * lh <= BOTTOM - TOP or size <= 56:
            break
        size -= 4
    block = len(lines) * lh
    y0 = (TOP + BOTTOM - block) / 2
    d.text((W / 2, y0 - 50), "\u201c", font=font("Lora-Variable.ttf", 200, 700), fill=accent, anchor="mm")
    for i, ln in enumerate(lines):
        d.text((W / 2, y0 + (i + 0.5) * lh), ln, font=f, fill="white", anchor="mm")
    y = y0 + block + 50
    d.line([(W / 2 - 40, y), (W / 2 + 40, y)], fill=accent, width=4)
    d.text((W / 2, 1450), HANDLE, font=font("Poppins-Light.ttf", 36), fill=(240, 240, 240), anchor="mm")
    img.save(os.path.join(outdir, f"{int(idx):04d}.jpg"), quality=90)
    wide = max(f.getlength(x) for x in lines)
    return idx, size, len(lines), wide <= MAX_W and block <= BOTTOM - TOP


if __name__ == "__main__":
    src, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    rows = [l.rstrip("\n").split("\t") for l in open(src, encoding="utf-8") if l.strip()]
    with Pool() as p:
        res = p.map(render, [(*r, outdir) for r in rows])
    bad = [r for r in res if not r[3]]
    print(len(res), "cards; smallest text", min(r[1] for r in res), "; overflow:", bad)
