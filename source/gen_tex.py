"""Generate every texture of abg_safehouse as DDS files (system Python: numpy + Pillow).

    python gen_tex.py <cache dir> [name ...]

Writes <cache>/<texture>.dds and <cache>/index.json {texture: [w, h]}. Existing files are kept unless named.
Nothing here is downloaded: materials are procedural (texlib.py), pictures are painted below, and the pin-board
photos are crops of this project's own in-game screenshots (source/phase*_shots).
"""
import glob
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mats  # noqa: E402
import texlib as T  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def font(size, bold=False, mono=False):
    for name in (("consolab.ttf" if bold else "consola.ttf") if mono else ("arialbd.ttf" if bold else "arial.ttf"), "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def arr(img):
    return np.asarray(img.convert("RGB"), dtype=np.uint8)


# ----------------------------------------------------------------------------- paintings
def art_abstract(seed, size=512):
    rnd = random.Random(seed)
    img = Image.new("RGB", (size, size), (228, 218, 200))
    d = ImageDraw.Draw(img)
    pal = [(176, 112, 78), (96, 110, 92), (206, 170, 120), (60, 58, 56), (150, 132, 110)]
    for i in range(5):
        c = pal[i % len(pal)]
        x, y, r = rnd.randint(60, size - 60), rnd.randint(80, size - 80), rnd.randint(70, 170)
        if i % 2:
            d.pieslice([x - r, y - r, x + r, y + r], rnd.choice([0, 90, 180, 270]), rnd.choice([180, 270, 360]), fill=c)
        else:
            d.rounded_rectangle([x - r, y - r // 2, x + r, y + r // 2], radius=r // 2, fill=c)
    d.line([(40, size - 90), (size - 40, size - 60)], fill=(60, 58, 56), width=3)
    return paper(img, seed)


def art_botanical(seed, size=512):
    rnd = random.Random(seed)
    img = Image.new("RGB", (size, size), (232, 226, 212))
    d = ImageDraw.Draw(img)
    cx = size // 2
    d.line([(cx, size - 50), (cx - 10, 110)], fill=(52, 70, 52), width=4)
    for i in range(9):
        y = size - 90 - i * 38
        for side in (-1, 1):
            ln = 150 - i * 11 + rnd.randint(-10, 10)
            ang = math.radians(-35 - i * 2) if side > 0 else math.radians(215 + i * 2)
            x1, y1 = cx - 4 + math.cos(ang) * ln, y + math.sin(ang) * ln
            pts = [(cx - 4, y), ((cx + x1) / 2 + side * 6, (y + y1) / 2 - 22), (x1, y1), ((cx + x1) / 2 - side * 2, (y + y1) / 2 + 14)]
            d.polygon(pts, fill=(74 + i * 4, 104 + i * 3, 76 + i * 2))
    return paper(img, seed)


def art_landscape(seed, w=1024, h=512):
    rnd = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w]
    t = (y / h)[..., None]
    sky = np.array([236, 206, 160]) * (1 - t) + np.array([226, 150, 110]) * t
    img = sky.copy()
    sun = np.exp(-(((x - w * 0.68) ** 2 + (y - h * 0.38) ** 2) / (2 * 46.0 ** 2)))
    img += sun[..., None] * np.array([40, 60, 70])
    cols = [(196, 124, 96), (160, 96, 84), (112, 76, 80), (70, 60, 70), (46, 48, 56)]
    for i, c in enumerate(cols):
        base = h * (0.46 + 0.1 * i)
        n = np.zeros(w)
        for k in range(1, 7):
            n += np.sin(np.arange(w) / w * math.pi * 2 * k * (1 + i * 0.4) + rnd.uniform(0, 6.28)) * (26.0 / k)
        ridge = base + n * (1.2 - 0.12 * i)
        mesa = (np.sin(np.arange(w) / (60.0 + 30 * i) + i) > 0.7) * (-28.0 + 4 * i)        # flat-topped buttes
        mask = y > (ridge + mesa)[None, :]
        img[mask] = np.array(c) * (0.92 + 0.08 * rnd.random())
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    return paper(im, seed)


def paper(img, seed):
    a = np.asarray(img, dtype=np.float32)
    g = np.random.default_rng(seed).normal(0, 3.2, a.shape[:2])[..., None]
    return np.clip(a + g, 0, 255).astype(np.uint8)


def books(w=512, h=256):
    rnd = random.Random(4)
    img = Image.new("RGB", (w, h), (24, 20, 18))
    d = ImageDraw.Draw(img)
    pal = [(150, 62, 48), (52, 78, 96), (196, 170, 120), (74, 96, 74), (38, 38, 42), (214, 204, 186), (120, 84, 60), (170, 120, 60),
           (90, 60, 86), (228, 222, 210)]
    x = 0
    while x < w:
        bw = rnd.randint(14, 34)
        if x + bw > w - 8:
            bw = w - x
        top = rnd.randint(4, 46)
        c = rnd.choice(pal)
        d.rectangle([x, top, max(x + 1, x + bw - 2), h], fill=c)
        d.rectangle([x, top, x + 1, h], fill=tuple(int(v * 0.7) for v in c))
        lc = tuple(min(255, int(v * 1.35) + 20) for v in c) if sum(c) < 400 else tuple(int(v * 0.45) for v in c)
        if bw > 10:
            d.rectangle([x + 3, top + 18, x + bw - 5, top + 22], fill=lc)
            d.rectangle([x + 3, h - 40, x + bw - 5, h - 36], fill=lc)
        if bw > 20:
            d.rectangle([x + bw // 2 - 2, top + 40, x + bw // 2 + 1, h - 60], fill=lc)
        x += bw
    return paper(img, 4)


# ----------------------------------------------------------------------------- pin board + map
def street_map(size=512, seed=3):
    rnd = random.Random(seed)
    img = Image.new("RGB", (size, size), (222, 214, 192))
    d = ImageDraw.Draw(img)
    for i in range(0, size, 32):
        d.line([(i, 0), (i, size)], fill=(204, 196, 174), width=1)
        d.line([(0, i), (size, i)], fill=(204, 196, 174), width=1)
    for _ in range(26):
        x, y = rnd.randint(0, size), rnd.randint(0, size)
        w, h = rnd.randint(30, 90), rnd.randint(24, 70)
        d.rectangle([x, y, x + w, y + h], fill=rnd.choice([(200, 190, 168), (188, 180, 160), (210, 204, 186)]), outline=(150, 142, 124))
    for _ in range(9):
        pts = [(rnd.randint(-40, size + 40), rnd.randint(-40, size + 40))]
        for _ in range(4):
            pts.append((pts[-1][0] + rnd.randint(-160, 160), pts[-1][1] + rnd.randint(-160, 160)))
        d.line(pts, fill=(250, 246, 236), width=9, joint="curve")
        d.line(pts, fill=(170, 160, 140), width=1)
    d.line([(60, 440), (190, 330), (300, 300), (420, 120)], fill=(190, 40, 34), width=4)
    for (x, y) in ((60, 440), (300, 300), (420, 120)):
        d.ellipse([x - 12, y - 12, x + 12, y + 12], outline=(190, 40, 34), width=4)
    d.text((328, 98), "X", fill=(190, 40, 34), font=font(34, True))
    return paper(img, seed)


def pinboard(w=1024, h=512):
    rnd = random.Random(11)
    cd, _, _ = T.cork()
    bg = Image.fromarray(T.to_u8(cd)).resize((w, w)).crop((0, 0, w, h))
    shots = sorted(glob.glob(os.path.join(HERE, "phase0_shots", "*.jpg")) + glob.glob(os.path.join(HERE, "phase1_shots", "*.jpg")))
    pins = []

    def paste(im, x, y, ang, border=7):
        card = Image.new("RGB", (im.width + border * 2, im.height + border * 2 + 10), (236, 232, 222))
        card.paste(im, (border, border))
        card = card.convert("RGBA").rotate(ang, expand=True, resample=Image.BICUBIC)
        sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, 90), (0, 0), card.split()[3])
        bg.paste(sh.filter(ImageFilter.GaussianBlur(4)), (x + 4, y + 6), sh.filter(ImageFilter.GaussianBlur(4)))
        bg.paste(card, (x, y), card)
        pins.append((x + card.width // 2, y + 14))

    slots = [(30, 30), (250, 22), (40, 250), (270, 262), (700, 36), (820, 250)]
    for i, (x, y) in enumerate(slots):
        if shots:
            src = Image.open(shots[(i * 3) % len(shots)]).convert("RGB")
            cw = min(src.width, src.height * 4 // 3)
            ox = rnd.randint(0, max(0, src.width - cw))
            ph = src.crop((ox, 0, ox + cw, src.height)).resize((176, 132))
            ph = Image.blend(ph, ph.convert("L").convert("RGB"), 0.55)
        else:
            ph = Image.new("RGB", (176, 132), (90, 90, 96))
        paste(ph, x, y, rnd.uniform(-7, 7))
    mp = Image.fromarray(street_map(256, 8)).resize((230, 230))
    paste(mp, 458, 120, -3, border=4)
    d = ImageDraw.Draw(bg)
    for (x, y, c, txt) in ((480, 24, (238, 210, 96), "02:40\nSHIFT\nCHANGE"), (590, 380, (236, 150, 120), "2 CAMS\nBACK\nDOOR"), (700, 300, (170, 210, 160), "VAN\n@ 3RD")):
        d.rectangle([x, y, x + 86, y + 86], fill=c)
        d.multiline_text((x + 8, y + 10), txt, fill=(40, 36, 30), font=font(17, True), spacing=3)
        pins.append((x + 43, y + 8))
    order = [0, 6, 4, 5, 3, 6, 1]
    for a, b in zip(order[:-1], order[1:]):
        d.line([pins[a], pins[b]], fill=(170, 30, 28), width=3)
    for (x, y) in pins:
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(200, 36, 30), outline=(110, 16, 14))
        d.ellipse([x - 3, y - 4, x, y - 1], fill=(255, 170, 160))
    return arr(bg)


# ----------------------------------------------------------------------------- keyboard legends + screens
AMBER = (255, 176, 46)


def keys_atlas():
    img = Image.new("RGB", (1024, 1024), (10, 9, 8))
    d = ImageDraw.Draw(img)
    ids = mats.key_ids()
    for i, k in enumerate(ids):
        x, y, w, h = mats.key_cell(i)
        d.rounded_rectangle([x + 6, y + 6, x + w - 7, y + h - 7], radius=14, outline=(70, 46, 14), width=2)
        txt = {"DEL": "DEL", "ENT": "ENTER"}.get(k, k)
        f = font(74 if len(txt) == 1 else 60, True)
        bb = d.textbbox((0, 0), txt, font=f)
        d.text((x + (w - (bb[2] - bb[0])) / 2 - bb[0], y + (h - (bb[3] - bb[1])) / 2 - bb[1]), txt, fill=AMBER, font=f)
    glow = img.filter(ImageFilter.GaussianBlur(5))
    return np.maximum(arr(img), (np.asarray(glow, dtype=np.float32) * 0.6).astype(np.uint8))


def dots(d, x, y, text, size, colour, pitch=None):
    """Dot-matrix text: render small, then draw one dot per lit pixel."""
    f = font(11, True, mono=True)
    w = int(d.textlength(text, font=f)) + 2
    m = Image.new("L", (w, 14), 0)
    ImageDraw.Draw(m).text((1, 1), text, fill=255, font=f)
    a = np.asarray(m)
    p = pitch or size
    for yy in range(a.shape[0]):
        for xx in range(a.shape[1]):
            cx, cy = x + xx * p, y + yy * p
            on = a[yy, xx] > 110
            c = colour if on else tuple(int(v * 0.07) for v in colour)
            d.ellipse([cx, cy, cx + size * 0.72, cy + size * 0.72], fill=c)
    return w * p


def dui_static():
    """What the screens show before (or without) the live page: same layout as html/dui.html."""
    img = Image.new("RGB", (1024, 1024), (0, 0, 0))
    d = ImageDraw.Draw(img)
    R = mats.DUI
    x0, y0, x1, y1 = R["display"]
    d.rectangle([x0, y0, x1, y1], fill=(14, 8, 2))
    dots(d, x0 + 40, y0 + 46, "LOCKED", 9, AMBER)
    mono = font(15, mono=True)
    rnd = random.Random(2)
    for key, tint in (("mon1", (90, 255, 150)), ("mon2", (110, 200, 255)), ("mon3", (255, 190, 90))):
        x0, y0, x1, y1 = R[key]
        d.rectangle([x0, y0, x1, y1], fill=(6, 10, 14))
        d.rectangle([x0, y0, x1, y0 + 22], fill=(18, 26, 34))
        d.text((x0 + 8, y0 + 3), {"mon1": "root@safehouse:~# tail -f /var/log/relay", "mon2": "NET MAP  //  SANDY SHORES", "mon3": "CAM FEEDS"}[key],
               fill=(160, 180, 190), font=mono)
        if key == "mon1":
            for i in range(14):
                d.text((x0 + 8, y0 + 30 + i * 18), "%04x  %s" % (rnd.randint(0, 65535), "".join(rnd.choice("abcdef0123456789 .:/") for _ in range(46))),
                       fill=tuple(int(v * rnd.uniform(0.45, 1.0)) for v in tint), font=mono)
        elif key == "mon2":
            pts = [(x0 + rnd.randint(30, 480), y0 + rnd.randint(40, 270)) for _ in range(16)]
            for a in pts:
                for b in rnd.sample(pts, 2):
                    d.line([a, b], fill=(30, 70, 100), width=1)
            for a in pts:
                d.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], outline=tint, width=2)
        else:
            for i in range(4):
                cx, cy = x0 + 8 + (i % 2) * 252, y0 + 30 + (i // 2) * 128
                d.rectangle([cx, cy, cx + 244, cy + 120], fill=(16, 20, 22), outline=(60, 50, 30))
                d.text((cx + 6, cy + 4), "CAM %02d  REC" % (i + 1), fill=tint, font=mono)
                d.line([(cx, cy + 80 + i * 6), (cx + 244, cy + 60 + i * 9)], fill=(40, 46, 48), width=18)
    x0, y0, x1, y1 = R["rack"]
    d.rectangle([x0, y0, x1, y1], fill=(4, 5, 6))
    for row in range(20):
        for c in range(10):
            if rnd.random() < 0.7:
                cx, cy = x0 + 14 + c * 23, y0 + 12 + row * 24
                col = (60, 220, 255) if rnd.random() < 0.8 else (90, 255, 120)
                d.rectangle([cx, cy, cx + 12, cy + 6], fill=col)
    x0, y0, x1, y1 = R["aux"]
    d.rectangle([x0, y0, x1, y1], fill=(8, 10, 12))
    d.text((x0 + 10, y0 + 10), "UPLINK", fill=(110, 200, 255), font=font(22, True, mono=True))
    for i in range(24):
        hgt = rnd.randint(10, 190)
        d.rectangle([x0 + 10 + i * 10, y1 - 14 - hgt, x0 + 16 + i * 10, y1 - 14], fill=(60, 200, 240))
    return arr(img)


def glass_tex():
    a = np.zeros((16, 16, 4), np.uint8)
    a[..., :3] = (168, 190, 196)
    a[..., 3] = 46
    return a


# ----------------------------------------------------------------------------- main
def main():
    cache = sys.argv[1]
    only = set(sys.argv[2:])
    os.makedirs(cache, exist_ok=True)
    idx_path = os.path.join(cache, "index.json")
    index = json.load(open(idx_path)) if os.path.exists(idx_path) else {}

    def put(name, img, fmt="dxt1", mips=True):
        index[name] = [int(img.shape[1]), int(img.shape[0])]
        open(os.path.join(cache, name + ".dds"), "wb").write(T.dds(img, fmt, mips))

    def need(name, mat):
        return (not only and name not in index) or mat in only or name in only

    for mat, m in mats.M.items():
        k = m["kind"]
        if k == "pbr":
            if not need(f"abg_{mat}_d", mat):
                continue
            d, h, s = m["maker"]()
            put(f"abg_{mat}_d", T.downscale(T.to_u8(d), m["size"]))
            put(f"abg_{mat}_n", T.downscale(T.to_u8(T.normal_map(h, m["nstr"])), min(m["size"], 512)))
            put(f"abg_{mat}_s", T.downscale(T.to_u8(s), min(m["size"], 256)))
            print("tex", mat, flush=True)
        elif k in ("flat", "em"):
            if need(f"abg_{mat}_d", mat):
                put(f"abg_{mat}_d", T.to_u8(T.flat(m["rgb"])), "bgra", False)
        elif k == "glass":
            if need("abg_glass_d", mat):
                put("abg_glass_d", glass_tex(), "bgra", False)
                n = np.zeros((16, 16, 3), np.uint8)
                n[:] = (128, 128, 255)
                put("abg_glass_n", n, "bgra", False)
                s = np.zeros((16, 16, 3), np.uint8)
                s[:] = (255, 200, 128)
                put("abg_glass_s", s, "bgra", False)
    painted = {
        "abg_books_d": books, "abg_art1_d": lambda: art_abstract(5), "abg_art2_d": lambda: art_landscape(7),
        "abg_art3_d": lambda: art_botanical(9), "abg_photos_d": pinboard, "abg_map_d": street_map,
        "abg_dui": dui_static, "abg_keys": keys_atlas,
    }
    for name, fn in painted.items():
        if need(name, name):
            im = fn()
            put(name, im)
            Image.fromarray(im).save(os.path.join(cache, name + ".png"))
            print("img", name, flush=True)
    json.dump(index, open(idx_path, "w"), indent=1)
    print("TEX_OK", len(index))


main()
