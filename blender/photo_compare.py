"""Photo vs game at the fitted 1925 camera, with control points marked on both (system python3 + Pillow + numpy).

  python3 blender/photo_compare.py <game_shot.png> <proj.json> <out_dir> [tag] [--photo bnf]

game_shot.png: the in-game frame taken at the photo_fit.json pose (eye height, yaw = -bearing, pitch),
proj.json: the control points projected through the live three.js camera for that frame (pixels).
The game frame (vertical FOV 58°) is cropped about its centre to the photo's fitted horizontal FOV and
scaled to the photo's 1920 x 1360, so offsets are in photo pixels. Writes:
  photo-vs-game.png, photo-vs-game-grey.png, photo-game-blend.png, control-points.json
--photo bnf compares against the second photograph (refs/bnf-…, camera from photo_fit_bnf.json).
Besides the control points it reports two whole-image measures over the upper 55 % of the frame (the
buildings, wires and tree, above the people): the correlation of blurred edge maps (do the lines fall in
the same places?) and of blurred grey tone (are the light and dark masses in the same places?).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
BNF = "--photo" in sys.argv and sys.argv[sys.argv.index("--photo") + 1] == "bnf"
args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--photo"]
shot, projp, out = args[:3]
tag = args[3] if len(args) > 3 else ""
os.makedirs(out, exist_ok=True)
PHOTO_PATH = os.path.join(ROOT, "docs/research/refs/" + ("bnf-nanking-rd-troubles-1925.jpg" if BNF else "nanking-rd-1925-05-30.jpg"))
fit = json.load(open(os.path.join(ROOT, f"docs/screens/v2/louza-v2/blender/photo_fit{'_bnf' if BNF else ''}.json")))
src = open(os.path.join(ROOT, "blender/photo_fit.py")).read()
PHOTO = eval(src[src.index("PHOTO = {") + len("PHOTO = "):src.index("}\n", src.index("PHOTO = {")) + 1])
if BNF:
    PHOTO = eval(src[src.index("PHOTO_BNF = {") + len("PHOTO_BNF = "):src.index("}\n", src.index("PHOTO_BNF = {")) + 1])
# roles come from the fit report (fit / x-solved / tuned / fresh), so the labels follow how the camera was solved
_rep = json.load(open(os.path.join(ROOT, f"docs/screens/v2/louza-v2/blender/photo_fit_report{'_bnf' if BNF else ''}.json")))
role = lambda k: _rep["points"].get(k, {}).get("role", "other")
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
def _maps(img):
    g = np.asarray(ImageOps.grayscale(img).resize((480, round(480 * H / W)), Image.LANCZOS), np.float32) / 255
    g = g[: round(g.shape[0] * 0.55)]
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]; gy[1:-1] = g[2:] - g[:-2]
    e = np.hypot(gx, gy)
    def blur(a, r=3):
        k = np.ones(2 * r + 1) / (2 * r + 1)
        a = np.apply_along_axis(lambda m: np.convolve(m, k, "same"), 0, a)
        return np.apply_along_axis(lambda m: np.convolve(m, k, "same"), 1, a)
    return blur(e), blur(g, 6)


def _corr(a, b):
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))


(pe, pt), (ge, gt) = _maps(P), _maps(Gc)
whole = {"edge_corr_upper55": round(_corr(pe, ge), 3), "tone_corr_upper55": round(_corr(pt, gt), 3)}
errs = [r["err"] for r in rows.values()]
errs2 = [r["after_similarity"]["err"] for r in rows.values()]
chk = [r["err"] for r in rows.values() if r["role"] == "fresh"]
summary = {"photo": os.path.basename(PHOTO_PATH), "whole_image": whole, "n": len(rows),
           "fresh_checks": {"n": len(chk), "mean_err_px": round(float(np.mean(chk)), 1) if chk else None, "max_err_px": round(float(np.max(chk)), 1) if chk else None}, "image_px": [W, H], "mean_err_px": round(float(np.mean(errs)), 1), "median_err_px": round(float(np.median(errs)), 1),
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
ta = ("BnF photograph" if BNF else "Commons photograph") + ", Nanking Road at the Louza gate, 30 May 1925"
fc = summary["fresh_checks"]
tb = f"Game, fitted camera: mean offset {summary['mean_err_px']} px of 1920" + (f"; fresh checks {fc['mean_err_px']} px" if fc["n"] else "")
pair(mark(P.copy(), ppts), mark(Gc.copy(), gpts, ppts), ta, tb, os.path.join(out, f"photo-vs-game{tag}.png"))
Pg = ImageOps.grayscale(P).convert("RGB")
Gg = ImageOps.autocontrast(ImageOps.grayscale(Gc), cutoff=1).convert("RGB")
pair(mark(Pg.copy(), ppts), mark(Gg.copy(), gpts, ppts), ta + " (grey)", "Game (greyscale, autocontrast)", os.path.join(out, f"photo-vs-game-grey{tag}.png"))
Image.blend(Pg, Gg, 0.5).save(os.path.join(out, f"photo-game-blend{tag}.png"))
Gc.save(os.path.join(out, f"game-photo-crop{tag}.png"))
print(json.dumps(summary, indent=1))
for k, r in rows.items():
    print(f"{r['role']:8s} {k:16s} dx={r['dx']:7.1f} dy={r['dy']:7.1f} err={r['err']:6.1f}   after-sim err={r['after_similarity']['err']:6.1f}")
