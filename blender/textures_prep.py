"""Pre-process MakeHuman CC0 textures for Chen Liang (run with system python3; numpy + Pillow).
  skin_chen.png        less orange, a touch less saturated, gentle unevenness (no plastic-flat skin)
  skin_pores_n.png     tileable micro-detail normal map (pores / fine wrinkles), used repeated ×14
  cloth_wool_n.png     tileable wool-serge normal map for the tunic and cap
  eye_darkbrown.png    the brown eye texture with a darker, East-Asian dark-brown iris
"""
import os
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MH = os.path.join(os.path.dirname(HERE), "assets-src", "mh")
OUT = os.path.join(os.path.dirname(HERE), "assets-src", "mh_proc")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1925)


def tileable_noise(n, scales, weights):
    """Sum of wrapped, blurred white noise at several scales → tileable height field in [0, 1]."""
    h = np.zeros((n, n), np.float32)
    for s, w in zip(scales, weights):
        base = rng.random((n // s, n // s)).astype(np.float32)
        im = Image.fromarray((base * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
        a = np.asarray(im, np.float32) / 255.0
        # wrap-blend the seam so it tiles
        a = (a + np.roll(a, n // 2, 0) + np.roll(a, n // 2, 1) + np.roll(np.roll(a, n // 2, 0), n // 2, 1)) / 4
        h += w * (a - a.mean())
    h = (h - h.min()) / (h.max() - h.min() + 1e-6)
    return h


def to_normal(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h)
    n = np.stack([-dx, -dy, nz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8))


# skin colour: pull orange toward a neutral warm beige, -10% saturation, slight mottling
skin = np.asarray(Image.open(os.path.join(MH, "skins/young_asian_male/young_lightskinned_male_diffuse3.png")).convert("RGB"), np.float32) / 255
lum = skin @ np.array([0.299, 0.587, 0.114], np.float32)
skin = lum[..., None] + (skin - lum[..., None]) * 0.86
skin *= np.array([0.985, 0.99, 1.0], np.float32)
mott = tileable_noise(2048, [256, 64], [1.0, 0.5])
skin *= (0.97 + 0.06 * mott)[..., None]
Image.fromarray((np.clip(skin, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "skin_chen.png"))

# pores: fine high-frequency bumps + sparse deeper pits
h = tileable_noise(512, [2, 4, 16], [1.0, 0.6, 0.35])
pits = (rng.random((512, 512)) > 0.985).astype(np.float32)
pits = np.asarray(Image.fromarray((pits * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
to_normal(h - pits * 0.6, 3.0).save(os.path.join(OUT, "skin_pores_n.png"))

# wool serge: diagonal twill + fibre noise
n = 512
y, x = np.mgrid[0:n, 0:n].astype(np.float32)
twill = 0.5 + 0.5 * np.sin((x + y) * (2 * np.pi / 6.0))
fib = tileable_noise(n, [1, 3, 8], [0.6, 0.4, 0.3])
to_normal(twill * 0.55 + fib * 0.45, 2.2).save(os.path.join(OUT, "cloth_wool_n.png"))

# eyes: darken saturated (iris) pixels toward a deep brown
eye = np.asarray(Image.open(os.path.join(MH, "eyes/materials/brown_eye.png")).convert("RGBA"), np.float32) / 255
rgb, a = eye[..., :3], eye[..., 3:]
mx, mn = rgb.max(-1, keepdims=True), rgb.min(-1, keepdims=True)
sat = (mx - mn) / (mx + 1e-6)
iris = np.clip((sat - 0.18) * 4, 0, 1)
dark = rgb * np.array([0.42, 0.33, 0.28], np.float32)
rgb = rgb * (1 - iris) + dark * iris
Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), a], -1) * 255).astype(np.uint8)).save(os.path.join(OUT, "eye_darkbrown.png"))
print("textures ok")
