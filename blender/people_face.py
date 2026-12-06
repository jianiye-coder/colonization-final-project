"""Faces for the Nanking Road crowd: what a game character artist does to stop a MakeHuman head reading
as a doll, done procedurally so every person gets their own face.

  identity      a per-person face from ~20 MPFB targets drawn from a seeded RNG (skull, jaw, chin, cheeks,
                nose, lips, eyes, brows, ears) plus left/right asymmetry, and a baked *resting expression*:
                relaxed upper lids (no white-eyed stare), a little mouth and brow tension
  skin          the MakeHuman albedo repainted per person in its own UV space from 3D masks: warm blood in
                cheeks, nose, ears and lips, darker under-eyes and lash line, a shaved man's stubble shadow,
                a few moles, age blotches; plus a detail normal (creases from the albedo + pores) and a
                roughness map (oily T-zone, wet lips, glossy eyes, matte cloth)
  eyes          dark-brown irises with a limbal ring, off-white sclera with pink corners, lid shadow
                painted onto the top of the eyeball (games use an "eye occlusion" mesh for this)
  brows         the MakeHuman strand brows keep their strand luminance and soft alpha, in the person's hair
                colour, never flat black

Everything is rasterised per vertex into the texture's own UV space (like the hair shells), so it follows
the face whatever its shape. Used by people_lib.build_human / build_tile / finalize.
"""
import math
import os
import random
import numpy as np
from mathutils import Vector

# ------------------------------------------------------------------------------------------------ identity
POOL = {  # region: [(target, (min, max) weight)], each region contributes 1-3 picks
    "skull": [("head/head-oval", (0.1, 0.5)), ("head/head-round", (0.1, 0.45)), ("head/head-square", (0.1, 0.5)), ("head/head-rectangular", (0.1, 0.45)),
              ("head/head-diamond", (0.1, 0.4)), ("head/head-triangular", (0.1, 0.35)), ("head/head-invertedtriangular", (0.1, 0.35)),
              ("head/head-scale-vert-incr", (0.05, 0.3)), ("head/head-scale-vert-decr", (0.05, 0.3)), ("head/head-scale-horiz-incr", (0.05, 0.25)),
              ("head/head-scale-horiz-decr", (0.05, 0.25)), ("head/head-fat-decr", (0.05, 0.4))],
    "jaw": [("chin/chin-width-incr", (0.1, 0.5)), ("chin/chin-width-decr", (0.1, 0.5)), ("chin/chin-prominent-incr", (0.1, 0.5)), ("chin/chin-prominent-decr", (0.1, 0.4)),
            ("chin/chin-height-incr", (0.1, 0.45)), ("chin/chin-height-decr", (0.1, 0.4)), ("chin/chin-bones-incr", (0.1, 0.5)), ("chin/chin-bones-decr", (0.1, 0.4)),
            ("chin/chin-jaw-drop-incr", (0.1, 0.4)), ("chin/chin-prognathism-incr", (0.05, 0.3)), ("chin/chin-triangle", (0.1, 0.4))],
    "cheek": [("cheek/{s}-cheek-bones-incr", (0.1, 0.6)), ("cheek/{s}-cheek-bones-decr", (0.1, 0.4)), ("cheek/{s}-cheek-volume-incr", (0.05, 0.25)),
              ("cheek/{s}-cheek-volume-decr", (0.15, 0.6)), ("cheek/{s}-cheek-inner-incr", (0.1, 0.4)), ("cheek/{s}-cheek-trans-down", (0.1, 0.4))],
    "nose": [("nose/nose-scale-horiz-incr", (0.1, 0.5)), ("nose/nose-scale-horiz-decr", (0.1, 0.4)), ("nose/nose-scale-vert-incr", (0.1, 0.45)), ("nose/nose-scale-vert-decr", (0.1, 0.4)),
             ("nose/nose-scale-depth-incr", (0.1, 0.4)), ("nose/nose-scale-depth-decr", (0.1, 0.4)), ("nose/nose-hump-incr", (0.1, 0.5)), ("nose/nose-flaring-incr", (0.1, 0.5)),
             ("nose/nose-flaring-decr", (0.1, 0.35)), ("nose/nose-point-width-incr", (0.1, 0.5)), ("nose/nose-point-width-decr", (0.1, 0.4)), ("nose/nose-point-up", (0.1, 0.4)),
             ("nose/nose-point-down", (0.1, 0.4)), ("nose/nose-base-up", (0.1, 0.4)), ("nose/nose-base-down", (0.1, 0.4)), ("nose/nose-greek-incr", (0.1, 0.4)),
             ("nose/nose-nostrils-width-incr", (0.1, 0.5)), ("nose/nose-curve-convex", (0.1, 0.4)), ("nose/nose-curve-concave", (0.1, 0.4)), ("nose/nose-septumangle-incr", (0.1, 0.35))],
    "mouth": [("mouth/mouth-scale-horiz-incr", (0.1, 0.45)), ("mouth/mouth-scale-horiz-decr", (0.1, 0.45)), ("mouth/mouth-lowerlip-volume-incr", (0.1, 0.5)),
              ("mouth/mouth-lowerlip-volume-decr", (0.1, 0.4)), ("mouth/mouth-upperlip-volume-incr", (0.1, 0.45)), ("mouth/mouth-upperlip-volume-decr", (0.1, 0.4)),
              ("mouth/mouth-angles-down", (0.1, 0.4)), ("mouth/mouth-angles-up", (0.05, 0.25)), ("mouth/mouth-cupidsbow-incr", (0.1, 0.45)), ("mouth/mouth-philtrum-volume-incr", (0.1, 0.4)),
              ("mouth/mouth-trans-forward", (0.05, 0.3)), ("mouth/mouth-trans-backward", (0.05, 0.3)), ("mouth/mouth-laugh-lines-in", (0.1, 0.5)), ("mouth/mouth-upperlip-height-incr", (0.1, 0.4))],
    "eyes": [("eyes/{s}-eye-scale-incr", (0.05, 0.25)), ("eyes/{s}-eye-height1-decr", (0.1, 0.4)),
             ("eyes/{s}-eye-trans-in", (0.05, 0.3)), ("eyes/{s}-eye-trans-out", (0.05, 0.3)), ("eyes/{s}-eye-corner1-up", (0.1, 0.4)), ("eyes/{s}-eye-corner2-up", (0.1, 0.45)),
             ("eyes/{s}-eye-corner2-down", (0.1, 0.4)), ("eyes/{s}-eye-bag-incr", (0.1, 0.6)), ("eyes/{s}-eye-eyefold-down", (0.1, 0.5)), ("eyes/{s}-eye-eyefold-concave", (0.1, 0.4)),
             ("eyes/{s}-eye-push1-in", (0.1, 0.4)), ("eyes/{s}-eye-push2-in", (0.1, 0.4))],
    "brows": [("eyebrows/eyebrows-angle-up", (0.1, 0.45)), ("eyebrows/eyebrows-angle-down", (0.1, 0.45)), ("eyebrows/eyebrows-trans-down", (0.1, 0.4)),
              ("eyebrows/eyebrows-trans-up", (0.05, 0.25)), ("forehead/forehead-scale-vert-incr", (0.1, 0.4)), ("forehead/forehead-scale-vert-decr", (0.1, 0.4)),
              ("forehead/forehead-temple-decr", (0.1, 0.4)), ("forehead/forehead-trans-backward", (0.05, 0.3))],
    "ears": [("ears/{s}-ear-scale-incr", (0.05, 0.35)), ("ears/{s}-ear-scale-decr", (0.05, 0.3)), ("ears/{s}-ear-flap-incr", (0.1, 0.5)), ("ears/{s}-ear-lobe-incr", (0.1, 0.5)),
             ("ears/{s}-ear-lobe-decr", (0.1, 0.4)), ("ears/{s}-ear-rot-backward", (0.1, 0.4)), ("ears/{s}-ear-wing-incr", (0.1, 0.5))],
    "neck": [("neck/neck-scale-horiz-incr", (0.05, 0.3)), ("neck/neck-scale-horiz-decr", (0.05, 0.3)), ("neck/neck-double-incr", (0.05, 0.4)), ("neck/neck-scale-depth-incr", (0.05, 0.3))],
}
ASYM = ["asym-brown-1", "asym-brown-2", "asym-cheek-1", "asym-cheek-2", "asym-eye-1", "asym-eye-2", "asym-eye-3", "asym-eye-4", "asym-eye-5", "asym-jaw-1", "asym-jaw-2",
        "asym-mouth-1", "asym-mouth-2", "asym-nose-1", "asym-nose-2", "asym-nose-3", "asym-ear-1", "asym-temple-1"]


def identity(seed, race="asian", age=0.5, heavy=0.5, exclude=()):
    """A face of its own: region picks (both sides symmetric, so the asymmetry is deliberate), asymmetry,
    and a resting expression. Returns [(target path, weight)]."""
    rng = random.Random(seed)
    out = []
    counts = {"skull": 2, "jaw": 2, "cheek": 2, "nose": 3, "mouth": 3, "eyes": 3, "brows": 2, "ears": 2, "neck": 1}
    for region, n in counts.items():
        picks = rng.sample(POOL[region], k=min(n, len(POOL[region])))
        taken = set()
        for name, (lo, hi) in picks:
            stem = name.replace("-incr", "").replace("-decr", "").replace("-up", "").replace("-down", "")
            if stem in taken or any(e in name for e in exclude):
                continue  # never both directions of one slider
            taken.add(stem)
            w = round(rng.uniform(lo, hi), 3)
            if "{s}" in name:
                out += [(name.format(s="l"), w), (name.format(s="r"), w)]
            else:
                out.append((name, w))
    if heavy > 0.55:
        out += [("neck/neck-double-incr", 0.2)]
    for a in rng.sample(ASYM, k=3):
        out.append((f"asym/{a}-{rng.choice('lr')}", round(rng.uniform(0.15, 0.5), 3)))
    # resting expression: lids relaxed (the biggest single fix for MakeHuman's stare), a trace of tension
    unit = f"expression/units/{race}"
    lid = round(rng.uniform(0.06, 0.13) + 0.06 * max(0.0, age - 0.55), 3)
    out += [(f"{unit}/eye-left-slit", lid), (f"{unit}/eye-right-slit", round(lid * rng.uniform(0.85, 1.1), 3))]
    for u, lo, hi in (("mouth-compression", 0.05, 0.25), ("mouth-depression", 0.0, 0.18), ("eyebrows-left-down", 0.0, 0.15), ("eyebrows-right-down", 0.0, 0.15)):
        w = round(rng.uniform(lo, hi), 3)
        if w > 0.02:
            out.append((f"{unit}/{u}", w))
    return out


# ------------------------------------------------------------------------------------------------ rasterising per-vertex fields
def raster(obj, values, n, pad=2):
    """values: {vertex index: float} → n×n array in the object's UV space (bottom-up like Blender images)."""
    A = np.zeros((n, n), np.float32)
    W = np.zeros((n, n), np.float32)
    me = obj.data
    uv = me.uv_layers.active.data
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        P = np.array([uv[li].uv[:] for li in tri.loops], np.float32) * (n - 1)
        av = np.array([values.get(vi, 0.0) for vi in tri.vertices], np.float32)
        x0, y0 = np.floor(P.min(0)).astype(int) - 1
        x1, y1 = np.ceil(P.max(0)).astype(int) + 1
        if x1 - x0 > n // 3 or y1 - y0 > n // 3:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        (ax, ay), (bx, by), (cx, cy) = P
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        w0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
        w1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -0.08) & (w1 >= -0.08) & (w2 >= -0.08)
        val = w0 * av[0] + w1 * av[1] + w2 * av[2]
        yy, xx = ys[inside].clip(0, n - 1), xs[inside].clip(0, n - 1)
        A[yy, xx] = np.maximum(A[yy, xx], val[inside])
        W[yy, xx] = 1.0
    return A, W


def blur(a, r=2):
    """Separable box blur (r passes of 3-tap), wraps nothing."""
    out = a.copy()
    for _ in range(r):
        out = (np.roll(out, 1, 0) + out + np.roll(out, -1, 0)) / 3
        out = (np.roll(out, 1, 1) + out + np.roll(out, -1, 1)) / 3
    return out


def gauss(p, c, sx, sy, sz):
    d = p - c
    return math.exp(-0.5 * ((d.x / sx) ** 2 + (d.y / sy) ** 2 + (d.z / sz) ** 2))


# ------------------------------------------------------------------------------------------------ skin
def landmarks(P):
    mw = P.human.matrix_world
    head = [(i, mw @ v.co) for i, v in enumerate(P.human.data.vertices) if P.dom[i] == "head"]
    eyeL, eyeR = P.eyeL, P.eyeR
    ec = (eyeL + eyeR) / 2
    near_nose = [p for i, p in head if abs(p.x) < 0.012 and ec.z - 0.06 < p.z < ec.z - 0.015]
    nose = min(near_nose, key=lambda p: p.y) if near_nose else ec + Vector((0, -0.05, -0.04))
    chin_pts = [p for i, p in head if abs(p.x) < 0.015 and p.z < P.mouth.z - 0.02]
    chin = min(chin_pts, key=lambda p: p.y + 0.3 * p.z) if chin_pts else P.mouth + Vector((0, 0, -0.04))
    return dict(eyeL=eyeL, eyeR=eyeR, ec=ec, nose=nose, mouth=P.mouth, chin=chin, head=head)


def skin_fields(P, spec):
    """Per-vertex masks on the (culled) body, keyed by name."""
    L = landmarks(P)
    mw = P.human.matrix_world
    ears = P.human.vertex_groups.get("ears")
    lips = P.human.vertex_groups.get("lips")
    rng = random.Random(spec.get("seed", 1))
    moles = []
    for _ in range(rng.randint(1, 4)):
        side = rng.choice((-1, 1))
        moles.append(L["ec"] + Vector((side * rng.uniform(0.01, 0.06), rng.uniform(-0.12, -0.02), rng.uniform(-0.09, 0.03))))
    F = {k: {} for k in ("red", "under", "lash", "stubble", "tzone", "lip", "mole", "crease")}
    ec, nose, mouth, chin = L["ec"], L["nose"], L["mouth"], L["chin"]
    front_y = nose.y
    for i, v in enumerate(P.human.data.vertices):
        if P.dom[i] not in ("head", "neck_01"):
            continue
        p = mw @ v.co
        g = {P.human.vertex_groups[x.group].name: x.weight for x in v.groups}
        r = 0.0
        for sx in (-1, 1):  # cheeks
            r = max(r, gauss(p, Vector((sx * 0.042, front_y + 0.035, ec.z - 0.035)), 0.022, 0.03, 0.022))
        r = max(r, 0.8 * gauss(p, nose, 0.014, 0.03, 0.016))
        if ears and g.get("ears", 0) > 0.2:
            r = max(r, 0.7)
        F["red"][i] = r
        u = 0.0
        for e in (L["eyeL"], L["eyeR"]):
            u = max(u, gauss(p, e + Vector((0, -0.005, -0.02)), 0.018, 0.02, 0.008))
            F["lash"][i] = max(F["lash"].get(i, 0.0), gauss(p, e + Vector((0, -0.012, 0.009)), 0.014, 0.008, 0.0035))
            F["crease"][i] = max(F["crease"].get(i, 0.0), gauss(p, e + Vector((0, -0.008, 0.017)), 0.016, 0.012, 0.003))
        F["under"][i] = u
        t = max(gauss(p, Vector((0, front_y + 0.03, ec.z + 0.05)), 0.03, 0.04, 0.03), gauss(p, nose, 0.012, 0.03, 0.03))
        F["tzone"][i] = t
        F["lip"][i] = g.get("lips", 0.0)
        # stubble: below the cheek line, front half of the head, down under the jaw; not on the lips
        cheek_line = ec.z - 0.035 - 0.02 * min(1.0, abs(p.x) / 0.07)
        if p.z < cheek_line and p.y < ec.y + 0.07 and p.z > P.collar_top - 0.01:
            s = min(1.0, (cheek_line - p.z) / 0.02) * (1 - g.get("lips", 0.0))
            s *= 1.0 - gauss(p, mouth, 0.016, 0.05, 0.008)  # lips gap
            F["stubble"][i] = max(0.0, s)
        m = 0.0
        for c in moles:
            m = max(m, gauss(p, c, 0.0018, 0.004, 0.0018))
        F["mole"][i] = m
    return F


def paint_skin(P, a, spec):
    """a: n×n×4 skin tile (bottom-up, sRGB 0..1). Returns (albedo, normal-height, roughness)."""
    n = a.shape[0]
    F = skin_fields(P, spec)
    R = {k: raster(P.human, v, n)[0] for k, v in F.items()}
    for k in R:
        R[k] = blur(R[k], 3 if k not in ("lash", "mole") else 1)
    rgb = a[..., :3]
    # warm blood: cheeks, nose, ears
    red = np.array([0.80, 0.42, 0.38], np.float32)
    rgb = rgb * (1 - 0.22 * R["red"][..., None]) + red * (0.22 * R["red"][..., None]) * (rgb.mean(-1, keepdims=True) / 0.55)
    # under-eye: a little darker, cooler
    rgb *= 1 - 0.12 * spec.get("under", 1.0) * R["under"][..., None] * np.array([1.0, 1.05, 0.95], np.float32)
    # lash line and lid crease (read as lashes and depth at a distance)
    rgb *= 1 - 0.55 * R["lash"][..., None]  # the lash line (no lash cards in the crowd)
    rgb *= 1 - 0.12 * R["crease"][..., None]
    # lips: a touch more colour
    lipc = np.array([0.58, 0.37, 0.34], np.float32)
    rgb = rgb * (1 - 0.15 * R["lip"][..., None]) + lipc * 0.15 * R["lip"][..., None]
    # shaved men: stubble shadow, blue-grey, mottled
    st = spec.get("stubble", 0.0)
    if st:
        rng = np.random.default_rng(spec.get("seed", 1))
        grain = 0.75 + 0.5 * rng.random((n, n)).astype(np.float32)
        k = (st * R["stubble"] * grain)[..., None]
        rgb = rgb * (1 - 0.5 * k) + np.array([0.22, 0.22, 0.24], np.float32) * 0.5 * k
    rgb *= 1 - 0.6 * R["mole"][..., None]
    # age: blotches and a less even tone
    age = spec.get("age", 0.5)
    rng = np.random.default_rng(spec.get("seed", 1) + 7)
    if age > 0.6:
        bl = blur(rng.random((n, n)).astype(np.float32), 8)
        bl = np.clip((bl - bl.mean()) * 5, -1, 1)
        rgb *= (1 - 0.035 * (age - 0.6) / 0.4 * bl)[..., None]
    a[..., :3] = np.clip(rgb, 0, 1)
    # detail height: creases from the albedo (high-pass) + pores + lid crease
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    hp = lum - blur(lum, 4)
    pores = rng.random((n, n)).astype(np.float32)
    pores = pores - blur(pores, 1)
    height = 0.12 * blur(hp, 1) + 0.025 * pores - 0.06 * R["crease"]
    # roughness: skin 0.6, a little oilier T-zone, lips 0.5
    rough = 0.6 - 0.1 * R["tzone"] - 0.1 * R["lip"]
    return a, height, rough


# ------------------------------------------------------------------------------------------------ eyes
def paint_eyes(P, a, iris=(0.20, 0.12, 0.08)):
    """The eye painted from the eyeball's own geometry (angle from its forward axis), not by guessing the
    iris in the MakeHuman texture: black pupil, dark-brown iris with radial fibres and a darker limbal ring,
    warm off-white sclera that greys toward the edges, pink corners, and the upper lid's shadow."""
    n = a.shape[0]
    eyes = P.eyes
    mw = eyes.matrix_world
    ang, top, corner = {}, {}, {}
    for v in eyes.data.vertices:
        p = mw @ v.co
        c = P.eyeL if p.x > 0 else P.eyeR
        d = (p - c)
        r = max(d.length, 1e-4)
        d = d / r
        ang[v.index] = math.degrees(math.acos(max(-1.0, min(1.0, -d.y))))  # 0 = looking straight out (-Y)
        top[v.index] = max(0.0, d.z - 0.1)
        corner[v.index] = max(0.0, abs(d.x) - 0.35)
    A, W = raster(eyes, ang, n)
    A = np.where(W > 0, A, 90.0)
    T, _ = raster(eyes, top, n)
    C, _ = raster(eyes, corner, n)
    T, C = blur(T, 2), blur(C, 3)
    rng = np.random.default_rng(P.seed if hasattr(P, "seed") else 1)
    fib = 0.75 + 0.5 * blur(rng.random((n, n)).astype(np.float32), 1)
    iris_r, pupil_r = 21.0, 8.5
    ic = np.array(iris, np.float32)
    rgb = np.empty((n, n, 3), np.float32)
    sclera = np.array([0.82, 0.78, 0.73], np.float32) * (1 - 0.25 * np.clip((A - 40) / 50, 0, 1))[..., None]
    rim = np.clip(1 - np.abs(A - iris_r) / 3.5, 0, 1)
    irisc = ic[None, None, :] * fib[..., None] * (1.15 - 0.6 * np.clip((A - pupil_r) / (iris_r - pupil_r), 0, 1))[..., None]
    t_iris = np.clip((iris_r + 1.2 - A) / 2.4, 0, 1)[..., None]
    t_pupil = np.clip((pupil_r + 0.8 - A) / 1.6, 0, 1)[..., None]
    rgb = sclera * (1 - t_iris) + irisc * t_iris
    rgb = rgb * (1 - 0.6 * rim[..., None])
    rgb = rgb * (1 - t_pupil) + np.array([0.02, 0.015, 0.012], np.float32) * t_pupil
    pink = np.array([0.80, 0.56, 0.52], np.float32)
    k = np.clip(C * 2.2, 0, 0.6)[..., None]
    rgb = rgb * (1 - k) + pink * k
    rgb = rgb * (1 - 0.6 * np.clip(T * 1.6, 0, 1))[..., None]
    a[..., :3] = np.clip(rgb, 0, 1)
    a[..., 3] = 1.0
    return a


# ------------------------------------------------------------------------------------------------ brows
def paint_brows(a, color, density=1.0):
    """Keep the strands: colour = hair colour × strand luminance; alpha softened, not thresholded flat."""
    c = np.array(color, np.float32)
    lum = a[..., :3].mean(-1)
    strand = np.clip(1.15 - lum, 0.4, 1.2)
    a[..., :3] = np.clip(c[None, None, :] * (0.7 + 0.5 * (1 - strand))[..., None], 0, 1)
    a[..., 3] = np.clip(a[..., 3] * density * 1.1, 0, 1)
    return a


# ------------------------------------------------------------------------------------------------ normal from height
def height_to_normal(h, strength=6.0):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h)
    nrm = np.stack([-dx, -dy, nz], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    return nrm * 0.5 + 0.5


# ------------------------------------------------------------------------------------------------ ink style (picture-book faces)
# PEOPLE_STYLE=ink: the crowd drawn like a 1920s picture-story book (连环画) / woodcut print instead of almost-real
# skin, which is what made the MakeHuman faces uncanny. Flat skin with a little warmth, faces drawn with a few
# ink lines (upper lids, mouth, nostril shadow), dark ink eyes with one highlight, solid brush brows. The game
# adds cel shading and an ink outline (Population.tsx).
INK = np.array([0.10, 0.075, 0.065], np.float32)


def ink_skin(P, a, spec):
    n = a.shape[0]
    F = skin_fields(P, spec)
    R = {k: raster(P.human, v, n)[0] for k, v in F.items()}
    rgb = a[..., :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    mask = (lum > 0.2) & (lum < 0.95)
    base = np.median(rgb[mask], axis=0) if mask.any() else np.array([0.75, 0.58, 0.47], np.float32)
    flat = np.broadcast_to(base, rgb.shape).copy()
    out = flat * 0.88 + rgb * 0.12                      # a hint of the painted skin, mostly a flat wash
    red = blur(R["red"], 4)[..., None]
    out = out * (1 - 0.18 * red) + np.array([0.82, 0.48, 0.42], np.float32) * 0.18 * red
    lip = blur(R["lip"], 2)[..., None]
    out = out * (1 - 0.3 * lip) + np.array([0.62, 0.38, 0.34], np.float32) * 0.3 * lip
    st = spec.get("stubble", 0.0)
    if st:
        s = blur(R["stubble"], 3)[..., None] * st
        out = out * (1 - 0.18 * s) + np.array([0.42, 0.40, 0.42], np.float32) * 0.18 * s
    # ink: the upper lid line (bold), the lid crease (light), the line between the lips
    lash = np.clip((R["lash"] - 0.25) * 1.6, 0, 0.9)[..., None]   # a thin line on the lid margin only
    crease = np.clip((R["crease"] - 0.3) * 0.6, 0, 0.25)[..., None]
    out = out * (1 - lash) + INK * lash
    out = out * (1 - crease) + INK * crease
    mouth = _mouth_line(P, n)
    out = out * (1 - mouth[..., None]) + INK * mouth[..., None]
    a[..., :3] = np.clip(out, 0, 1)
    return a


def _mouth_line(P, n):
    mw = P.human.matrix_world
    m = P.mouth
    lg = P.human.vertex_groups.get("lips")
    if lg:  # where the lips meet: the middle of the lips group (the "mouth" joint sits higher, under the nose)
        lp = [mw @ v.co for v in P.human.data.vertices if any(x.group == lg.index and x.weight > 0.5 for x in v.groups)]
        if lp:
            m = Vector((0.0, min(p.y for p in lp), (min(p.z for p in lp) + max(p.z for p in lp)) / 2))
    vals = {}
    for i, v in enumerate(P.human.data.vertices):
        if P.dom[i] != "head":
            continue
        p = mw @ v.co
        d = p - m
        if d.y > 0.03:  # front of the face only
            continue
        vals[i] = math.exp(-0.5 * ((d.x / 0.02) ** 2 + (d.z / 0.0011) ** 2)) * (1.0 if abs(d.x) < 0.022 else 0.0)
    A, _ = raster(P.human, vals, n)
    return np.clip((A - 0.2) * 1.1, 0, 0.75)


def ink_eyes(P, a):
    """Dark ink irises with a single highlight, warm cream whites shaded under the lid."""
    n = a.shape[0]
    eyes = P.eyes
    mw = eyes.matrix_world
    ang, top, hl = {}, {}, {}
    for v in eyes.data.vertices:
        p = mw @ v.co
        c = P.eyeL if p.x > 0 else P.eyeR
        d = (p - c).normalized()
        ang[v.index] = math.degrees(math.acos(max(-1.0, min(1.0, -d.y))))
        top[v.index] = max(0.0, d.z - 0.05)
        hd = d - Vector((-0.22 if p.x > 0 else -0.22, -0.95, 0.22)).normalized()
        hl[v.index] = math.exp(-(hd.length / 0.09) ** 2)
    A, W = raster(eyes, ang, n)
    A = np.where(W > 0, A, 90.0)
    T, _ = raster(eyes, top, n)
    H, _ = raster(eyes, hl, n)
    cream = np.array([0.86, 0.81, 0.72], np.float32)
    rgb = np.broadcast_to(cream, (n, n, 3)).copy()
    rgb *= (1 - 0.45 * np.clip(blur(T, 2) * 1.8, 0, 1))[..., None]
    iris = np.clip((20.0 - A) / 2.0, 0, 1)[..., None]
    rgb = rgb * (1 - iris) + INK * 1.3 * iris
    h = np.clip(blur(H, 1) * 1.4, 0, 1)[..., None]
    rgb = rgb * (1 - h) + np.array([0.95, 0.93, 0.88], np.float32) * h
    a[..., :3] = np.clip(rgb, 0, 1)
    a[..., 3] = 1.0
    return a


def ink_brows(a, color):
    c = np.array(color, np.float32) * 0.8
    a[..., :3] = c
    a[..., 3] = np.clip(blur(a[..., 3], 1) * 1.6, 0, 1)
    return a


# ------------------------------------------------------------------------------------------------ manhua style (民国漫画)
# PEOPLE_STYLE=manhua: after Feng Zikai / Zhang Leping — faces barely drawn: a flat skin wash, two dark dot eyes
# (no whites, no lids), short brow strokes; the brush line and the wash do the rest (people_inkdraw.py).
def manhua_skin(P, a, spec):
    n = a.shape[0]
    rgb = a[..., :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    mask = (lum > 0.2) & (lum < 0.95)
    base = np.median(rgb[mask], axis=0) if mask.any() else np.array([0.78, 0.62, 0.5], np.float32)
    out = np.broadcast_to(base, rgb.shape).copy()
    F = skin_fields(P, spec)
    red = blur(raster(P.human, F["red"], n)[0], 5)[..., None]
    out = out * (1 - 0.12 * red) + np.array([0.86, 0.52, 0.46], np.float32) * 0.12 * red
    a[..., :3] = np.clip(out, 0, 1)
    return a


def manhua_eyes(P, a, skin_rgb):
    """Dot eyes: the eyeball is skin-coloured except a small dark pupil looking straight out."""
    n = a.shape[0]
    eyes = P.eyes
    mw = eyes.matrix_world
    ang = {}
    for v in eyes.data.vertices:
        p = mw @ v.co
        c = P.eyeL if p.x > 0 else P.eyeR
        d = (p - c).normalized()
        ang[v.index] = math.degrees(math.acos(max(-1.0, min(1.0, -d.y))))
    A, W = raster(eyes, ang, n)
    A = np.where(W > 0, A, 90.0)
    rgb = np.broadcast_to(np.array(skin_rgb, np.float32) * 0.92, (n, n, 3)).copy()
    dot = np.clip((21.0 - A) / 2.5, 0, 1)[..., None]
    rgb = rgb * (1 - dot) + INK * dot
    a[..., :3] = np.clip(rgb, 0, 1)
    a[..., 3] = 1.0
    return a


# ------------------------------------------------------------------------------------------------ comic style (国漫 line art)
# PEOPLE_STYLE=comic: clean thin line art over flat colour with one shadow tone (Jenny's reference: an old
# man in 长衫 and 马甲). The face is drawn, not blank: lid lines, nose wing, mouth, and for older people the
# nasolabial folds, forehead lines, crow's feet and under-eye lines. Strokes are drawn in 3D on the face
# (distance to polylines in the front plane) and rasterised into the skin's UV space.
LINE = np.array([0.16, 0.11, 0.085], np.float32)


def _strokes(P, polys, width):
    """Per-vertex stroke intensity on the front of the head for 3D polylines given as (x, z) in face space."""
    mw = P.human.matrix_world
    L = landmarks(P)
    ec = L["ec"]
    vals = {}
    for i, v in enumerate(P.human.data.vertices):
        if P.dom[i] != "head":
            continue
        p = mw @ v.co
        if p.y > ec.y + 0.025:
            continue
        best = 0.0
        for pts in polys:
            for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                dx, dz = bx - ax, bz - az
                t = max(0.0, min(1.0, ((p.x - ax) * dx + (p.z - az) * dz) / max(dx * dx + dz * dz, 1e-9)))
                d = math.hypot(p.x - (ax + t * dx), p.z - (az + t * dz))
                best = max(best, math.exp(-0.5 * (d / width) ** 2))
        vals[i] = best
    return vals


def comic_skin(P, a, spec):
    n = a.shape[0]
    rgb = a[..., :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    mask = (lum > 0.2) & (lum < 0.95)
    base = np.median(rgb[mask], axis=0) if mask.any() else np.array([0.78, 0.62, 0.5], np.float32)
    out = np.broadcast_to(base, rgb.shape).copy() * 0.9 + rgb * 0.1
    F = skin_fields(P, spec)
    R = {k: raster(P.human, F[k], n)[0] for k in ("red", "lip", "lash", "stubble")}
    red = blur(R["red"], 4)[..., None]
    out = out * (1 - 0.14 * red) + np.array([0.84, 0.5, 0.44], np.float32) * 0.14 * red
    lip = blur(R["lip"], 2)[..., None]
    out = out * (1 - 0.22 * lip) + np.array([0.66, 0.42, 0.38], np.float32) * 0.22 * lip
    st = spec.get("stubble", 0.0)
    if st:
        s = blur(R["stubble"], 3)[..., None] * st
        out = out * (1 - 0.14 * s) + np.array([0.45, 0.43, 0.45], np.float32) * 0.14 * s
    # drawn lines
    L = landmarks(P)
    ec, nose, m = L["ec"], L["nose"], P.mouth
    lg = P.human.vertex_groups.get("lips")
    if lg:
        mw = P.human.matrix_world
        lp = [mw @ v.co for v in P.human.data.vertices if any(x.group == lg.index and x.weight > 0.5 for x in v.groups)]
        if lp:
            m = Vector((0.0, 0.0, (min(p.z for p in lp) + max(p.z for p in lp)) / 2))
    age = spec.get("age", 0.5)
    eyes = [P.eyeL, P.eyeR]
    polys = []
    for e in eyes:
        sx = 1 if e.x > 0 else -1
        # upper lid: an arc over the eye opening, heavier at the outer corner
        polys.append([(e.x - sx * 0.014, e.z + 0.002), (e.x - sx * 0.005, e.z + 0.0065), (e.x + sx * 0.006, e.z + 0.0065), (e.x + sx * 0.0145, e.z + 0.001)])
        # nose wing
        polys.append([(sx * 0.011, nose.z + 0.004), (sx * 0.015, nose.z - 0.003), (sx * 0.011, nose.z - 0.008), (sx * 0.004, nose.z - 0.009)])
    polys.append([(-0.017, m.z + 0.0005), (-0.007, m.z), (0.007, m.z), (0.017, m.z + 0.0005)])  # mouth
    lines = _strokes(P, polys, 0.0011)
    light = []
    for e in eyes:
        sx = 1 if e.x > 0 else -1
        light.append([(e.x - sx * 0.01, e.z - 0.008), (e.x + sx * 0.004, e.z - 0.009), (e.x + sx * 0.012, e.z - 0.006)])  # lower lid
        light.append([(sx * 0.009, ec.z - 0.002), (sx * 0.0075, nose.z + 0.012)])                                        # side of the nose
        if age > 0.55:  # nasolabial fold and under-eye line
            light.append([(sx * 0.019, nose.z - 0.004), (sx * 0.027, m.z + 0.004), (sx * 0.028, m.z - 0.008)])
        if age > 0.65:  # crow's feet, forehead
            light += [[(e.x + sx * 0.016, e.z + 0.002), (e.x + sx * 0.024, e.z + 0.006)], [(e.x + sx * 0.016, e.z - 0.002), (e.x + sx * 0.023, e.z - 0.006)]]
    if age > 0.65:
        light += [[(-0.03, ec.z + 0.04), (0.0, ec.z + 0.043), (0.03, ec.z + 0.04)], [(-0.026, ec.z + 0.054), (0.0, ec.z + 0.057), (0.026, ec.z + 0.054)]]
    soft = _strokes(P, light, 0.0008)
    A, _ = raster(P.human, lines, n)
    S, _ = raster(P.human, soft, n)
    k = np.clip((A - 0.25) * 1.5, 0, 0.95)[..., None]
    ks = np.clip((S - 0.3) * 1.0, 0, 0.55)[..., None]
    out = out * (1 - k) + LINE * k
    out = out * (1 - ks) + LINE * ks
    a[..., :3] = np.clip(out, 0, 1)
    return a


def comic_eyes(P, a, skin_rgb):
    """Small dark irises, whites only a little lighter than the skin (no stare), lid shadow on top."""
    n = a.shape[0]
    eyes = P.eyes
    mw = eyes.matrix_world
    ang, top = {}, {}
    for v in eyes.data.vertices:
        p = mw @ v.co
        c = P.eyeL if p.x > 0 else P.eyeR
        d = (p - c).normalized()
        ang[v.index] = math.degrees(math.acos(max(-1.0, min(1.0, -d.y))))
        top[v.index] = max(0.0, d.z)
    A, W = raster(eyes, ang, n)
    A = np.where(W > 0, A, 90.0)
    T, _ = raster(eyes, top, n)
    white = np.array(skin_rgb, np.float32) * 0.35 + np.array([0.9, 0.87, 0.8], np.float32) * 0.65
    rgb = np.broadcast_to(white, (n, n, 3)).copy()
    rgb *= (1 - 0.35 * np.clip(blur(T, 2) * 2.0, 0, 1))[..., None]
    iris = np.clip((19.0 - A) / 1.5, 0, 1)[..., None]
    rgb = rgb * (1 - iris) + LINE * 1.1 * iris
    a[..., :3] = np.clip(rgb, 0, 1)
    a[..., 3] = 1.0
    return a
