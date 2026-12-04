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
    "stucco": 2.6, "brick_gr": 1.2, "brick_red": 1.2, "timber": 1.0, "tile": 1.2, "road": 2.0,
    "pave": 1.8, "polewood": 1.0, "granite": 1.0, "canvas": 1.0, "shutter": 1.2, "lattice": 1.0, "fret": 1.0,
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


# --- stucco: the coal-smoked render of the 30 May 1925 photographs. Up close the photos show a dark, gritty
# pebble-dash skin with pale lime wash surviving in lacy, hard-edged patches (5-30 cm), denser in some areas
# than others, so the walls read strongly mottled, light on dark, not evenly grey. (louza-v3: patch scale and
# contrast matched by eye to the splayed wing in refs/nanking-rd-1925-05-30.jpg.) Truly tileable band-passed
# FFT noise here: the older noise() helper averages with half-period shifts, which repeats at half the tile.
def fnoise(n, lo, hi, seed, stretch=1.0):
    """Tileable noise with features between lo and hi pixels (band-passed white noise), normalised to 0..1.
    stretch > 1 elongates the features vertically (still exactly tileable: it is done in the spectrum)."""
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((n, n)))
    ky, kx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing="ij")
    k = np.hypot(kx, ky * stretch) + 1e-9
    band = np.exp(-((np.log(k) - np.log(2 / (lo + hi))) ** 2) / (2 * (np.log(hi / lo) / 2.5) ** 2))
    a = np.real(np.fft.ifft2(f * band)).astype(np.float32)
    return (a - a.min()) / (a.max() - a.min() + 1e-6)


def warp(a, wx, wy, amp):
    n = a.shape[0]
    y, x = np.mgrid[0:n, 0:n]
    return a[np.floor(y + (wy - 0.5) * amp).astype(int) % n, np.floor(x + (wx - 0.5) * amp).astype(int) % n]


TILE_STUCCO = 2.6                                                  # metres per tile (must match TILE_M)
px_per_m = N / TILE_STUCCO
area = fnoise(N, 0.8 * px_per_m, 2.0 * px_per_m, 51)               # where the wash survives (metre scale)
lace = fnoise(N, 0.18 * px_per_m, 0.6 * px_per_m, 52)              # the patches themselves
lace = 0.75 * lace + 0.25 * fnoise(N, 0.05 * px_per_m, 0.12 * px_per_m, 58)   # ragged detail on their edges
drip = fnoise(N, 0.1 * px_per_m, 0.4 * px_per_m, 59, stretch=6.0)
lace = 0.55 * lace + 0.45 * drip                                     # wash runs down in vertical tongues
lace = warp(lace, fnoise(N, 12, 50, 53), fnoise(N, 12, 50, 54), 34)  # torn edges
grit = fnoise(N, 1.5, 4, 55)                                        # pebble-dash
h = fnoise(N, 20, 120, 56)
streak = fnoise(N, 8, 60, 57, stretch=12.0)
patch = np.clip((lace + 0.6 * (area - 0.5) - 0.52) * 5.0, 0, 1)    # stains with torn edges, not sun-flecks
c = hexc("#736d64") * (0.78 + 0.38 * grit)[..., None]               # mid-dark gritty render
wash = hexc("#a9a08d") * (0.9 + 0.14 * h)[..., None] * (0.88 + 0.2 * grit)[..., None]
speck = np.clip((fnoise(N, 0.015 * px_per_m, 0.05 * px_per_m, 60) - 0.6) * 6, 0, 1) * 0.55   # fine pale mottle in the dark
patch = np.maximum(patch, speck)
base = c.copy()
wash = base + 0.7 * (wash - base)   # up close at eye level full-strength wash read as camouflage; 0.7 still matches the photos' distance
c = c * (1 - patch)[..., None] + wash * patch[..., None]
c *= (1 - 0.16 * np.clip((0.42 - area) * 3, 0, 1))[..., None]      # deeper soot in places
c -= (0.07 * np.clip(streak - 0.4, 0, 1))[..., None]
save("stucco", c, h * 0.25 + patch * 0.35 + grit * 0.3, 3.0)

# --- grey brick with red bands (every 6th course), lime mortar
for name, base, band in (("brick_gr", "#5d5d59", "#74362b"), ("brick_red", "#7a3a2e", None)):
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
    col[mortar] = hexc("#9d988c") * 0.9
    col *= (0.78 + 0.3 * noise(N, [256, 64], [1, 0.5], seed=21 if band else 23))[..., None]  # soot mottling
    height = np.where(mortar, 0.0, 0.6 + 0.2 * noise(N, [8], [1]))
    save(name, col, height, 4.0)

# --- dark varnished timber (vertical grain)
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
g = noise(N, [64, 8], [1.0, 0.4])
grain = np.sin(x / 6.0 + 8 * g) * 0.5 + 0.5
col = hexc("#3B2A1E") * (0.75 + 0.35 * grain)[..., None]
save("timber", col, grain * 0.3, 1.5)

# --- weathered pole timber: sun-bleached grey with checks (the telegraph poles read pale in the photographs)
col = hexc("#948c7e") * (0.8 + 0.3 * grain)[..., None] * (0.9 + 0.15 * noise(N, [128, 16], [1, 0.5], seed=17))[..., None]
checks = (noise(N, [2], [1], seed=19) > 0.93) & ((x % 37) < 2)
col[checks] *= 0.55
save("polewood", col, grain * 0.3 + checks * -0.2, 1.5)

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
# louza-v3: darker, the tiled hoods read near-black in the photos
col = hexc("#46484a") * (0.7 + 0.45 * height)[..., None] * (0.92 + 0.14 * noise(N, [32, 6], [1, 0.4]))[..., None]
save("tile", col, height, 3.5)

# --- road: pale wood-block / tarred setts, worn (the 1925 photos show a pale road)
mortar, uid, fx, fy = grid_mask(N, 10, 20, 3)
per = np.random.default_rng(11).random(uid.max() + 1).astype(np.float32)
col = hexc("#B9B09C") * (0.95 + 0.05 * per[uid])[..., None] * (0.92 + 0.12 * noise(N, [64, 8], [1, 0.4]))[..., None]
col[mortar] *= 0.93  # the 1925 photographs show a smooth pale road: joints barely read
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
col = hexc("#c4baa4") * (0.92 + 0.05 * st)[..., None]  # louza-v3: weathered, the awnings read grey in the photos * (0.9 + 0.12 * noise(N, [64, 4], [1, 0.5]))[..., None]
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
col = (np.zeros((N, N, 3), np.float32) + hexc("#a2967f")) * (0.8 + 0.3 * noise(N, [32, 6], [1, 0.5], seed=61))[..., None]
save("fret", col, None, alpha=fret)  # pale weathered carving: the valances read light in the 1925 photographs


# --- leaf cluster card (alpha): broad palmate leaves of the London plane, the Settlement's planted tree.
# One card = a 1 m tuft; the Blender tree scatters a few hundred of them on its twigs.
L = 512
img = Image.new("RGBA", (L, L), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
lr = np.random.default_rng(42)
for i in range(34):
    cx, cy = lr.uniform(70, L - 70), lr.uniform(70, L - 70)
    r = lr.uniform(34, 62)
    a0 = lr.uniform(0, 2 * np.pi)
    g = lr.uniform(0.55, 1.0)
    col = tuple(int(v) for v in (np.array([62, 78, 40]) * g + np.array([18, 16, 6]) * lr.uniform(0, 1)))
    pts = []
    for k in range(40):  # five-lobed outline
        t = a0 + 2 * np.pi * k / 40
        rr = r * (0.62 + 0.38 * abs(np.cos(2.5 * (t - a0))))
        pts.append((cx + rr * np.cos(t), cy + rr * np.sin(t)))
    d.polygon(pts, fill=col + (255,))
    d.line([(cx, cy), (cx + r * 0.9 * np.cos(a0 + np.pi), cy + r * 0.9 * np.sin(a0 + np.pi))], fill=(46, 40, 26, 255), width=3)
    for k in range(5):  # veins
        t = a0 + 2 * np.pi * k / 5
        d.line([(cx, cy), (cx + r * 0.7 * np.cos(t), cy + r * 0.7 * np.sin(t))], fill=tuple(int(v * 0.8) for v in col) + (255,), width=2)
arr = np.asarray(img).astype(np.float32) / 255
shade = (0.75 + 0.35 * noise(L, [64, 8], [1, 0.4], seed=31)) * 1.35
save_rgb = arr[..., :3] * shade[..., None]
Image.fromarray((np.dstack([np.clip(save_rgb, 0, 1), arr[..., 3]]) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "leaf_c.png"))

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
    # added for the v2 Dong Chong corner (louza-v2): raised characters on the upper wall, as in the photo
    # (the exact wording there is unreadable; 同昌車行 / 腳踏車 are reconstruction)
    ("emblem", "emblem", "", "", 240, 240),                                # hanging box sign, wheel device (reconstruction)
    ("dc_vert", "relief", "同昌車行", "DONG CHONG", 130, 560),
    ("dc_vert2", "relief", "腳踏車", "BICYCLES", 130, 420),
    ("notice", "notice", "工部局警務處告示", "S.M.P. NOTICES", 700, 200),   # reconstruction: police notice board
]


def font(path, size, index=0):
    try:
        return ImageFont.truetype(path, size, index=index)
    except OSError:
        return ImageFont.truetype(path, size)


def draw_sign(d, box, kind, text, lang):
    x0, y0, x1, y1 = box
    if lang == "zh" and kind in ("fascia", "plate", "notice"):
        text = text[::-1]  # horizontal Chinese signs of 1925 read right to left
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
    elif kind == "relief":  # raised dark characters straight on the wall (no board)
        fg = (34, 30, 26)
    elif kind == "notice":
        d.rectangle(box, fill=(196, 188, 168))
        d.rectangle((x0 + 5, y0 + 5, x1 - 5, y1 - 5), outline=(40, 36, 32), width=4)
        for k in range(5):  # pasted bills under the heading
            bx = x0 + 20 + k * (w - 40) / 5
            d.rectangle((bx + 6, y0 + h * 0.48, bx + (w - 40) / 5 - 6, y1 - 14), fill=(226, 218, 198), outline=(120, 110, 96))
            for j in range(4):
                yy = y0 + h * 0.56 + j * h * 0.09
                d.line([(bx + 14, yy), (bx + (w - 40) / 5 - 14, yy)], fill=(70, 64, 56), width=3)
        f = font(SONG if lang == "zh" else SERIF, int(h * (0.24 if lang == "zh" else 0.2)), 3)
        d.text((x0 + w / 2, y0 + h * 0.24), text, font=f, fill=(30, 28, 26), anchor="mm")
        return None, None
    elif kind == "emblem":
        d.rectangle(box, fill=(24, 22, 20))
        d.rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), outline=(201, 164, 74), width=4)
        cx, cy, r = x0 + w / 2, y0 + h / 2, w * 0.3
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(201, 164, 74), width=7)
        for k in range(12):
            a = k * np.pi / 6
            d.line([(cx, cy), (cx + r * np.cos(a), cy + r * np.sin(a))], fill=(201, 164, 74), width=3)
        return None, None
    else:  # round
        d.ellipse(box, fill=(138, 31, 26))
        d.ellipse((x0 + 12, y0 + 12, x1 - 12, y1 - 12), outline=(236, 220, 180), width=5)
        fg = (236, 220, 180)
    vertical = kind in ("board", "banner", "relief") and lang == "zh"
    if vertical:
        chars = list(text)
        size = int(min(w * 0.72, (h - 40) / len(chars) * 0.9))
        f = font(SONG, size, 6 if kind in ("banner", "relief") else 3)  # heavier faces in Songti.ttc
        step = (h - 40) / len(chars)
        for i, ch in enumerate(chars):
            cx, cy = x0 + w / 2, y0 + 20 + step * (i + 0.5)
            d.text((cx, cy), ch, font=f, fill=fg, anchor="mm")
    else:
        if kind in ("board", "banner", "relief") and lang == "en":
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
        assert y + h <= A - 8, f"atlas overflow at {sid}"
        rects[sid] = {"kind": kind, "uv": [x / A, 1 - (y + h) / A, (x + w) / A, 1 - y / A], "aspect": w / h}
        x += w + 16
        row_h = max(row_h, h)
    img.save(os.path.join(OUT, f"signs_{lang}.png"))
    return rects


rects = atlas("zh")
atlas("en")
json.dump({"tile_m": TILE_M, "signs": rects}, open(os.path.join(OUT, "signs.json"), "w"), indent=1)
print("street textures ok:", sorted(f for f in os.listdir(OUT)))
