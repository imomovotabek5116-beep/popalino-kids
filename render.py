"""Rasm va video chizish: original fon, Noto Emoji (Apache 2.0), Baloo 2 shrifti (OFL)."""
import gzip, io, json, math, os, subprocess
from functools import lru_cache
import cairosvg, cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import config
import setup_assets

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
setup_assets.main()
EMOJI = json.load(gzip.open(os.path.join(A, "emoji.json.gz"), "rt", encoding="utf-8"))
INK = (45, 42, 84)
SKIES = [("#8fd9ff", "#e6f8ff", "#7ed48a", "#58bd74"), ("#ffd08a", "#fff3d6", "#8fd6a0", "#5fbf86"),
         ("#c9b6ff", "#f3ecff", "#8ed3c7", "#5cb8a8"), ("#ffb3c7", "#fff0f4", "#a5d977", "#7cc257"),
         ("#8fe3d0", "#ecfdf7", "#ffd36b", "#f5b942")]


def key(e): return e.strip().replace("\ufe0f", "")
def has_emoji(e): return key(e) in EMOJI


@lru_cache(64)
def sprite(e, size):
    png = cairosvg.svg2png(EMOJI[key(e)].encode(), output_width=size, output_height=size)
    return np.array(Image.open(io.BytesIO(png)).convert("RGBA"))


@lru_cache(8)
def backdrop(i, w, h):
    top, low, hill, front = SKIES[i % len(SKIES)]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><defs><linearGradient id="g" x2="0" y2="1">
    <stop stop-color="{top}"/><stop offset="1" stop-color="{low}"/></linearGradient></defs><rect width="{w}" height="{h}" fill="url(#g)"/>
    <circle cx="{w*.86}" cy="{h*.09}" r="190" fill="#fff" opacity=".25"/><circle cx="{w*.86}" cy="{h*.09}" r="120" fill="#ffe27a"/>
    <ellipse cx="{w*.2}" cy="{h}" rx="{w*.75}" ry="{h*.3}" fill="{hill}"/>
    <ellipse cx="{w*.95}" cy="{h*1.03}" rx="{w*.8}" ry="{h*.27}" fill="{front}"/></svg>"""
    return np.array(Image.open(io.BytesIO(cairosvg.svg2png(svg.encode()))).convert("RGB"))


@lru_cache(1)
def cloud():
    c = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in ((75, 95, 45), (135, 70, 60), (200, 85, 50), (245, 105, 35)))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 150"><g fill="#fff" opacity=".85">{c}<rect x="60" y="90" width="200" height="50" rx="25"/></g></svg>'
    return np.array(Image.open(io.BytesIO(cairosvg.svg2png(svg.encode()))).convert("RGBA"))


@lru_cache(1)
def mascot():
    png = cairosvg.svg2png(url=os.path.join(os.path.dirname(A), "mascot.svg"), output_height=400)
    return np.array(Image.open(io.BytesIO(png)).convert("RGBA"))


def paste(dst, spr, cx, cy, scale=1.0, angle=0.0):
    if scale <= .01: return
    h, w = spr.shape[:2]
    r = int(math.hypot(w, h)*scale/2) + 2
    x0, y0 = int(cx)-r, int(cy)-r
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(dst.shape[1], x0+2*r), min(dst.shape[0], y0+2*r)
    if X0 >= X1 or Y0 >= Y1: return
    m = cv2.getRotationMatrix2D((w/2, h/2), angle, scale)
    m[0, 2] += cx-w/2-X0; m[1, 2] += cy-h/2-Y0
    pre = spr.copy() if spr.flags.owndata else np.array(spr)
    lay = cv2.warpAffine(pre, m, (X1-X0, Y1-Y0), flags=cv2.INTER_AREA if scale < .6 else cv2.INTER_LINEAR)
    a = cv2.cvtColor(lay[..., 3], cv2.COLOR_GRAY2RGB)
    roi = dst[Y0:Y1, X0:X1]
    fg = cv2.multiply(lay[..., :3], a, scale=1/255); bg = cv2.multiply(roi, 255-a, scale=1/255)
    dst[Y0:Y1, X0:X1] = cv2.add(fg, bg)


def font(s): return ImageFont.truetype(os.path.join(A, "Baloo2.ttf"), s)


def clean(t):
    if config.VOICE.startswith("uz"):
        for c in "ogOG": t = t.replace(c+"'", c+"ʻ")
    return t.replace("'", "’")


def fit(text, width, size, lines):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    while True:
        f, rows, cur = font(size), [], ""
        for w in text.split():
            t = f"{cur} {w}".strip()
            if cur and d.textlength(t, f) > width: rows.append(cur); cur = w
            else: cur = t
        rows.append(cur)
        if (len(rows) <= lines and all(d.textlength(r, f) <= width for r in rows)) or size <= 28: return f, rows, size
        size -= 4


def card(text, w=920, size=92):
    f, rows, s = fit(clean(text), w-110, size, 3)
    lh = int(s*1.12); h = lh*len(rows)+90
    im = Image.new("RGBA", (w, h+14), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 14, w-1, h+13), 56, fill=INK+(45,)); d.rounded_rectangle((0, 0, w-1, h-1), 56, fill=(255, 255, 255, 255))
    for i, r in enumerate(rows): d.text((w/2, 45+lh*(i+.5)), r, font=f, fill=INK, anchor="mm")
    return np.array(im)


def pop(t):
    """0 dan 1 ga sakrab chiqish."""
    if t <= 0: return 0
    return 1 if t >= .55 else 1 - math.exp(-9*t)*math.cos(13*t)


GRID = {1: [(0, 0)], 2: [(-1, 0), (1, 0)], 3: [(-1, -.9), (1, -.9), (0, .9)], 4: [(-1, -.9), (1, -.9), (-1, .9), (1, .9)],
        5: [(-1.9, -.95), (0, -.95), (1.9, -.95), (-.95, .95), (.95, .95)], 6: [(x, y) for y in (-.95, .95) for x in (-1.9, 0, 1.9)]}
SIZE = {1: 640, 2: 420, 3: 380, 4: 380, 5: 300, 6: 300}


def frame(sc, i, t, dur, T, cards):
    f = backdrop(i, 1080, 1920).copy()
    for k, (y, v) in enumerate(((250, 22), (430, -16), (150, 12))):
        paste(f, cloud(), (k*420+T*v+200) % 1500 - 200, y, .9-k*.15)
    n = sc["count"]; size = SIZE[n]; gap = size*.56
    step = min(.55, dur*.6/n)
    for k, (gx, gy) in enumerate(GRID[n]):
        p = pop(t-.08-k*step)
        paste(f, sprite(sc["emoji"], size), 540+gx*gap, 800+gy*gap+math.sin(T*2.6+k)*14, p, math.sin(T*2.1+k*1.3)*5)
    c = cards[i]
    paste(f, c, 540, 1340, .7+.3*pop(t-.1) if t > .1 else 0)
    paste(f, mascot(), 180, 1625+abs(math.sin(T*3.2))*-22, .62, math.sin(T*3.2)*4)   # Popalino
    return f


def video(data, lengths, wav, out, seed=0, fps=30):
    scenes = data["scenes"]
    cards = [card(s["text"]) for s in scenes]
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(fps),
        "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-ar", "44100", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    T = 0
    for i, (s, dur) in enumerate(zip(scenes, lengths)):
        for k in range(round(dur*fps)):
            p.stdin.write(frame(s, i, k/fps, dur, T, cards).tobytes()); T += 1/fps
    p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg videoni yig'a olmadi")


def poster(data, out, seed=0, handle=""):
    f = backdrop(seed, 1080, 1350).copy()
    t = card(data["title"], 960, 100); paste(f, t, 540, 60+t.shape[0]/2)
    y0 = 60+t.shape[0]+30; cell = (1350-y0-(90 if handle else 50))//2
    im = Image.fromarray(f); d = ImageDraw.Draw(im)
    for k in range(4):
        x, y = 60+(k % 2)*490, y0+(k//2)*cell
        d.rounded_rectangle((x, y, x+470, y+cell-20), 48, fill="white")
    f = np.array(im); im = None
    for k, it in enumerate(data["items"]):
        x, y = 295+(k % 2)*490, y0+(k//2)*cell; s = cell-20-150
        paste(f, sprite(it["emoji"], s), x, y+25+s/2)
    im = Image.fromarray(f); d = ImageDraw.Draw(im)
    for k, it in enumerate(data["items"]):
        x, y = 295+(k % 2)*490, y0+(k//2)*cell
        fo, rows, s = fit(clean(it["text"]), 420, 56, 2)
        for j, r in enumerate(rows): d.text((x, y+cell-20-65+(j-(len(rows)-1)/2)*s*1.0), r, font=fo, fill=INK, anchor="mm")
    if handle: d.text((540, 1350-45), handle, font=font(40), fill=INK, anchor="mm")
    im.save(out, "JPEG", quality=93)
