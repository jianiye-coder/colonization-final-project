"""
Chen Liang (composite: a 19-year-old Shanghai University student, 1925), sculpted from anatomical forms.

Units are metres, Z up, the figure faces -Y, and +X is his left. Proportions follow adult male anthropometry
for a slim young East Asian man, 1.72 m: head 0.225 m (vertex to menton), head breadth 0.153, length 0.183,
bizygomatic 0.140, bigonial 0.108, interpupillary 0.063, palpebral fissure 27 mm, alar width 37 mm,
mouth width 49 mm, ear height 61 mm. Small left/right differences are deliberate (ASYM).
"""
import numpy as np
from sdf import (Part, capsule, ellipsoid, frame, length, limb, rot, round_cone, slab_almond, smax, smin,
                 sphere, ssub)

# left (+1) and right (-1) differ a little, as faces do: millimetres, applied where noted
ASYM = {
    1: dict(eye_z=0.0006, eye_x=0.0003, brow_z=0.0008, cheek=1.02, jaw=1.00, ear_z=-0.0012, ear_rot=0.03, mouth_z=0.0004),
    -1: dict(eye_z=0.0, eye_x=0.0, brow_z=0.0, cheek=1.0, jaw=1.025, ear_z=0.0, ear_rot=0.0, mouth_z=0.0),
}
NOSE_DEV = 0.0006  # the nose tip sits a hair to his right
EYE_R = 0.0121  # eyeball radius (a 24 mm eye)


def eye_center(s):
    a = ASYM[s]
    return np.array([s * (0.0315 + a['eye_x']), -0.0702, 1.6085 + a['eye_z']])


def eye_frame(s):
    """Local frame for an eye: x lateral (outward), y back (into the head), z up."""
    R = np.eye(3)
    R[0] = [s, 0, 0]
    return R


# ---------------------------------------------------------------------------------------------- head
# The head is lofted from measured cross-sections (a superellipse per height: front and back halves), so its
# silhouettes from the front, side and top follow anthropometric data; features are then added on top with
# small amplitudes. Columns: z, y_front (midline, without nose and lips), y_back, y_widest, half-width,
# front squareness, back squareness.
HEAD_LEVELS = np.array([
    # z      y_front  y_back   y_mid   W       nf    nb
    *[[z, 0.0065 - 0.0905 * f, 0.0065 + 0.0935 * f, 0.0065, 0.0758 * f, 2.2, 2.15]
      for z, f in ((z, np.sqrt(max(1 - ((z - 1.651) / 0.0694) ** 2, 0.0025))) for z in
                   (1.7203, 1.7195, 1.718, 1.715, 1.710, 1.703, 1.694, 1.683, 1.671))],
    [1.660,  -0.0835, 0.0975,  0.006,  0.0752, 2.35, 2.15],
    [1.640,  -0.0898, 0.0995,  0.006,  0.0755, 2.6,  2.15],
    [1.626,  -0.0884, 0.0995,  0.005,  0.0762, 2.75, 2.1],
    [1.608,  -0.0845, 0.0975,  0.004,  0.0765, 2.85, 2.1],
    [1.590,  -0.0885, 0.0925,  0.002,  0.0735, 3.0,  2.1],
    [1.572,  -0.0952, 0.0855,  0.000,  0.0662, 2.7,  2.1],
    [1.556,  -0.0975, 0.0770, -0.002,  0.0605, 2.15, 2.1],
    [1.545,  -0.0958, 0.0700, -0.004,  0.0572, 2.1,  2.1],
    [1.532,  -0.0915, 0.0580, -0.008,  0.0540, 2.3,  2.1],
    [1.519,  -0.0930, 0.0320, -0.016,  0.0502, 2.6,  2.0],
    [1.508,  -0.0885, 0.0040, -0.026,  0.0450, 2.8,  2.0],
    [1.501,  -0.0800, -0.020, -0.036,  0.0330, 2.6,  2.0],
    [1.4970, -0.0680, -0.036, -0.050,  0.0170, 2.2,  2.0],
])


def _pchip_slopes(x, y):
    """Fritsch-Carlson slopes for a monotone cubic through (x, y), per column of y."""
    h = np.diff(x)[:, None]
    dl = np.diff(y, axis=0) / h
    m = np.zeros_like(y)
    for i in range(1, len(x) - 1):
        a, b = dl[i - 1], dl[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        ok = (a * b) > 0
        m[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)), 0)
    m[0], m[-1] = dl[0], dl[-1]
    return m


def _catmull(table, z):
    """Monotone cubic interpolation (PCHIP) of every column of `table` (rows by descending z) at heights z."""
    zs = table[::-1, 0]
    vals = table[::-1, 1:]
    key = id(table)
    if _SLOPES.get(key) is None:
        _SLOPES[key] = _pchip_slopes(zs, vals)
    m = _SLOPES[key]
    i = np.clip(np.searchsorted(zs, z) - 1, 0, len(zs) - 2)
    h = (zs[i + 1] - zs[i])[:, None]
    t = ((z - zs[i])[:, None]) / h
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * vals[i] + (t3 - 2 * t2 + t) * h * m[i]
            + (-2 * t3 + 3 * t2) * vals[i + 1] + (t3 - t2) * h * m[i + 1])


_SLOPES = {}


def head_loft(P):
    z = P[:, 2]
    z0, z1 = HEAD_LEVELS[-1, 0], HEAD_LEVELS[0, 0]
    zc = np.clip(z, z0, z1)
    yf, yb, ym, W, nf, nb = _catmull(HEAD_LEVELS, zc).T
    W = np.maximum(W, 1e-4)
    x, dy = P[:, 0], P[:, 1] - ym
    front = dy < 0
    b = np.maximum(np.where(front, ym - yf, yb - ym), 1e-4)
    n = np.where(front, nf, nb)
    rho = np.sqrt(x * x + dy * dy) + 1e-9
    c, s = np.abs(x) / rho, np.abs(dy) / rho
    r = np.power(np.power(c / W, n) + np.power(s / b, n), -1.0 / n)
    d2 = (rho - r) * 0.92
    dz = np.maximum(z0 - z, z - z1)  # capped above the vertex and below the menton (negative between them)
    return np.minimum(np.maximum(d2, dz), 0) + np.sqrt(np.maximum(d2, 0) ** 2 + np.maximum(dz, 0) ** 2)


def eye_region(d, P):
    """Lids that wrap the eyeballs, the apertures, a soft brow and the faint hollows around the eye."""
    for s in (1, -1):
        a = ASYM[s]
        d = smin(d, capsule(P, (s * 0.013, -0.0862, 1.6335 + a['brow_z']), (s * 0.043, -0.0792, 1.6372 + a['brow_z']), 0.0036), 0.014)  # brow
    for s in (1, -1):
        E = eye_center(s)
        R = eye_frame(s)
        lid = sphere(P, E, EYE_R + 0.0024)
        lid = smin(lid, ellipsoid(P, E + (s * 0.0005, -0.0058, 0.0066), (0.0128, 0.0048, 0.0042)), 0.003)  # full upper lid
        d = smin(d, lid, 0.0065)
        ap = slab_almond(P, E + (s * 0.0004, 0, 0.0002), R, 0.0136, 0.0047, 0.0031, 0.04, tilt=0.0016)
        d = smax(d, -ap, 0.0008)                                                           # the palpebral opening
        d = smax(d, -sphere(P, E, EYE_R + 0.00035), 0.0005)                                # lids hug the eyeball
    return d


def nose(d, P):
    x0 = -NOSE_DEV
    d = smin(d, limb(P, (0, -0.0860, 1.6245), (x0 * 0.6, -0.0990, 1.5920), 0.0036, 0.0048, flat=(1.35, 1.0)), 0.0085)  # bridge
    d = smin(d, ellipsoid(P, (0, -0.0918, 1.6005), (0.0094, 0.0084, 0.0188)), 0.010)        # side walls
    d = smin(d, ellipsoid(P, (x0, -0.0996, 1.5838), (0.0063, 0.0050, 0.0052)), 0.0062)      # tip
    for s in (1, -1):
        d = smin(d, ellipsoid(P, (s * 0.0104 + x0 * 0.5, -0.0945, 1.5795), (0.0049, 0.0049, 0.0045)), 0.0062)  # alae
        d = ssub(d, sphere(P, (s * 0.0162, -0.0938, 1.5815), 0.0021), 0.0036)             # alar groove
    d = smin(d, capsule(P, (x0, -0.0982, 1.5762), (0, -0.0954, 1.5748), 0.0024), 0.0034)    # columella
    for s in (1, -1):
        d = ssub(d, ellipsoid(P, (s * 0.0052 + x0 * 0.5, -0.0966, 1.5728), (0.0022, 0.0035, 0.0013), rot(rz=s * 0.4)), 0.001)  # nostrils (open downward)
    return d


def mouth(d, P):
    mz = 0.5 * (ASYM[1]['mouth_z'] + ASYM[-1]['mouth_z'])
    d = ssub(d, capsule(P, (0, -0.0985, 1.5675), (0, -0.1005, 1.5595), 0.0026), 0.003)      # philtrum
    d = smin(d, ellipsoid(P, (0, -0.0962, 1.5548 + mz), (0.0226, 0.0031, 0.0039), rot(rx=-0.3)), 0.0062)  # upper vermilion
    d = smin(d, ellipsoid(P, (0, -0.0945, 1.5465 + mz), (0.0202, 0.0037, 0.0048), rot(rx=0.3)), 0.0062)   # lower vermilion
    q = P - np.array([0, -0.1012, 1.5507 + mz])
    q2 = q.copy()
    q2[:, 2] = q[:, 2] + 0.0022 * (q[:, 0] / 0.024) ** 2
    d = smax(d, -ellipsoid(q2, (0, 0, 0), (0.0240, 0.0050, 0.0004)), 0.0005)               # the line between the lips
    for s in (1, -1):
        d = ssub(d, sphere(P, (s * 0.0241, -0.0925, 1.5505 + mz), 0.0018), 0.0022)        # corners
    d = ssub(d, ellipsoid(P, (0, -0.0958, 1.5328), (0.015, 0.0038, 0.003)), 0.0062)        # mentolabial fold
    d = smin(d, ellipsoid(P, (0, -0.0890, 1.5165), (0.0190, 0.0026, 0.011)), 0.016)        # chin pad
    return d


def ear(P, s):
    a = ASYM[s]
    c = np.array([s * 0.0738, 0.0095, 1.6015 + a['ear_z']])
    t = 0.2  # the ear's long axis leans back
    A = np.array([s, 0, 0.0])
    U = np.array([0, np.sin(t), np.cos(t)])
    F = np.array([0, -np.cos(t), np.sin(t)])
    q = P - c
    o, f, h = q @ A, q @ F, q @ U
    phi = 0.34 + a['ear_rot']  # the back edge stands off the head
    o2 = o * np.cos(phi) + f * np.sin(phi)
    f2 = -o * np.sin(phi) + f * np.cos(phi)
    L = np.stack([o2, f2, h], -1)
    d = ellipsoid(L, (0.0035, 0.0005, 0.0), (0.0036, 0.016, 0.0298))                      # pinna
    pts = [np.array([0.0061, -0.0152 * np.cos(th), 0.0286 * np.sin(th)]) for th in np.radians(np.linspace(125, -72, 30))]
    for p0, p1 in zip(pts, pts[1:]):
        d = smin(d, capsule(L, p0, p1, 0.0024), 0.0008)                                    # helix rim
    d = ssub(d, ellipsoid(L, (0.0082, 0.0028, -0.0025), (0.0050, 0.0080, 0.0105)), 0.0018)  # concha
    d = ssub(d, ellipsoid(L, (0.0080, -0.0062, 0.0135), (0.0026, 0.0056, 0.0112)), 0.0014) # scapha
    d = smin(d, capsule(L, (0.0071, -0.0082, -0.0115), (0.0071, -0.0030, 0.0152), 0.0016), 0.0016)  # antihelix
    d = smin(d, ellipsoid(L, (0.0028, -0.0012, -0.0258), (0.0032, 0.0082, 0.0084)), 0.003)  # lobe
    d = smin(d, ellipsoid(L, (0.0042, 0.0110, -0.0042), (0.0028, 0.0038, 0.0043)), 0.0018)  # tragus
    d = ssub(d, sphere(L, (0.0033, 0.0076, -0.003), 0.0027), 0.0012)                       # canal
    return d


def head(P):
    d = head_loft(P)
    for s in (1, -1):
        d = smin(d, ellipsoid(P, (s * 0.0452 * ASYM[s]['cheek'], -0.0605, 1.5965), (0.017, 0.0105, 0.0105), rot(rz=s * 0.5)), 0.016)  # cheekbone
    d = eye_region(d, P)
    d = nose(d, P)
    d = mouth(d, P)
    for s in (1, -1):
        d = smin(d, ear(P, s), 0.0028)
    return d


def neck(P):
    d = limb(P, (0, 0.016, 1.552), (0, 0.004, 1.428), 0.0535, 0.0605, flat=(1.12, 1.0), up=(0, 1, 0))
    d = smin(d, ellipsoid(P, (0, -0.0405, 1.474), (0.0078, 0.007, 0.011)), 0.008)           # larynx
    for s in (1, -1):
        d = smin(d, capsule(P, (s * 0.05, 0.026, 1.556), (s * 0.016, -0.044, 1.426), 0.005), 0.02)  # sternocleidomastoid
    return d


def head_parts():
    return [
        Part('head', head, (0, -0.005, 1.61), 0.135, 0.0),
        Part('neck', neck, (0, 0.01, 1.48), 0.085, 0.024),
    ]


# ---------------------------------------------------------------------------------------------- body
def _dir(deg_down, fwd=0.0, s=1):
    a = np.radians(deg_down)
    return np.array([s * np.cos(a), fwd, -np.sin(a)])


def joints():
    """Joint positions for the A-pose the body is sculpted (and later rigged) in."""
    J = dict(pelvis=(0, 0.0, 0.955), spine1=(0, 0.012, 1.06), spine2=(0, 0.008, 1.18), chest=(0, 0.0, 1.30),
             neck=(0, 0.012, 1.445), head=(0, 0.014, 1.535), head_top=(0, 0.01, 1.72))
    for s, tag in ((1, 'L'), (-1, 'R')):
        drop = 0.003 if s > 0 else 0.0  # his left shoulder sits a little lower
        J[f'clavicle_{tag}'] = (s * 0.018, -0.028, 1.418 - drop)
        sh = np.array([s * 0.168, 0.004, 1.405 - drop])
        el = sh + 0.292 * _dir(48, -0.04, s)
        wr = el + 0.256 * _dir(51, -0.06, s)
        J[f'shoulder_{tag}'], J[f'elbow_{tag}'], J[f'wrist_{tag}'] = sh, el, wr
        J[f'hip_{tag}'] = (s * 0.088, 0.0, 0.905)
        J[f'knee_{tag}'] = (s * 0.099, -0.008, 0.49)
        J[f'ankle_{tag}'] = (s * 0.105, 0.02, 0.079)
        J[f'heel_{tag}'] = (s * 0.104, 0.064, 0.032)
        J[f'ball_{tag}'] = (s * 0.114, -0.118, 0.022)
        J[f'toe_{tag}'] = (s * 0.118, -0.172, 0.014)
    return {k: np.asarray(v, float) for k, v in J.items()}


J = joints()


def torso(P):
    d = ellipsoid(P, (0, 0.006, 1.282), (0.150, 0.102, 0.165))                              # rib cage
    d = smin(d, ellipsoid(P, (0, -0.012, 1.085), (0.128, 0.094, 0.125)), 0.05)              # abdomen
    d = smin(d, ellipsoid(P, (0, 0.004, 0.935), (0.146, 0.102, 0.098)), 0.05)               # pelvis
    d = smin(d, ellipsoid(P, (0, 0.012, 1.395), (0.128, 0.07, 0.05)), 0.04)                 # upper chest and shoulders base
    for s in (1, -1):
        drop = 0.003 if s > 0 else 0.0
        d = smin(d, ellipsoid(P, (s * 0.068, -0.078, 1.305 - drop), (0.066, 0.026, 0.046), rot(rz=s * 0.15)), 0.03)  # pectoral
        d = smin(d, ellipsoid(P, (s * 0.084, 0.088, 1.312 - drop), (0.052, 0.016, 0.072), rot(ry=s * 0.25)), 0.03)  # scapula
        d = smin(d, capsule(P, (s * 0.02, -0.058, 1.418 - drop), (s * 0.158, -0.018, 1.434 - drop), 0.0068), 0.012)  # clavicle
        d = smin(d, capsule(P, (s * 0.036, 0.03, 1.47), (s * 0.15, 0.016, 1.418 - drop), 0.024), 0.03)          # trapezius
        d = smin(d, ellipsoid(P, (s * 0.057, 0.064, 0.885), (0.066, 0.052, 0.072)), 0.03)   # gluteus
        d = smin(d, ellipsoid(P, (s * 0.118, -0.01, 1.04), (0.03, 0.055, 0.075)), 0.04)     # obliques / flank
        d = smin(d, ellipsoid(P, (s * 0.122, 0.0, 0.885), (0.03, 0.046, 0.048)), 0.035)     # hip (trochanter)
    d = smin(d, ellipsoid(P, (0, -0.07, 0.842), (0.028, 0.024, 0.033)), 0.02)                # groin
    d = ssub(d, sphere(P, (0, -0.074, 1.424), 0.011), 0.01)                                  # sternal notch
    d = ssub(d, capsule(P, (0, 0.112, 0.98), (0, 0.112, 1.40), 0.007), 0.016)                # spine groove
    d = ssub(d, capsule(P, (0, -0.104, 1.06), (0, -0.103, 1.22), 0.004), 0.012)              # linea alba
    d = ssub(d, sphere(P, (0, -0.108, 1.045), 0.004), 0.004)                                 # navel
    return d


def arm(P, s):
    tag = 'L' if s > 0 else 'R'
    sh, el, wr = J[f'shoulder_{tag}'], J[f'elbow_{tag}'], J[f'wrist_{tag}']
    up = (0, -1, 0)
    d = limb(P, sh, el, 0.049, 0.038, flat=(1.0, 1.08), up=up)                               # upper arm
    d = smin(d, ellipsoid(P, sh + (s * 0.012, 0.0, -0.012), (0.052, 0.052, 0.062), frame(el - sh, up)), 0.02)  # deltoid
    u = (el - sh) / np.linalg.norm(el - sh)
    nrm = np.array([-s * u[2], 0, s * u[0]]) * s  # perpendicular in the arm plane
    d = smin(d, ellipsoid(P, sh + 0.55 * (el - sh) + np.array([0, -0.016, 0]), (0.026, 0.07, 0.024), frame(el - sh, up)), 0.02)  # biceps
    d = smin(d, ellipsoid(P, sh + 0.45 * (el - sh) + np.array([0, 0.018, 0]), (0.026, 0.085, 0.026), frame(el - sh, up)), 0.02)  # triceps
    d = smin(d, limb(P, el, wr, 0.042, 0.027, flat=(1.22, 0.86), up=up), 0.018)                # forearm
    d = smin(d, ellipsoid(P, el + 0.28 * (wr - el) + np.array([0, -0.01, 0]), (0.03, 0.07, 0.026), frame(wr - el, up)), 0.02)  # brachioradialis
    d = smin(d, sphere(P, el + np.array([0, 0.03, 0.005]), 0.012), 0.012)                   # olecranon
    return d


def hand(P, s):
    tag = 'L' if s > 0 else 'R'
    el, wr = J[f'elbow_{tag}'], J[f'wrist_{tag}']
    a = (wr - el) / np.linalg.norm(wr - el)                                                  # along the hand
    n = np.array([-s * abs(a[2]), 0.0, -abs(a[0])]); n /= np.linalg.norm(n)                  # palm normal: down and in
    w = np.cross(a, n); w /= np.linalg.norm(w)
    if w[1] > 0:
        w = -w                                                                                # w points to the thumb side (front)
    R = np.stack([w, a, n])                                                                  # local: x thumbward, y along, z palmward
    d = limb(P, wr - a * 0.02, wr + a * 0.012, 0.024, 0.026, flat=(1.3, 0.75), up=n)        # wrist
    d = smin(d, ellipsoid(P, wr + a * 0.052 + n * 0.002, (0.041, 0.05, 0.0135), R), 0.012)  # palm
    d = smin(d, ellipsoid(P, wr + a * 0.03 + w * 0.022 + n * 0.008, (0.014, 0.024, 0.011), R), 0.01)  # thenar
    d = smin(d, ellipsoid(P, wr + a * 0.04 - w * 0.026 + n * 0.006, (0.011, 0.028, 0.009), R), 0.01)  # hypothenar
    fingers = (  # offset across, length, radius, spread, curl per joint
        (0.026, 0.076, 0.0092, 0.06, 0.16), (0.008, 0.084, 0.0094, 0.0, 0.2),
        (-0.010, 0.079, 0.0089, -0.06, 0.24), (-0.026, 0.063, 0.0078, -0.13, 0.28))
    for off, length_, r, spread, curl in fingers:
        base = wr + a * 0.098 + w * off + n * 0.002
        d = smin(d, sphere(P, base - n * 0.004, r * 1.02), 0.006)                            # knuckle
        dirv = a * np.cos(spread) + w * np.sin(spread)
        p = base
        segs = (0.45, 0.3, 0.25)
        for i, f in enumerate(segs):
            ang = curl * (i + 1)
            dv = dirv * np.cos(ang) + n * np.sin(ang)
            q = p + dv * length_ * f
            rr = r * (1 - 0.1 * i)
            d = smin(d, capsule(P, p, q, rr), 0.003)
            if i == 2:
                d = smin(d, ellipsoid(P, q - dv * 0.008 - n * rr * 0.75, (rr * 0.7, 0.0065, 0.0012), np.stack([w, dv, n])), 0.0015)  # nail
            p = q
    # thumb: from the side of the wrist, forward and down toward the palm side
    tb = wr + a * 0.022 + w * 0.024 + n * 0.006
    td = a * 0.62 + w * 0.55 + n * 0.55; td /= np.linalg.norm(td)
    p = tb
    for i, (f, r) in enumerate(((0.045, 0.0125), (0.032, 0.0105), (0.027, 0.0092))):
        dv = td * np.cos(0.12 * i) + n * np.sin(0.12 * i)
        q = p + dv * f
        d = smin(d, capsule(P, p, q, r), 0.006 if i == 0 else 0.003)
        if i == 2:
            d = smin(d, ellipsoid(P, q - dv * 0.008 - n * 0.006, (0.0068, 0.0068, 0.0012), np.stack([np.cross(dv, n), dv, n])), 0.0015)
        p = q
    return d


def leg(P, s):
    tag = 'L' if s > 0 else 'R'
    hp, kn, an = J[f'hip_{tag}'], J[f'knee_{tag}'], J[f'ankle_{tag}']
    up = (0, -1, 0)
    d = limb(P, hp + (s * 0.004, 0, 0.02), kn, 0.091, 0.051, flat=(1.0, 1.05), up=up)       # thigh
    d = smin(d, ellipsoid(P, hp + 0.45 * (kn - hp) + np.array([s * 0.006, -0.032, 0]), (0.05, 0.03, 0.15)), 0.03)  # quadriceps
    d = smin(d, ellipsoid(P, hp + 0.62 * (kn - hp) + np.array([-s * 0.03, -0.018, 0]), (0.03, 0.03, 0.09)), 0.03)  # vastus medialis
    d = smin(d, ellipsoid(P, hp + 0.42 * (kn - hp) + np.array([0, 0.03, 0]), (0.048, 0.034, 0.15)), 0.03)  # hamstrings
    d = smin(d, ellipsoid(P, kn + np.array([0, -0.038, 0.005]), (0.022, 0.012, 0.026)), 0.012)  # patella
    d = smin(d, limb(P, kn, an, 0.048, 0.027, flat=(1.0, 1.08), up=up), 0.02)                # lower leg
    d = smin(d, ellipsoid(P, kn + 0.27 * (an - kn) + np.array([-s * 0.016, 0.026, 0]), (0.03, 0.03, 0.085)), 0.02)  # gastrocnemius (medial)
    d = smin(d, ellipsoid(P, kn + 0.25 * (an - kn) + np.array([s * 0.016, 0.024, 0]), (0.026, 0.026, 0.07)), 0.02)  # gastrocnemius (lateral)
    d = smin(d, sphere(P, an + np.array([-s * 0.022, 0.002, 0.008]), 0.0115), 0.008)         # medial malleolus
    d = smin(d, sphere(P, an + np.array([s * 0.024, 0.008, -0.004]), 0.0105), 0.008)         # lateral malleolus
    return d


def foot(P, s):
    tag = 'L' if s > 0 else 'R'
    an, he, ba, to = J[f'ankle_{tag}'], J[f'heel_{tag}'], J[f'ball_{tag}'], J[f'toe_{tag}']
    d = ellipsoid(P, he + np.array([0, -0.010, 0.004]), (0.025, 0.034, 0.029))               # heel
    d = smin(d, limb(P, he + np.array([0, -0.02, 0.02]), ba + np.array([0, 0.01, 0.012]), 0.028, 0.02, flat=(1.12, 0.7), up=(0, 0, 1)), 0.022)  # arch and instep
    d = smin(d, limb(P, an + np.array([0, 0.0, -0.01]), ba + np.array([0, 0.03, 0.01]), 0.026, 0.016, flat=(1.12, 1.0), up=(0, 0, 1)), 0.022)  # top of the foot
    for i, (off, ln, r) in enumerate(((-0.019, 0.044, 0.0094), (-0.003, 0.04, 0.0074), (0.010, 0.036, 0.0068), (0.021, 0.031, 0.0063), (0.031, 0.025, 0.0058))):
        b0 = ba + np.array([s * off, 0.004, 0.003])
        tip = b0 + np.array([0, -ln, -0.005])
        d = smin(d, capsule(P, b0, tip, r), 0.005)                                            # toes
    return d


def body_parts():
    parts = [Part('torso', torso, (0, 0, 1.15), 0.40, 0.0)]
    for s, tag in ((1, 'L'), (-1, 'R')):
        sh, wr = J[f'shoulder_{tag}'], J[f'wrist_{tag}']
        parts.append(Part(f'arm_{tag}', lambda P, s=s: arm(P, s), (sh + wr) / 2, 0.33, 0.028))
        parts.append(Part(f'hand_{tag}', lambda P, s=s: hand(P, s), wr + (wr - J[f'elbow_{tag}']) * 0.4, 0.15, 0.012))
        parts.append(Part(f'leg_{tag}', lambda P, s=s: leg(P, s), (J[f'hip_{tag}'] + J[f'ankle_{tag}']) / 2, 0.5, 0.035))
        parts.append(Part(f'foot_{tag}', lambda P, s=s: foot(P, s), J[f'ball_{tag}'] * 0.5 + J[f'heel_{tag}'] * 0.5, 0.17, 0.018))
    parts.append(Part('neck', neck, (0, 0.012, 1.505), 0.125, 0.03))
    parts.append(Part('head', head, (0, -0.005, 1.61), 0.155, 0.02))
    return parts


def hand_frame(s):
    """Hand axes at the wrist: w toward the thumb (front), a along the hand, n out of the palm (down and in)."""
    tag = 'L' if s > 0 else 'R'
    el, wr = J[f'elbow_{tag}'], J[f'wrist_{tag}']
    a = (wr - el) / np.linalg.norm(wr - el)
    n = np.array([-s * abs(a[2]), 0.0, -abs(a[0])]); n /= np.linalg.norm(n)
    w = np.cross(a, n); w /= np.linalg.norm(w)
    if w[1] > 0:
        w = -w
    return wr, a, n, w


def finger_chains(s):
    """Joint chains (base, ..., tip) for thumb, index, middle, ring, pinky, as sculpted in hand()."""
    wr, a, n, w = hand_frame(s)
    out = {}
    tb = wr + a * 0.022 + w * 0.024 + n * 0.006
    td = a * 0.62 + w * 0.55 + n * 0.55; td /= np.linalg.norm(td)
    p, ch = tb, [tb]
    for i, f in enumerate((0.045, 0.032, 0.027)):
        dv = td * np.cos(0.12 * i) + n * np.sin(0.12 * i)
        p = p + dv * f
        ch.append(p)
    out['thumb'] = ch
    for name, (off, length_, r, spread, curl) in zip(('index', 'middle', 'ring', 'pinky'), (
            (0.026, 0.076, 0.0092, 0.06, 0.16), (0.008, 0.084, 0.0094, 0.0, 0.2),
            (-0.010, 0.079, 0.0089, -0.06, 0.24), (-0.026, 0.063, 0.0078, -0.13, 0.28))):
        base = wr + a * 0.098 + w * off + n * 0.002
        dirv = a * np.cos(spread) + w * np.sin(spread)
        p, ch = base, [base]
        for i, f in enumerate((0.45, 0.3, 0.25)):
            ang = curl * (i + 1)
            dv = dirv * np.cos(ang) + n * np.sin(ang)
            p = p + dv * length_ * f
            ch.append(p)
        out[name] = ch
    return out
