"""
Signed-distance modelling in numpy, for sculpting a human from anatomical forms (no templates, no add-ons).

Every primitive takes P: (N, 3) float array of points and returns (N,) signed distances (negative inside).
Forms are blended with polynomial smooth min/max, so skin flows continuously from one form into the next,
and the result is sampled sparsely (near the surface only) into an OpenVDB level set that Blender meshes
with its native Volume to Mesh.
"""
import numpy as np


def length(v):
    return np.sqrt(np.einsum('...i,...i->...', v, v))


def normalize(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame(axis, up=(0, 0, 1)):
    """Rotation (rows = local x, y, z) whose local y runs along `axis`."""
    y = normalize(axis)
    u = np.asarray(up, float)
    if abs(np.dot(u, y)) > 0.95:
        u = np.array([1.0, 0, 0])
    x = normalize(np.cross(y, u))
    z = np.cross(x, y)
    return np.stack([x, y, z])


def rot(rx=0.0, ry=0.0, rz=0.0):
    """World->local rotation from Euler angles (radians), applied as R @ v."""
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return (Rz @ Ry @ Rx).T


# ------------------------------------------------------------------ primitives
def sphere(P, c, r):
    return length(P - np.asarray(c)) - r


def ellipsoid(P, c, r, R=None):
    """Approximate ellipsoid distance (iq), exact on the surface; R rotates world into the local frame."""
    q = P - np.asarray(c)
    if R is not None:
        q = q @ np.asarray(R).T
    r = np.asarray(r, float)
    k0 = length(q / r)
    k1 = length(q / (r * r))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-12)


def capsule(P, a, b, r):
    a, b = np.asarray(a, float), np.asarray(b, float)
    pa, ba = P - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0.0, 1.0)
    return length(pa - h[:, None] * ba) - r


def round_cone(P, a, b, r1, r2):
    """Capsule whose radius tapers from r1 at a to r2 at b (iq's exact round cone)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ba = b - a
    l2 = ba @ ba
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = P - a
    y = pa @ ba
    z = y - l2
    xv = pa * l2 - y[:, None] * ba
    x2 = np.einsum('ij,ij->i', xv, xv)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    out = np.empty(len(P))
    m1 = np.sign(z) * a2 * z2 > k
    m2 = (~m1) & (np.sign(y) * a2 * y2 < k)
    m3 = ~(m1 | m2)
    out[m1] = np.sqrt(x2[m1] + z2[m1]) * il2 - r2
    out[m2] = np.sqrt(x2[m2] + y2[m2]) * il2 - r1
    out[m3] = (np.sqrt(x2[m3] * a2 * il2) + y[m3] * rr) * il2 - r1
    return out


def limb(P, a, b, r1, r2, flat=(1.0, 1.0), up=(0, 0, 1)):
    """Tapered limb with an elliptic cross-section: a round cone in a frame squashed across the bone.
    flat = (sx, sz): relative widths across (local x) and front-back (local z)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    R = frame(b - a, up)
    q = (P - a) @ R.T
    s = np.array([flat[0], 1.0, flat[1]])
    d = round_cone(q / s, np.zeros(3), np.array([0, np.linalg.norm(b - a), 0]), r1, r2)
    return d * min(flat)


def slab_almond(P, c, R, half_w, up_h, lo_h, depth, tilt=0.0):
    """An almond (eye aperture) in the local xz plane, extruded along local -y from c by `depth`.
    Upper curve z = up_h*(1-u^2)^0.75, lower z = -lo_h*(1-u^2), u = x/half_w; tilt raises the outer corner."""
    q = (P - np.asarray(c)) @ np.asarray(R).T
    x, y, z = q[:, 0], q[:, 1], q[:, 2]
    u = np.clip(x / half_w, -1, 1)
    base = 1 - u * u
    zc = tilt * u
    top = zc + up_h * np.power(np.maximum(base, 0), 0.75)
    bot = zc - lo_h * base
    # 2D distance approximation to the almond (inside negative), then extrude
    dz = np.maximum(z - top, bot - z)
    dx = np.abs(x) - half_w
    d2 = np.maximum(dx, dz)
    dy = np.maximum(y, -depth - y)  # inside for -depth < y < 0 (in front of the eye centre)
    return np.maximum(d2, dy)


# ------------------------------------------------------------------ blending
def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def ssub(a, b, k):
    """a minus b, smoothly."""
    return smax(a, -b, k)


# ------------------------------------------------------------------ sampling into a sparse level set
class Part:
    """A group of forms with a bounding sphere, so far-away groups are skipped when a block is evaluated."""

    def __init__(self, name, fn, center, radius, k):
        self.name, self.fn, self.center, self.radius, self.k = name, fn, np.asarray(center, float), radius, k


def compose(parts, P, reach):
    """Smooth union of the parts near P (block of points); parts beyond `reach` of the block are skipped."""
    c = P.mean(0)
    pr = length(P - c).max()
    d = None
    for p in parts:
        lower = np.linalg.norm(c - p.center) - p.radius - pr
        if lower > reach + p.k:
            continue
        v = p.fn(P)
        d = v if d is None else smin(d, v, p.k)
    return d


def sample_to_vdb(parts, lo, hi, vox, path, band=0.006, block=16, post=None, log=print):
    """Evaluate the composed SDF on a sparse grid (near-surface blocks only) and write an OpenVDB file whose
    'density' grid is -sdf (positive inside), ready for Blender's Volume to Mesh at threshold 0."""
    import openvdb as vdb
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    lo = np.floor(lo / vox) * vox  # on the voxel lattice, so index ijk is exactly world / vox
    n = np.ceil((hi - lo) / vox).astype(int) + 1
    nb = np.ceil(n / block).astype(int)
    grid = vdb.FloatGrid(-band)
    grid.name = 'density'
    grid.transform = vdb.createLinearTransform(voxelSize=vox)
    acc = grid.getAccessor()
    ar = np.arange(block)
    off = np.stack(np.meshgrid(ar, ar, ar, indexing='ij'), -1).reshape(-1, 3)
    half = block * vox * 0.5
    reach = band + half * 1.8
    origin_ijk = np.round(lo / vox).astype(int)
    used = 0
    for bi in range(nb[0]):
        for bj in range(nb[1]):
            for bk in range(nb[2]):
                i0 = np.array([bi, bj, bk]) * block
                cpt = lo + (i0 + block / 2) * vox
                dc = compose(parts, cpt[None], reach)
                if dc is None:
                    continue
                # density is positive INSIDE, with negative background outside.
                # Skipping deep interior blocks leaves outside-valued holes and
                # Volume to Mesh invents extra internal surfaces. Store inactive
                # positive tiles for fully interior blocks instead.
                corner = origin_ijk + i0
                end = corner + block - 1
                if dc[0] < -(half * 1.74 + band):
                    grid.fill(tuple(int(v) for v in corner), tuple(int(v) for v in end), band, active=False)
                    continue
                if dc[0] > half * 1.74 + band:
                    continue
                pts = lo + (i0 + off) * vox
                d = compose(parts, pts, reach)
                if d is None:
                    continue
                if post is not None:
                    d = post(pts, d)
                if np.all(d < -band):
                    grid.fill(tuple(int(v) for v in corner), tuple(int(v) for v in end), band, active=False)
                    continue
                if np.all(d > band):
                    continue
                arr = np.clip(-d, -band, band).astype(np.float32).reshape(block, block, block)
                grid.copyFromArray(arr, ijk=tuple(int(v) for v in (origin_ijk + i0)), tolerance=0.0)
                used += 1
    log(f'sdf: {used} blocks of {nb.prod()} near the surface, voxel {vox * 1000:.2f} mm')
    vdb.write(path, grids=[grid])
    return path
