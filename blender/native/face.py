"""
The head, rebuilt as soft tissue rather than parts.

1. A cranium-and-face mass lofted from measured cross-sections (young East Asian male; vertical thirds
   trichion-nasion ~60 mm, nasion-subnasale ~50 mm, subnasale-menton ~70 mm).
2. Every facial feature is *relief* on that surface: a smooth function h(x, z) of how far the skin stands forward
   (brow ridge, orbits, malar fullness, the nasal dorsum as a profile with its own cross-section, the tip lobule,
   alae and their grooves, philtrum and columns, the vermilion with its border and closure line, corners,
   mentolabial fold, the soft chin). Sums of smooth terms: curvature is continuous everywhere, nothing is stuck on.
3. Around each eye the skin follows the eyeball: the lids are the eyeball's surface plus lid thickness, the
   aperture recedes behind the eye, with canthi, a caruncle, an epicanthic fold and a low lid crease.
4. Only what a front relief cannot express is a distance-field cut: the nostril openings; the ears are their own form.
Units metres, Z up, facing -Y, +X his left.
"""
import numpy as np

from sdf import capsule, ellipsoid, limb, rot, smax, smin, sphere, ssub
from persona import P as PZ, jitter


EYE_R = 0.0121
ASYM = {1: dict(eye_z=0.0005, eye_x=0.0003, brow=0.0007, malar=1.04, jaw=1.0, ear_z=-0.001, ear_rot=0.03, mouth=0.0003),
        -1: dict(eye_z=0.0, eye_x=0.0, brow=0.0, malar=1.0, jaw=1.02, ear_z=0.0, ear_rot=0.0, mouth=0.0)}
NOSE_DEV = 0.0005
if PZ['seed']:                                   # a crowd member: his own small asymmetries
    for _s in (1, -1):
        ASYM[_s] = dict(eye_z=jitter(0.0005), eye_x=jitter(0.0004), brow=jitter(0.0007), malar=1 + jitter(0.04),
                        jaw=1 + jitter(0.025), ear_z=jitter(0.0012), ear_rot=jitter(0.03), mouth=jitter(0.0003))
    NOSE_DEV = jitter(0.0006)


def eye_center(s):
    a = ASYM[s]
    x, z = s * (0.0318 + PZ['eye_sp'] + a['eye_x']), 1.6085 + a['eye_z']
    # Fit the globe to the current orbital support plane. A fixed Y inherited
    # from a different skull left the anterior pole buried several millimetres
    # behind the face, forcing socket-like cuts rather than wrapped eyelids.
    p = np.array([[x, -0.1, z]])
    _, front, _ = loft(p)
    support = front - brows_and_cheeks(p[:, 0], p[:, 2]) - nose(p[:, 0], p[:, 2]) - lips(p[:, 0], p[:, 2])
    y = float(support[0]) + EYE_R - 0.0020
    return np.array([x, y, z])


# ------------------------------------------------------------------ interpolation
def pchip_table(xs, ys):
    xs = np.asarray(xs, float)
    ys = np.asarray(ys, float)
    if ys.ndim == 1:
        ys = ys[:, None]
    h = np.diff(xs)[:, None]
    dl = np.diff(ys, axis=0) / h
    m = np.zeros_like(ys)
    for i in range(1, len(xs) - 1):
        a, b = dl[i - 1], dl[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        ok = (a * b) > 0
        m[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)), 0)
    m[0], m[-1] = dl[0], dl[-1]
    return xs, ys, m


def pchip(tab, x):
    xs, ys, m = tab
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    h = (xs[i + 1] - xs[i])[:, None]
    t = ((x - xs[i])[:, None]) / h
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h * m[i]
            + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h * m[i + 1])


def fair_sections(xs, ys, length=0.008):
    """Fit hand-set sections with a physical curvature penalty, not exact ripples.

    Minimise integral((fit - data)^2 + length^4 * fit_second_derivative^2).
    Nonuniform-height quadrature keeps the dense crown samples from dominating.
    End sections stay fixed; the operation changes broad form, never skin detail.
    """
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h = np.diff(xs)
    weights = np.r_[h[0] / 2, (h[:-1] + h[1:]) / 2, h[-1] / 2]
    D = np.zeros((len(xs) - 2, len(xs)))
    for j in range(len(xs) - 2):
        step = (h[j] + h[j + 1]) / 2
        D[j, j:j + 3] = (1 / h[j] / step,
                          -(1 / h[j] + 1 / h[j + 1]) / step,
                          1 / h[j + 1] / step)
    system = np.diag(weights) + length ** 4 * D.T @ (weights[1:-1, None] * D)
    rhs = weights[:, None] * ys
    fitted = ys.copy()
    fixed = np.array([0, len(xs) - 1])
    rhs_inner = rhs[1:-1] - system[1:-1, fixed] @ ys[fixed]
    fitted[1:-1] = np.linalg.solve(system[1:-1, 1:-1], rhs_inner)
    return fitted


def spline_table(xs, ys):
    """C2 natural cubic loft: continuous curvature across unevenly spaced sections.

    PCHIP remains appropriate for small features with strict extrema, but its
    second-derivative jumps make horizontal highlight bands on the broad skull.
    """
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h = np.diff(xs)
    mat = np.zeros((len(xs), len(xs)))
    rhs = np.zeros_like(ys)
    mat[0, 0] = mat[-1, -1] = 1
    for i in range(1, len(xs) - 1):
        mat[i, i - 1:i + 2] = (h[i - 1], 2 * (h[i - 1] + h[i]), h[i])
        rhs[i] = 6 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
    return xs, ys, np.linalg.solve(mat, rhs)


def spline(tab, x):
    xs, ys, second = tab
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    h = (xs[i + 1] - xs[i])[:, None]
    a = (xs[i + 1] - x)[:, None] / h
    b = (x - xs[i])[:, None] / h
    return (a * ys[i] + b * ys[i + 1]
            + ((a ** 3 - a) * second[i] + (b ** 3 - b) * second[i + 1]) * h ** 2 / 6)


def ss(x, e0, e1):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def g2(x, z, cx, cz, sx, sz):
    return np.exp(-((x - cx) / sx) ** 2 - ((z - cz) / sz) ** 2)


# ------------------------------------------------------------------ the mass: measured loft
# z, y_front (midline soft tissue, without nose/lips), y_back, y_widest, half-width, front squareness, back squareness
_vault = [[z, 0.0065 - 0.0905 * f, 0.0065 + 0.0935 * f, 0.0065, 0.0758 * f, 2.2, 2.15]
          for z, f in ((z, np.sqrt(max(1 - ((z - 1.651) / 0.0694) ** 2, 0.0025))) for z in
                       (1.7203, 1.7195, 1.718, 1.715, 1.710, 1.703, 1.694, 1.683, 1.671))]
LEVELS = np.array(_vault + [
    [1.660, -0.0838, 0.0975,  0.006,  0.0752, 2.3,  2.15],
    [1.645, -0.0888, 0.0995,  0.006,  0.0756, 2.45, 2.12],
    [1.632, -0.0892, 0.0995,  0.005,  0.0761, 2.55, 2.1],
    [1.620, -0.0872, 0.0988,  0.0045, 0.0764, 2.65, 2.1],
    [1.606, -0.0850, 0.0972,  0.004,  0.0745, 2.7,  2.1],
    [1.592, -0.0874, 0.0960,  0.002,  0.0712, 2.75, 2.1],
    [1.578, -0.0932, 0.0935,  0.000,  0.0664, 2.55, 2.1],
    [1.566, -0.0966, 0.0890, -0.002,  0.0618, 2.3,  2.1],
    [1.554, -0.0972, 0.0735, -0.004,  0.0568, 2.15, 2.1],
    [1.543, -0.0950, 0.0655, -0.006,  0.0518, 2.1,  2.1],
    [1.532, -0.0928, 0.0560, -0.009,  0.0466, 2.15, 2.05],
    [1.521, -0.0930, 0.0380, -0.014,  0.0405, 2.25, 2.0],
    [1.512, -0.0890, 0.0150, -0.022,  0.0338, 2.25, 2.0],
    [1.5065, -0.0805, -0.008, -0.032, 0.0250, 2.2,  2.0],
    [1.5035, -0.0700, -0.030, -0.045, 0.0175, 2.1,  2.0],
])[::-1]


def _persona_levels(L):
    """Widen or narrow the face by region and bring the lower face forward, per persona (identity for Chen)."""
    L = L.copy(); z = L[:, 0]
    def band(z, a, b, c, d):
        return np.clip((z - a) / (b - a), 0, 1) * np.clip((d - z) / (d - c), 0, 1)
    face = np.clip((1.690 - z) / 0.040, 0, 1)                      # the face rows; the vault changes less
    w = 1 + (PZ['face_w'] - 1) * (0.5 + 0.5 * face)
    w *= 1 + (PZ['cheek_w'] - 1) * band(z, 1.560, 1.585, 1.615, 1.640)
    w *= 1 + (PZ['jaw_w'] - 1) * band(z, 1.505, 1.525, 1.550, 1.575)
    L[:, 4] *= w
    lower = np.clip((1.585 - z) / 0.050, 0, 1)
    L[:, 1] -= PZ['lower_fwd'] * lower
    return L


LEVELS = _persona_levels(LEVELS)
_FAIRED = LEVELS[:, 1:].copy()
_FACE_SECTIONS = (LEVELS[:, 0] >= 1.532) & (LEVELS[:, 0] <= 1.671)
_FAIRED[_FACE_SECTIONS] = fair_sections(LEVELS[_FACE_SECTIONS, 0], LEVELS[_FACE_SECTIONS, 1:], length=0.012)
_LOFT = spline_table(LEVELS[:, 0], _FAIRED)
Z0, Z1 = LEVELS[0, 0], LEVELS[-1, 0]


def loft(P):
    """Distance to the lofted mass, and per-point parameters for the front surface."""
    z = P[:, 2]
    zc = np.clip(z, Z0, Z1)
    yf, yb, ym, W, nf, nb = spline(_LOFT, zc).T
    W = np.maximum(W, 1e-4)
    x, dy = P[:, 0], P[:, 1] - ym
    front = dy < 0
    b = np.maximum(np.where(front, ym - yf, yb - ym), 1e-4)
    n = np.where(front, nf, nb)
    rho = np.sqrt(x * x + dy * dy) + 1e-9
    r = np.power(np.power(np.abs(x) / rho / W, n) + np.power(np.abs(dy) / rho / b, n), -1.0 / n)
    d2 = (rho - r) * 0.92
    dz = np.maximum(Z0 - z, z - Z1)
    d = np.minimum(np.maximum(d2, dz), 0) + np.sqrt(np.maximum(d2, 0) ** 2 + np.maximum(dz, 0) ** 2)
    # the loft's own front surface y at this (x, z)
    bf = np.maximum(ym - yf, 1e-4)
    u = np.clip(np.abs(x) / W, 0, 0.999)
    y_front = ym - bf * np.power(1 - np.power(u, nf), 1.0 / nf)
    facing = np.clip(-dy / rho, 0, 1)
    return d, y_front, facing


# ------------------------------------------------------------------ facial relief h(x, z): metres forward of the mass
_NOSE_H = pchip_table([1.5745, 1.5752, 1.5762, 1.5780, 1.5805, 1.5838, 1.5875, 1.594, 1.603, 1.614, 1.6245, 1.6295],
                      list(np.array([0.0, 0.0030, 0.0074, 0.0116, 0.0148, 0.0158, 0.0146, 0.0120, 0.0090, 0.0058, 0.0022, 0.0]) * PZ['nose_proj']
                           + PZ['nose_root'] * np.array([0, 0, 0, 0, 0, 0.1, 0.25, 0.5, 0.8, 1.0, 0.75, 0.0])))
_NOSE_W = pchip_table([1.5745, 1.578, 1.5838, 1.586, 1.592, 1.600, 1.612, 1.6245, 1.6295],
                      list(np.array([0.0072, 0.0080, 0.0082, 0.0074, 0.0062, 0.0053, 0.0049, 0.0058, 0.0074]) * PZ['nose_w']))
_AL = 0.0097 * PZ['nose_w']                       # alae: half the nose width


def nose(x, z):
    xn = x + NOSE_DEV * ss(z, 1.62, 1.59)          # the tip sits a hair to his right
    H = pchip(_NOSE_H, z)[:, 0] * (z > 1.5745) * (z < 1.6295)
    Wn = pchip(_NOSE_W, z)[:, 0]
    u = np.abs(xn) / Wn
    h = H * np.exp(-1.3 * np.power(u, 2.4))                       # dorsum: flat-topped, steep-sided
    for s in (1, -1):
        h += 0.0006 * g2(xn, z, s * 0.0028, 1.5836, 0.0045, 0.0040)  # tip domes
        h += 0.0046 * PZ['nose_proj'] ** 0.5 * g2(xn, z, s * _AL, 1.5778, 0.0046, 0.0041)  # alae
        # alar-facial groove: a crescent around the outer and upper side of each ala
        rx, rz = (xn - s * _AL) / 0.0058, (z - 1.5776) / 0.0053
        rr = np.sqrt(rx * rx + rz * rz)
        side = ss(s * rx + 0.3 * rz, -0.2, 0.6)
        h -= 0.0011 * np.exp(-((rr - 1.0) / 0.26) ** 2) * side
        h -= 0.0004 * g2(xn, z, s * 0.0064, 1.5805, 0.0022, 0.0024)   # soft triangle between tip and ala
    return h


def lips(x, z):
    mz = 0.5 * (ASYM[1]['mouth'] + ASYM[-1]['mouth'])
    ax = np.abs(x)
    w = 0.0236 * PZ['lip_w']
    zc = 1.5540 + mz + 0.0005 * (ax / w) ** 2                                      # closure line, the corners turned up a little
    zb = 1.5582 + mz + 0.0005 * np.exp(-((ax - 0.0046) / 0.0028) ** 2) - 0.0045 * ss(ax, 0.006, w) ** 1.3  # cupid's bow
    zl = 1.5462 + mz + (zc - (1.5462 + mz)) * ss(ax, 0.004, w) ** 1.6             # lower vermilion border
    env_u = np.clip(1 - (ax / w) ** 2, 0, 1) ** 0.85
    env_l = np.clip(1 - (ax / (w * 0.98)) ** 2, 0, 1) ** 0.7
    h = 0.0026 * np.exp(-((z - 1.5615) / 0.0068) ** 2) * np.clip(1 - (ax / 0.032) ** 2, 0, 1)  # upper lip mass
    # philtrum: a shallow groove between two columns, from the columella base down to the bow
    band = ss(z, zb + 0.0006, zb + 0.0024) * (1 - ss(z, 1.5715, 1.5742))
    h -= 0.0003 * np.exp(-(x / 0.0032) ** 2) * band
    for s in (1, -1):
        cx = s * (0.0040 + 0.0011 * np.clip((1.5735 - z) / 0.015, 0, 1))
        h += 0.00014 * np.exp(-((x - cx) / 0.0019) ** 2) * band
    # vermilion: upper and lower lips, a crisp border with a faint white roll above it
    tu = np.clip((z - zc) / np.maximum(zb - zc, 1e-4), 0, 1)
    h += 0.0018 * PZ['lip_full'] * env_u * np.maximum(np.sin(np.pi * tu), 0) ** 1.25 * (z > zc) * (z < zb)
    h += 0.00025 * np.exp(-((z - zb - 0.0003) / 0.0006) ** 2) * env_u
    tl = np.clip((z - zl) / np.maximum(zc - zl, 1e-4), 0, 1)
    h += 0.0024 * PZ['lip_full'] * env_l * np.maximum(np.sin(np.pi * tl), 0) ** 1.15 * (z > zl) * (z < zc)
    # the lips meet in a fine line that deepens into the corners
    h -= 0.0010 * np.exp(-((z - zc) / 0.0004) ** 2) * (1 - ss(ax, w - 0.001, w + 0.002))
    for s in (1, -1):
        h -= 0.0015 * g2(x, z, s * 0.0238, 1.5545 + mz, 0.0019, 0.0015)  # commissures
        h += 0.0009 * g2(x, z, s * 0.0292, 1.5545, 0.0052, 0.0062)                 # modiolus
    h -= 0.0021 * np.exp(-((z - 1.5352) / 0.0033) ** 2) * np.clip(1 - (ax / 0.021) ** 2, 0, 1) ** 0.8  # mentolabial fold
    h += 0.0036 * PZ['chin'] * g2(x, z, 0, 1.5185, 0.0118, 0.0098)                    # chin, narrower
    h += PZ['chin_fwd'] * g2(x, z, 0, 1.516, 0.016, 0.014)
    return h


def brows_and_cheeks(x, z):
    ax = np.abs(x)
    h = np.zeros_like(x)
    for s in (1, -1):
        a = ASYM[s]
        side = ss(s * x, -0.0015, 0.0015)
        # Two curved supraorbital forms, rather than a constant-height shelf
        # running across the forehead. The upper transition spreads into the
        # frontal plane; the shorter lower transition belongs to the orbit.
        zb = 1.6270 + a['brow'] + 0.0030 * np.exp(-((ax - 0.030) / 0.022) ** 2)
        spread = 0.0060 + 0.0040 * ss(z - zb, -0.002, 0.004)
        h += side * 0.0017 * PZ['brow'] * np.exp(-((ax - 0.028) / 0.020) ** 2 - ((z - zb) / spread) ** 2)
        h += side * 0.0016 * PZ['malar'] * a['malar'] * g2(x, z, s * 0.0405, 1.5890, 0.0150, 0.0120)  # malar fullness (lean)
        h += side * 0.0018 * g2(x, z, s * 0.0560, 1.5965, 0.0095, 0.0072)              # zygoma, defined
        h += side * 0.0003 * g2(x, z, s * 0.047, 1.556, 0.012, 0.016)                 # lower cheek
        h += side * 0.0004 * g2(x, z, s * 0.054, 1.540, 0.010, 0.016)                 # masseter, soft
        h -= side * 0.0007 * g2(x, z, s * 0.030, 1.6205, 0.012, 0.004)                 # upper lid sulcus, faint
        # tear trough, faint
        t = np.clip((x * s - 0.017) / 0.02, 0, 1)
        h -= side * 0.0007 * np.exp(-((z - (1.5975 - 0.006 * t)) / 0.0028) ** 2) * ss(ax, 0.015, 0.019) * (1 - ss(ax, 0.036, 0.042))
    h += 0.0008 * g2(x, z, 0, 1.6355, 0.0085, 0.006)                                   # glabella
    for s in (1, -1):
        side = ss(s * x, -0.0015, 0.0015)
        h += side * 0.0012 * g2(x, z, s * 0.028, 1.672, 0.018, 0.016)                   # frontal eminence
        h -= side * 0.0016 * g2(x, z, s * 0.066, 1.640, 0.009, 0.016)                   # temporal hollow
        h -= side * 0.0010 * g2(x, z, s * 0.049, 1.570, 0.010, 0.012)                   # hollow below the cheekbone, soft
        h += side * 0.0005 * g2(x, z, s * 0.050, 1.528, 0.009, 0.008)                   # jaw angle, soft
        h += side * 0.0007 * g2(x, z, s * 0.016, 1.567, 0.007, 0.006)                   # fullness beside the philtrum
    if PZ['age_lines']:
        a = PZ['age_lines']
        for s_ in (1, -1):
            side = ss(s_ * x, -0.0015, 0.0015)
            # nasolabial fold: a groove from beside the ala down and out to past the mouth corner, the cheek
            # full above it
            p0, p1 = np.array([s_ * 0.0125, 1.5790]), np.array([s_ * 0.0290, 1.5440])
            d = np.array([p1[0] - p0[0], p1[1] - p0[1]]); L2 = d @ d
            t_ = np.clip(((x - p0[0]) * d[0] + (z - p0[1]) * d[1]) / L2, 0, 1)
            dist = np.hypot(x - (p0[0] + t_ * d[0]), z - (p0[1] + t_ * d[1]))
            h -= side * a * 0.0012 * np.exp(-(dist / 0.0022) ** 2)
            h += side * a * 0.0010 * np.exp(-((dist - 0.006) / 0.004) ** 2) * (s_ * (x - (p0[0] + t_ * d[0])) > 0)
            h += side * a * 0.0012 * g2(x, z, s_ * 0.044, 1.526, 0.009, 0.008)          # jowl
            h += side * a * 0.0007 * g2(x, z, s_ * 0.034, 1.594, 0.010, 0.0035)         # under-eye bag
            h -= side * a * 0.0005 * g2(x, z, s_ * 0.036, 1.5875, 0.012, 0.0018)        # and the line below it
    return h


# ------------------------------------------------------------------ the eyes: lids wrap the eyeball
APERTURE = dict(w=0.0136 * PZ['eye_w'], up=0.0042 * PZ['eye_open'], lo=0.0028 * PZ['eye_open'], tilt=0.0012 if PZ['lid_crease'] == 0 else 0.0004)


def eye_surface(x, z, s):
    """Target front-surface y around one eye, and its blend weight."""
    E = eye_center(s)
    R = EYE_R
    u = s * (x - E[0])                   # lateral +
    v = z - E[2]
    rho2 = u * u + v * v
    rho2c = np.minimum(rho2, (0.985 * R) ** 2)
    y_eye = E[1] - np.sqrt(R * R - rho2c)
    w, up, lo, tilt = APERTURE['w'], APERTURE['up'], APERTURE['lo'], APERTURE['tilt']
    q = np.clip(u / w, -1, 1)
    base = np.clip(1 - q * q, 0, 1)
    medial = ss(-q, 0.45, 0.98)                                     # epicanthic fold: the upper lid comes down medially
    vu = tilt * q + up * base ** 0.7 * (1 - 0.5 * medial)
    vl = tilt * q - lo * base
    ka = 0.0004                                                     # smooth min: no facets at the canthi
    lat = (w - np.abs(u)) * 0.5                                     # the aperture ends at the canthi
    m = -ka * np.log(np.exp(-(vu - v) / ka) + np.exp(-(v - vl) / ka) + np.exp(-lat / ka))  # > 0 inside the aperture
    mo = np.maximum(-m, 0)
    upper = ss(v - (vu + vl) * 0.5, -0.0010, 0.0010)
    # lid thickness grows monotonically from the margin, so the upper lid is one smooth full surface up to the
    # brow (a single lid, no crease, no puffy band); the lower lid is thinner
    # The lower lid is a thin lamella; making it thicken like the upper lid
    # pushes out a half-moon pad once the globe is properly registered.
    lower_t = 0.00065 + 0.0004 * ss(mo, 0.0, 0.0040)
    upper_t = 0.00090 + 0.0010 * ss(mo, 0.0, 0.0065)
    t = lower_t * (1 - upper) + upper_t * upper
    t = t + upper * 0.00015 * ss(mo, 0.0, 0.0012) * (1 - ss(mo, 0.0012, 0.003))   # the lash line, a little proud
    y_lid = y_eye - t
    if PZ['lid_crease']:
        # an upper-lid crease (a "double" lid): a soft fold some 6-8 mm above the lash line, across the lid
        crease = PZ['lid_crease'] * np.exp(-((v - (vu + 0.0055)) / 0.0011) ** 2) * base ** 0.6 * (v > vu)
        y_lid = y_lid + crease
    y_in = y_eye + 0.0008
    re = np.sqrt((u / (w + 0.0015)) ** 2 + ((v - 0.0005) / 0.0112) ** 2)
    near = ss(re, 1.0, 0.45)                                          # follow the eye only over the eye itself                                          # lids hug the eye near the aperture, fading out in an ellipse
    # caruncle: a little pink mound inside the medial corner
    y_in = y_in - 0.0016 * np.exp(-((q + 0.9) / 0.07) ** 2 - (v / 0.0011) ** 2)
    k = ss(m, -0.00035, 0.00025)                                     # the rounded lid margin
    # Close the canthi before the opening leaves the actual eyeball silhouette.
    # Only constrain the cut, not the outer orbital blend; constraining both
    # previously carved deep creases around the corners.
    projected_margin = (R * R - rho2) / (2 * R)
    k *= ss(projected_margin, -0.0001, 0.0007)
    y_t = y_lid * (1 - k) + y_in * k
    return y_t, near, k


def eye_blend(Y, x, z, s):
    yt, near, k = eye_surface(x, z, s)
    # inside the aperture the eye always wins; on the lids the eye-following surface fades into the face
    w = np.maximum(near, k)
    # The globe determines the lid margin, not a recessed spherical socket
    # extending across the whole orbital patch. Outside the fissure, blend
    # against the existing brow/cheek support envelope instead of pulling
    # that tissue backwards toward the eyeball's equator.
    delta = yt - Y
    forward = 0.5 * (delta - np.sqrt(delta * delta + 0.0006 ** 2))
    return Y + w * ((1 - k) * forward + k * delta)


def face_target(x, z, y_front):
    """Front-surface y of the face: the mass, minus relief, with the eye regions laid over it."""
    h = brows_and_cheeks(x, z) + nose(x, z) + lips(x, z)
    Y = y_front - h
    for s in (1, -1):
        Y = eye_blend(Y, x, z, s)
    return Y


# ------------------------------------------------------------------ ears and neck (forms of their own)
def ear(P, s):
    a = ASYM[s]
    c = np.array([s * 0.0738, 0.0105, 1.6025 + a['ear_z']])
    t = 0.2
    A = np.array([s, 0, 0.0])
    U = np.array([0, np.sin(t), np.cos(t)])
    F = np.array([0, -np.cos(t), np.sin(t)])
    q = P - c
    o, f, h = q @ A, q @ F, q @ U
    phi = 0.32 + a['ear_rot']
    o2 = o * np.cos(phi) + f * np.sin(phi)
    f2 = -o * np.sin(phi) + f * np.cos(phi)
    L = np.stack([o2, f2, h], -1)
    d = ellipsoid(L, (0.0034, 0.0005, 0.0), (0.0034, 0.0158, 0.0296))
    pts = [np.array([0.0060, -0.0151 * np.cos(th), 0.0284 * np.sin(th)]) for th in np.radians(np.linspace(125, -72, 48))]
    for p0, p1 in zip(pts, pts[1:]):
        d = smin(d, capsule(L, p0, p1, 0.0023), 0.0024)
    d = ssub(d, ellipsoid(L, (0.0080, 0.0028, -0.0025), (0.0048, 0.0078, 0.0103)), 0.002)    # concha
    d = ssub(d, ellipsoid(L, (0.0078, -0.0062, 0.0135), (0.0025, 0.0054, 0.0110)), 0.0015)   # scapha
    d = smin(d, capsule(L, (0.0069, -0.0080, -0.0112), (0.0069, -0.0030, 0.0150), 0.0015), 0.0018)  # antihelix
    d = smin(d, capsule(L, (0.0069, -0.0030, 0.0150), (0.0066, 0.0045, 0.0185), 0.0012), 0.0018)    # superior crus
    d = smin(d, ellipsoid(L, (0.0028, -0.0012, -0.0258), (0.0035, 0.0084, 0.0088)), 0.0035)   # lobe
    d = smin(d, ellipsoid(L, (0.0041, 0.0108, -0.0042), (0.0027, 0.0037, 0.0042)), 0.0018)   # tragus
    d = smin(d, ellipsoid(L, (0.0055, -0.0085, -0.0185), (0.0022, 0.003, 0.003)), 0.0015)    # antitragus
    d = ssub(d, sphere(L, (0.0032, 0.0075, -0.003), 0.0026), 0.0012)                        # canal
    return d


def neck(P):
    # a neck narrower than the jaw (about 11 cm across), so the jaw line reads from the front and side
    d = limb(P, (0, 0.018, 1.552), (0, 0.004, 1.428), 0.0465, 0.0560, flat=(1.04, 1.0), up=(0, 1, 0))
    d = smin(d, ellipsoid(P, (0, -0.0395, 1.478), (0.0072, 0.0062, 0.0105)), 0.009)          # larynx
    for s in (1, -1):
        d = smin(d, capsule(P, (s * 0.05, 0.026, 1.556), (s * 0.016, -0.044, 1.426), 0.005), 0.02)
    return d


def head(P):
    d, y_front, facing = loft(P)
    x, z = P[:, 0], P[:, 2]
    Y = face_target(x, z, y_front)
    # move the front surface from the mass to the face: shift the distance by how far the surface moved forward,
    # where the surface faces forward (the relief fades out round the sides on its own)
    d = d - (y_front - Y) * 0.92 * facing ** 0.5 * (P[:, 1] < 0.02)
    d = smin(d, ellipsoid(P, (0, 0.0065, 1.651), (0.0756, 0.0912, 0.0692)), 0.004)        # the vault, smooth to the crown
    # the lower border of the mandible: a plane from the menton (under the chin) rising back to the gonion
    # (the jaw angle, below and in front of the ear lobe). Everything under it is trimmed away in front of
    # the ear, so the face ends at a jaw line and the neck, joined with a small fillet, makes the
    # cervicomental angle; before, the loft hung a pouch of mass under the chin.
    M = np.array([0.0, -0.090, 1.502]); G_Y, G_Z = 0.000, 1.537
    n = np.array([0.0, -(G_Z - M[2]), G_Y - M[1]]); n /= np.linalg.norm(n)
    # the underside is not one flat plane: it rises toward the sides (the hollow under the jaw, inside
    # the mandible) and stays lowest under the chin
    above = (P - M) @ n - 2.2 * P[:, 0] ** 2
    front = 1 - ss(P[:, 1], 0.018, 0.052)                    # in front of the mastoid: the nape keeps its mass
    d = d + front * (smax(d, -above, 0.010) - d)             # fade the trim itself, not its plane (no nick)
    # the jaw angle: a little bony bulk at the gonion so the back of the jaw line turns up into the ramus
    for s in (1, -1):
        d = smin(d, ellipsoid(P, (s * 0.0425, -0.004, 1.5400), (0.0060, 0.0110, 0.0090)), 0.008)   # inside the outline
    # the underside of the occiput: behind the ear the skull ends on a shallow line from the back of the
    # neck up to the occipital bulge, so the head overhangs the nape
    A = np.array([0.0, 0.064, 1.548]); B_ = np.array([0.0, 0.104, 1.582])   # occiput fuller low down (LEVELS), cut under
    t = (B_ - A) / np.linalg.norm(B_ - A); nb = np.array([0.0, t[2], -t[1]])       # points down and back
    below = (P - A) @ nb
    behind = ss(P[:, 1], 0.030, 0.060)
    d = d + behind * (smax(d, below, 0.010) - d)
    # nostrils open downward under the alae
    for s in (1, -1):
        d = ssub(d, ellipsoid(P, (s * 0.0052 - NOSE_DEV, -0.0992, 1.5760), (0.0022, 0.0040, 0.0013), rot(rz=s * 0.38)), 0.0009)
    for s in (1, -1):
        d = smin(d, ear(P, s), 0.0028)
    return d
