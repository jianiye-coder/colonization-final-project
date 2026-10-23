"""Photo vs game at the fitted 1925 camera, with control points marked on both (system python3 + Pillow + numpy).

  python3 blender/photo_compare.py <game_shot.png> <proj.json> <out_dir>

game_shot.png: the in-game frame taken at the photo_fit.json pose (eye height, yaw = -bearing, pitch),
proj.json: the control points projected through the live three.js camera for that frame (pixels).
The game frame (vertical FOV 58°) is cropped about its centre to the photo's fitted horizontal FOV and
scaled to the photo's 1920 x 1360, so offsets are in photo pixels. Writes:
  photo-vs-game.png, photo-vs-game-grey.png, photo-game-blend.png, control-points.json
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
shot, projp, out = sys.argv[1:4]
tag = sys.argv[4] if len(sys.argv) > 4 else ""
os.makedirs(out, exist_ok=True)
PHOTO_PATH = os.path.join(ROOT, "docs/research/refs/nanking-rd-1925-05-30.jpg")
fit = json.load(open(os.path.join(ROOT, "docs/screens/v2/louza-v2/blender/photo_fit.json")))
src = open(os.path.join(ROOT, "blender/photo_fit.py")).read()
PHOTO = eval(src[src.index("PHOTO = {") + len("PHOTO = "):src.index("}\n", src.index("PHOTO = {")) + 1])
CHECKS = eval(src[src.index("CHECKS = ") + len("CHECKS = "):src.index("]", src.index("CHECKS = ")) + 1])
STRUCTURE = eval(src[src.index("STRUCTURE = ") + len("STRUCTURE = "):src.index("]", src.index("STRUCTURE = ")) + 1])
role = lambda k: "fit" if k in STRUCTURE else "check" if k in CHECKS else "x-solved"
proj = json.load(open(projp))

P = Image.open(PHOTO_PATH).convert("RGB")
W, H = P.size
G = Image.open(shot).convert("RGB")
gw, gh = G.size
f_game = (gh / 2) / math.tan(math.radians(proj["fov"]) / 2)
cw = 2 * f_game * math.tan(math.radians(fit["hfov"]) / 2)
ch = cw * H / W
x0, y0 = gw / 2 - cw / 2, gh / 2 - ch / 2
s = W / cw
Gc = G.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((W, H), Image.LANCZOS)

rows = {}
gp, pp = [], []
for k, (u, v) in PHOTO.items():
    if k not in proj["pts"]:
        continue
    gx, gy, _ = proj["pts"][k]
    g = ((gx - x0) * s, (gy - y0) * s)
    rows[k] = {"role": role(k), "photo": list(PHOTO[k]), "game": [round(g[0], 1), round(g[1], 1)], "dx": round(g[0] - u, 1), "dy": round(g[1] - v, 1),
               "err": round(math.hypot(g[0] - u, g[1] - v), 1)}
    gp.append(g)
    pp.append((u, v))
gp, pp = np.array(gp), np.array(pp)
# best similarity (scale + shift, no rotation) game -> photo, to separate a framing/FOV offset from shape error
A = np.zeros((2 * len(gp), 3))
A[0::2, 0], A[0::2, 1] = gp[:, 0], 1
A[1::2, 0], A[1::2, 2] = gp[:, 1], 1
sc, tx, ty = np.linalg.lstsq(A, pp.reshape(-1), rcond=None)[0]
for (k, r), g in zip(rows.items(), gp):
    q = (sc * g[0] + tx, sc * g[1] + ty)
    r["after_similarity"] = {"dx": round(q[0] - r["photo"][0], 1), "dy": round(q[1] - r["photo"][1], 1), "err": round(math.hypot(q[0] - r["photo"][0], q[1] - r["photo"][1]), 1)}
errs = [r["err"] for r in rows.values()]
errs2 = [r["after_similarity"]["err"] for r in rows.values()]
chk = [r["err"] for r in rows.values() if r["role"] == "check"]
summary = {"n": len(rows), "held_out_checks": {"n": len(chk), "mean_err_px": round(float(np.mean(chk)), 1), "max_err_px": round(float(np.max(chk)), 1)}, "image_px": [W, H], "mean_err_px": round(float(np.mean(errs)), 1), "median_err_px": round(float(np.median(errs)), 1),
           "max_err_px": round(float(np.max(errs)), 1), "mean_err_pct_of_width": round(100 * float(np.mean(errs)) / W, 2),
           "similarity": {"scale": round(float(sc), 4), "shift": [round(float(tx), 1), round(float(ty), 1)], "mean_err_px": round(float(np.mean(errs2)), 1), "max_err_px": round(float(np.max(errs2)), 1)},
           "camera": fit, "game_crop": {"x0": round(x0, 1), "y0": round(y0, 1), "w": round(cw, 1), "h": round(ch, 1), "scale": round(s, 4)}}
json.dump({"summary": summary, "points": rows}, open(os.path.join(out, f"control-points{tag}.json"), "w"), indent=1)

font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 30)
small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 26)


def mark(img, pts, other=None, col=(255, 60, 40)):
    d = ImageDraw.Draw(img)
    for i, (k, (x, y)) in enumerate(pts.items()):
        d.ellipse((x - 13, y - 13, x + 13, y + 13), outline=col, width=5)
        d.text((x + 16, y - 34), str(i + 1), fill=col, font=font, stroke_width=3, stroke_fill=(0, 0, 0))
        if other:  # the photo's position, and the offset line
            ox, oy = other[k]
            d.line((ox - 10, oy, ox + 10, oy), fill=(60, 220, 255), width=4)
            d.line((ox, oy - 10, ox, oy + 10), fill=(60, 220, 255), width=4)
            d.line((ox, oy, x, y), fill=(60, 220, 255), width=3)
    return img


def pair(a, b, title_a, title_b, path):
    S = Image.new("RGB", (2 * W + 20, H + 120), (18, 18, 18))
    S.paste(a, (0, 60))
    S.paste(b, (W + 20, 60))
    d = ImageDraw.Draw(S)
    d.text((10, 12), title_a, fill=(235, 235, 235), font=font)
    d.text((W + 30, 12), title_b, fill=(235, 235, 235), font=font)
    items = [f"{i + 1} {k} ({r['role']})" for i, (k, r) in enumerate(rows.items())]
    half = (len(items) + 1) // 2
    d.text((10, H + 62), "   ".join(items[:half]), fill=(200, 200, 200), font=small)
    d.text((10, H + 90), "   ".join(items[half:]), fill=(200, 200, 200), font=small)
    S.save(path)


ppts = {k: tuple(r["photo"]) for k, r in rows.items()}
gpts = {k: tuple(r["game"]) for k, r in rows.items()}
ta = "Photograph, 30 May 1925 (Nanking Road at Louza gate)"
tb = f"Game, fitted camera: mean offset {summary['mean_err_px']} px (held-out checks {summary['held_out_checks']['mean_err_px']} px) of 1920"
pair(mark(P.copy(), ppts), mark(Gc.copy(), gpts, ppts), ta, tb, os.path.join(out, f"photo-vs-game{tag}.png"))
Pg = ImageOps.grayscale(P).convert("RGB")
Gg = ImageOps.autocontrast(ImageOps.grayscale(Gc), cutoff=1).convert("RGB")
pair(mark(Pg.copy(), ppts), mark(Gg.copy(), gpts, ppts), ta + " (grey)", "Game (greyscale, autocontrast)", os.path.join(out, f"photo-vs-game-grey{tag}.png"))
Image.blend(Pg, Gg, 0.5).save(os.path.join(out, f"photo-game-blend{tag}.png"))
Gc.save(os.path.join(out, f"game-photo-crop{tag}.png"))
print(json.dumps(summary, indent=1))
for k, r in rows.items():
    print(f"{r['role']:8s} {k:16s} dx={r['dx']:7.1f} dy={r['dy']:7.1f} err={r['err']:6.1f}   after-sim err={r['after_similarity']['err']:6.1f}")
