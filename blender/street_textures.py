"""Tileable textures + signage atlases for the Blender street (run with system python3: numpy + Pillow).

  python3 blender/street_textures.py      -> assets-src/street/*.png, signs_zh.png, signs_en.png, signs.json

Materials follow docs/research/architecture-1925.md §1, §4 (hex values there). Each texture covers a fixed
real-world size (TILE_M below) so the Blender script can map UVs in metres.
Signage: period Chinese (traditional characters, 1925) and an English variant with the same layout,
so the site can swap them (?signs=en). "DONG CHONG CYCLE & MOTOR Co." is English in the 1925 photo itself.
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "assets-src", "street")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1925)
N = 1024

TILE_M = {  # metres covered by one texture repeat
    "stucco": 2.0, "brick_gr": 1.2, "brick_red": 1.2, "timber": 1.0, "tile": 1.2, "road": 2.0,
    "pave": 1.8, "granite": 1.0, "canvas": 1.0, "shutter": 1.2, "lattice": 1.0, "fret": 1.0,
}


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def noise(n, scales, weights, seed=None):
    r = np.random.default_rng(seed) if seed is not None else rng
    h = np.zeros((n, n), np.float32)
    for s, w in zip(scales, weights):
        base = r.random((max(2, n // s), max(2, n // s))).astype(np.float32)
        a = np.asarray(Image.fromarray((base * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255
        a = (a + np.roll(a, n // 2, 0) + np.roll(a, n // 2, 1) + np.roll(np.roll(a, n // 2, 0), n // 2, 1)) / 4
        h += w * (a - a.mean())
    return (h - h.min()) / (h.max() - h.min() + 1e-6)


def save(name, rgb, height=None, strength=3.0, alpha=None):
    rgb = np.clip(rgb, 0, 1)
    if alpha is not None:
        img = Image.fromarray((np.dstack([rgb, alpha]) * 255).astype(np.uint8), "RGBA")
    else:
        img = Image.fromarray((rgb * 255).astype(np.uint8))
    img.save(os.path.join(OUT, f"{name}_c.png"))
    if height is not None:
        dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
        dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
        n = np.stack([-dx, -dy, np.ones_like(height)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, f"{name}_n.png"))


def grid_mask(n, cols, rows, gap, offset_rows=True):
    """Running-bond units: returns (mortar mask, per-unit id)."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    rh, cw = n / rows, n / cols
    r = np.floor(y / rh)
    xs = x + (cw / 2) * (r % 2) * (1 if offset_rows else 0)
    c = np.floor(xs / cw) % cols
    fy, fx = (y % rh) / rh, (xs % cw) / cw
    mortar = (fy < gap / rh) | (fx < gap / cw)
    return mortar, (r * 1000 + c).astype(np.int64), fx, fy


# --- stucco: weathered lime render with rain streaks
h = noise(N, [128, 32, 8], [1.0, 0.5, 0.25])
streak = noise(N, [64, 4], [1.0, 0.6], seed=3)
streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).resize((N // 16, N)).resize((N, N), Image.BICUBIC), np.float32) / 255
# weathered: patchy lime wash over darker render, soot-grey blotches, rain streaks (the 1925 photos are grimy)
blot = noise(N, [256, 96, 24], [1.0, 0.7, 0.3], seed=5)
mold = np.clip((blot - 0.55) * 3, 0, 1)
c = hexc("#B9AF9A") * (0.86 + 0.2 * h)[..., None]
c = c * (1 - 0.32 * mold)[..., None] + hexc("#5f5a50") * (0.32 * mold)[..., None]
c -= (0.12 * np.clip(streak - 0.4, 0, 1))[..., None]
save("stucco", c, h * 0.6, 2.0)

# --- grey brick with red bands (every 6th course), lime mortar
for name, base, band in (("brick_gr", "#6E6F6B", "#8E3B2E"), ("brick_red", "#8E3B2E", None)):
    rows, cols = 22, 5  # 1.2 m tile: 5 bricks of 0.24 m, 22 courses of 0.055 m
    mortar, uid, fx, fy = grid_mask(N, cols, rows, 4)
    per = np.random.default_rng(7 if band else 9).random(uid.max() + 1).astype(np.float32)
    v = per[uid]
    course = (np.mgrid[0:N, 0:N][0] / (N / rows)).astype(int)
    col = np.zeros((N, N, 3), np.float32) + hexc(base)
    if band:
        col[(course % 6) == 0] = hexc(band)
    col *= (0.85 + 0.28 * v)[..., None]
    col *= (0.93 + 0.12 * noise(N, [16, 4], [1, 0.5]))[..., None]
    col[mortar] = hexc("#BDB8AC") * 0.92
    height = np.where(mortar, 0.0, 0.6 + 0.2 * noise(N, [8], [1]))
    save(name, col, height, 4.0)

# --- dark varnished timber (vertical grain)
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
g = noise(N, [64, 8], [1.0, 0.4])
grain = np.sin(x / 6.0 + 8 * g) * 0.5 + 0.5
col = hexc("#3B2A1E") * (0.75 + 0.35 * grain)[..., None]
save("timber", col, grain * 0.3, 1.5)

# --- shutter boards (排门板): vertical planks with numbers worn in
planks = (x % (N / 8)) < 5
col = hexc("#4a3424") * (0.8 + 0.3 * grain)[..., None]
col[planks] *= 0.45
save("shutter", col, np.where(planks, 0.0, 0.5), 3.0)

# --- small grey roof tiles (小青瓦): rows of overlapping curved tiles
rows, cols = 12, 10
ry = (y % (N / rows)) / (N / rows)
rx = (x % (N / cols)) / (N / cols)
curve = np.sin(rx * np.pi)
height = curve * 0.6 + (1 - ry) * 0.4
col = hexc("#55585A") * (0.7 + 0.45 * height)[..., None] * (0.92 + 0.14 * noise(N, [32, 6], [1, 0.4]))[..., None]
save("tile", col, height, 3.5)

# --- road: pale wood-block / tarred setts, worn (the 1925 photos show a pale road)
mortar, uid, fx, fy = grid_mask(N, 10, 20, 3)
per = np.random.default_rng(11).random(uid.max() + 1).astype(np.float32)
col = hexc("#B9B09C") * (0.9 + 0.12 * per[uid])[..., None] * (0.92 + 0.14 * noise(N, [64, 8], [1, 0.4]))[..., None]
col[mortar] *= 0.82
save("road", col, np.where(mortar, 0.0, 0.5), 2.0)

# --- pavement slabs
mortar, uid, fx, fy = grid_mask(N, 2, 2, 4, offset_rows=False)
per = np.random.default_rng(13).random(uid.max() + 1).astype(np.float32)
col = hexc("#B3A994") * (0.9 + 0.1 * per[uid])[..., None] * (0.9 + 0.16 * noise(N, [48, 6], [1, 0.5]))[..., None]
col[mortar] *= 0.75
save("pave", col, np.where(mortar, 0.0, 0.5), 2.0)

# --- granite (kerbs, gate caps)
sp = noise(N, [2, 1], [1, 1])
col = hexc("#9E9A90") * (0.82 + 0.3 * sp)[..., None]
save("granite", col, sp * 0.3, 1.0)

# --- canvas awning: faint stripes, weathered
st = ((x // (N / 12)) % 2).astype(np.float32)
col = hexc("#D8CDB4") * (0.92 + 0.05 * st)[..., None] * (0.9 + 0.12 * noise(N, [64, 4], [1, 0.5]))[..., None]
save("canvas", col, noise(N, [8], [1]) * 0.2, 1.0)

# --- timber lattice (window / balcony) with alpha
cell = N / 8
bar = ((x % cell) < 9) | ((y % cell) < 9) | (np.abs((x % cell) - (y % cell)) < 4) & ((x // cell + y // cell) % 2 == 0)
col = np.zeros((N, N, 3), np.float32) + hexc("#3B2A1E")
save("lattice", col, None, alpha=bar.astype(np.float32))

# --- fretwork valance (挂落): pierced pattern with alpha
cell = N / 6
fx, fy = (x % cell) / cell, (y % cell) / cell
ring = np.abs(np.hypot(fx - 0.5, fy - 0.5) - 0.32) < 0.06
cross = (np.abs(fx - 0.5) < 0.05) | (np.abs(fy - 0.5) < 0.05)
edge = (fy < 0.08) | (fy > 0.92)
fret = (ring | cross | edge).astype(np.float32)
col = np.zeros((N, N, 3), np.float32) + hexc("#2f2218")
save("fret", col, None, alpha=fret)

# =========================================================================================== signage atlas
SONG = "/System/Library/Fonts/Supplemental/Songti.ttc"
SERIF = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
A = 2048
SIGNS = [
    # id, kind, zh, en, w_px, h_px
    ("tongchang", "board", "同昌車行", "DONG CHONG", 180, 760),
    ("silk", "board", "綢緞洋貨", "SILKS", 180, 760),
    ("pharm", "board", "中西大藥房", "PHARMACY", 180, 900),
    ("tea", "board", "茶葉老店", "TEA", 180, 760),
    ("hats", "board", "鞋帽莊", "HATS", 180, 600),
    ("clock", "board", "鐘錶眼鏡", "CLOCKS", 180, 760),
    ("sale1", "banner", "大減價", "GREAT SALE", 200, 1000),
    ("sale2", "banner", "新到洋貨", "NEW GOODS", 200, 1000),
    ("sale3", "banner", "童叟無欺", "FAIR PRICES", 200, 1000),
    ("louza", "plate", "工部局老閘捕房", "LOUZA POLICE STATION", 900, 140),
    ("fascia1", "fascia", "協記綢莊", "HSIEH KEE SILKS", 900, 150),
    ("fascia2", "fascia", "源豐南貨", "YUEN FUNG PROVISIONS", 900, 150),
    ("round", "round", "車", "CYCLES", 240, 240),
]


def font(path, size, index=0):
    try:
        return ImageFont.truetype(path, size, index=index)
    except OSError:
        return ImageFont.truetype(path, size)


def draw_sign(d, box, kind, text, lang):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if kind in ("board", "fascia"):
        d.rectangle(box, fill=(21, 19, 17))
        d.rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), outline=(201, 164, 74), width=4)
        fg = (201, 164, 74)
    elif kind == "banner":
        d.rectangle(box, fill=(236, 230, 216))
        fg = (24, 20, 18)
    elif kind == "plate":
        d.rectangle(box, fill=(230, 226, 214))
        d.rectangle((x0 + 6, y0 + 6, x1 - 6, y1 - 6), outline=(32, 38, 46), width=3)
        fg = (32, 38, 46)
    else:  # round
        d.ellipse(box, fill=(138, 31, 26))
        d.ellipse((x0 + 12, y0 + 12, x1 - 12, y1 - 12), outline=(236, 220, 180), width=5)
        fg = (236, 220, 180)
    vertical = kind in ("board", "banner") and lang == "zh"
    if vertical:
        chars = list(text)
        size = int(min(w * 0.72, (h - 40) / len(chars) * 0.9))
        f = font(SONG, size, 6 if kind == "banner" else 3)  # heavier faces in Songti.ttc
        step = (h - 40) / len(chars)
        for i, ch in enumerate(chars):
            cx, cy = x0 + w / 2, y0 + 20 + step * (i + 0.5)
            d.text((cx, cy), ch, font=f, fill=fg, anchor="mm")
    else:
        if kind in ("board", "banner") and lang == "en":
            # English runs down the board, rotated, like the bilingual signs in the photos
            tmp = Image.new("RGBA", (h, w), (0, 0, 0, 0))
            td = ImageDraw.Draw(tmp)
            f = font(SERIF, int(w * 0.5))
            td.text((h / 2, w / 2), text, font=f, fill=fg + (255,), anchor="mm")
            return tmp.rotate(-90, expand=True), (x0, y0)
        f = font(SONG if lang == "zh" else SERIF, int(h * (0.55 if lang == "zh" else 0.42)), 3)
        if kind == "round":
            f = font(SONG if lang == "zh" else SERIF, int(h * (0.5 if lang == "zh" else 0.18)), 3)
        d.text((x0 + w / 2, y0 + h / 2), text, font=f, fill=fg, anchor="mm")
    return None, None


def atlas(lang):
    img = Image.new("RGBA", (A, A), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rects = {}
    x, y, row_h = 16, 16, 0
    for sid, kind, zh, en, w, h in SIGNS:
        if x + w > A - 16:
            x, y, row_h = 16, y + row_h + 16, 0
        box = (x, y, x + w, y + h)
        overlay, at = draw_sign(d, box, kind, zh if lang == "zh" else en, lang)
        if overlay is not None:
            img.alpha_composite(overlay, at)
        rects[sid] = {"kind": kind, "uv": [x / A, 1 - (y + h) / A, (x + w) / A, 1 - y / A], "aspect": w / h}
        x += w + 16
        row_h = max(row_h, h)
    img.save(os.path.join(OUT, f"signs_{lang}.png"))
    return rects


rects = atlas("zh")
atlas("en")
json.dump({"tile_m": TILE_M, "signs": rects}, open(os.path.join(OUT, "signs.json"), "w"), indent=1)
print("street textures ok:", sorted(f for f in os.listdir(OUT)))
