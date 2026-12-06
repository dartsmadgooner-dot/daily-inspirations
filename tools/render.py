"""Render 9:16 Reels for @youareenough202 from quotes.tsv."""
import subprocess, sys, os, textwrap
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
SERIF = "/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf"
SANS = "/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf"
SANS_L = "/usr/share/fonts/truetype/google-fonts/Poppins-Light.ttf"
for p in (SERIF, SANS, SANS_L):
    assert os.path.exists(p), p

PALETTES = {  # top, bottom
    "Self-Worth": ((46, 26, 38), (150, 82, 96)),
    "Rest": ((20, 30, 48), (72, 104, 140)),
    "Resilience": ((40, 28, 14), (138, 100, 38)),
    "Healing": ((18, 38, 34), (74, 128, 110)),
    "Growth": ((24, 38, 20), (96, 130, 70)),
    "Courage": ((48, 20, 16), (168, 84, 52)),
    "Calm": ((26, 26, 48), (104, 100, 150)),
}
CREAM = (250, 236, 210)


def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def background(cat):
    top, bot = PALETTES[cat]
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    d = ImageDraw.Draw(img)
    f = font(SANS, 34)
    label = cat.upper()
    d.text((W / 2, 250), label, font=f, fill=CREAM, anchor="mm")
    f2 = font(SANS_L, 32)
    d.text((W / 2, 305), "@youareenough202", font=f2, fill=(255, 255, 255, 200), anchor="mm")
    return img


def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if f.getlength(trial) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def quote_layer(text):
    size = 92
    while True:
        f = font(SERIF, size, 600)
        lines = wrap(text.replace("'", "\u2019"), f, 900)
        lh = int(size * 1.3)
        if len(lines) * lh <= 620 or size <= 60:
            break
        size -= 4
    block = len(lines) * lh
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    qf = font(SERIF, 200, 700)
    y0 = 880 - block / 2
    d.text((W / 2, y0 - 110), "“", font=qf, fill=CREAM, anchor="mm")
    for i, ln in enumerate(lines):
        d.text((W / 2, y0 + i * lh + lh / 2), ln, font=f, fill="white", anchor="mm")
    d.line([(W / 2 - 40, y0 + block + 60), (W / 2 + 40, y0 + block + 60)], fill=CREAM, width=4)
    return img


def cta_layer():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(SANS, 38)
    msg = "Send this to someone who needs it"
    tw = f.getlength(msg)
    d.rounded_rectangle([W / 2 - tw / 2 - 40, 1340, W / 2 + tw / 2 + 40, 1430], radius=45,
                        fill=(255, 255, 255, 40), outline=(255, 255, 255, 120), width=2)
    d.text((W / 2, 1385), msg, font=f, fill="white", anchor="mm")
    return img


def render(idx, cat, text, outdir, tmp):
    bg, q, c = (os.path.join(tmp, f"{n}.png") for n in ("bg", "q", "c"))
    background(cat).save(bg)
    quote_layer(text).save(q)
    cta_layer().save(c)
    out = os.path.join(outdir, f"{idx:03d}.mp4")
    dur = 9
    # Soft ambient pad: A-major-ish chord, slow tremolo, fades
    root = [110, 220, 277.18, 329.63, 440] if idx % 2 else [98, 196, 246.94, 293.66, 392]
    expr = "+".join(f"{a}*sin(2*PI*{fr}*t)" for a, fr in zip([0.25, 0.18, 0.12, 0.12, 0.06], root))
    audio = (f"aevalsrc='({expr})*(0.8+0.2*sin(2*PI*0.25*t))':s=48000:d={dur},"
             f"lowpass=f=1800,afade=t=in:d=1.5,afade=t=out:st={dur-2}:d=2,volume=0.8,aformat=channel_layouts=stereo")
    fc = (
        "[0:v]scale=1188:2112,zoompan=z='1.0':d=1:s=1080x1920,format=yuv420p[bgv];"
        "[1:v]format=rgba,fade=t=in:st=0.4:d=1.2:alpha=1[qv];"
        "[2:v]format=rgba,fade=t=in:st=5.5:d=0.8:alpha=1[cv];"
        "[bgv][qv]overlay=x=0:y='max(0,40-40*t/1.6)'[a];"
        "[a][cv]overlay=0:0,fade=t=out:st=8.4:d=0.6,format=yuv420p[v]"
    )
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-loop", "1", "-framerate", "30", "-t", str(dur), "-i", bg,
           "-loop", "1", "-framerate", "30", "-t", str(dur), "-i", q,
           "-loop", "1", "-framerate", "30", "-t", str(dur), "-i", c,
           "-f", "lavfi", "-i", audio,
           "-filter_complex", fc, "-map", "[v]", "-map", "3:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-maxrate", "4M", "-bufsize", "8M",
           "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-profile:v", "high",
           "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
           "-movflags", "+faststart", "-t", str(dur), out]
    subprocess.run(cmd, check=True)
    return out


if __name__ == "__main__":
    src, outdir = sys.argv[1], sys.argv[2]
    only = int(sys.argv[3]) if len(sys.argv) > 3 else None
    os.makedirs(outdir, exist_ok=True)
    tmp = "/tmp/reeltmp"
    os.makedirs(tmp, exist_ok=True)
    rows = [l.rstrip("\n").split("\t") for l in open(src) if l.strip()]
    for i, (cat, text) in enumerate(rows, 1):
        if only and i != only:
            continue
        print(render(i, cat, text, outdir, tmp))
