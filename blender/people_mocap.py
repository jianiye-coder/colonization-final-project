"""CMU Graphics Lab mocap (BVH, cgspeed's 2010 MotionBuilder-friendly conversion) for the street crowd.

numpy only (no bpy), so it runs inside Blender and in a plain Python for analysis.
Data: mocap.cs.cmu.edu, "free for use in research and commercial projects worldwide"; the BVH files are read from
assets-src/mocap/cmu/ (the ones in use are committed; `python3 blender/people_mocap.py fetch [all]` downloads
them again, `python3 blender/people_mocap.py info` measures the candidates; see docs/people-notes.md).

Conventions: BVH is Y-up, the T-pose (frame 0) faces +Z, +X is the actor's left, units are CMU's (×0.056444 m).
We convert to MPFB/Blender axes: Z up, the human faces -Y, +X his left:  (x, y, z)_mpfb = (x, -z, y)_bvh.
"""
import math
import os
import sys

import numpy as np

UNIT = 0.056444  # (1 / 0.45) inch in metres: CMU ASF length unit
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIR = os.path.join(ROOT, "assets-src", "mocap", "cmu")
URL = "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/{s:03d}/{c}.bvh"
# the clips the crowd uses (people_build.MOCAP), committed in assets-src/mocap/cmu/
USED = ("07_01", "39_01", "16_15", "35_01", "82_09", "82_11", "142_13", "02_03", "16_35", "16_36")
# candidates looked at for the crowd (CMU index descriptions); `fetch all` downloads them for `info`
CLIPS = {
    "35_01": "walk", "35_02": "walk", "07_01": "walk", "07_04": "slow walk", "07_12": "brisk walk", "08_01": "walk",
    "08_04": "slow walk", "16_15": "walk", "16_33": "slow walk, stop", "82_09": "confident walk forward",
    "82_11": "normal walk forward", "82_14": "walk forward and slow down", "91_10": "SlowWalk", "91_29": "NormalWalk",
    "137_24": "Graceful Lady Walk", "137_29": "Normal Walk", "137_33": "Old Man Walk", "142_13": "Relaxed",
    "142_07": "Elderlyman", "142_19": "Shy", "39_01": "walk", "120_19": "Walk slow", "120_20": "Walk",
    # runs (Story.tsx: the crowd fleeing the volley)
    "35_17": "run/jog", "35_18": "run/jog", "35_22": "run/jog", "16_35": "run/jog", "16_36": "run/jog", "16_45": "run/jog",
    "02_03": "run/jog", "09_01": "run", "113_07": "Run", "127_03": "Run", "127_06": "Run",
}
B2M = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=float)  # bvh -> mpfb axes (a rotation, det +1)


def path(clip):
    return os.path.join(DIR, clip + ".bvh")


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "X":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "Y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class BVH:
    """Parsed BVH with forward kinematics: world positions P[f, j] and rotations R[f, j] in MPFB axes (metres)."""

    def __init__(self, fn, fps_out=None):
        with open(fn) as f:
            tok = f.read().split()
        self.names, self.parent, self.offset, self.chans, self.end = [], [], [], [], {}
        i, stack, last = 0, [], -1
        while tok[i] != "MOTION":
            t = tok[i]
            if t in ("ROOT", "JOINT"):
                self.names.append(tok[i + 1])
                self.parent.append(stack[-1] if stack else -1)
                last = len(self.names) - 1
                i += 2
            elif t == "End":
                # End Site: remember its offset (finger / toe / head tips)
                j = i + 2
                assert tok[j + 1] == "OFFSET"
                self.end[last] = np.array([float(x) for x in tok[j + 2:j + 5]])
                i = j + 6
                continue
            elif t == "{":
                stack.append(last)
                i += 1
            elif t == "}":
                stack.pop()
                i += 1
            elif t == "OFFSET":
                self.offset.append(np.array([float(x) for x in tok[i + 1:i + 4]]))
                i += 4
            elif t == "CHANNELS":
                n = int(tok[i + 1])
                self.chans.append(tok[i + 2:i + 2 + n])
                i += 2 + n
            else:
                i += 1
        i += 1
        assert tok[i] == "Frames:"
        nf = int(tok[i + 1])
        assert tok[i + 2] == "Frame" and tok[i + 3] == "Time:"
        self.dt = float(tok[i + 4])
        vals = np.array([float(x) for x in tok[i + 5:]]).reshape(nf, -1)
        self.idx = {n: k for k, n in enumerate(self.names)}
        self.nf = nf
        self._fk(vals)

    def _fk(self, vals):
        J = len(self.names)
        nf = self.nf
        P = np.zeros((nf, J, 3))
        R = np.zeros((nf, J, 3, 3))
        col = 0
        cols = []
        for ch in self.chans:
            cols.append((col, ch))
            col += len(ch)
        for f in range(nf):
            v = vals[f]
            for j in range(J):
                c0, ch = cols[j]
                Rl = np.eye(3)
                pos = self.offset[j].copy()
                for k, name in enumerate(ch):
                    x = v[c0 + k]
                    if name.endswith("position"):
                        pos["XYZ".index(name[0])] = x if self.parent[j] == -1 else pos["XYZ".index(name[0])]
                    else:
                        Rl = Rl @ rot(name[0], x)
                p = self.parent[j]
                if p < 0:
                    R[f, j] = Rl
                    P[f, j] = pos
                else:
                    R[f, j] = R[f, p] @ Rl
                    P[f, j] = P[f, p] + R[f, p] @ self.offset[j]
        # to MPFB axes and metres
        self.P = np.einsum("ab,fjb->fja", B2M, P) * UNIT
        self.R = np.einsum("ab,fjbc,dc->fjad", B2M, R, B2M)
        self.endP = {}
        for j, off in self.end.items():
            self.endP[j] = np.einsum("ab,fb->fa", B2M, P[:, j] + np.einsum("fab,b->fa", R[:, j], off)) * UNIT

    def j(self, name):
        return self.idx[name]

    def pos(self, name):
        return self.P[:, self.idx[name]]

    def rotm(self, name):
        return self.R[:, self.idx[name]]


# ------------------------------------------------------------------------------------------------ gait events
def contacts(b, foot, f0=None, f1=None):
    """Per-frame ground contact for one foot ('Left' / 'Right'): the ankle or the toe slow and near its own lowest
    height. Heights are judged locally (a sliding 1.2 s window), since the capture floor isn't level over a clip."""
    ank = b.pos(foot + "Foot")
    toe = b.pos(foot + "ToeBase")
    fps = 1 / b.dt
    n = b.nf
    def speed(p):
        v = np.zeros(n)
        v[2:-2] = np.linalg.norm(p[4:, :2] - p[:-4, :2], axis=1) * fps / 4
        v[:2], v[-2:] = v[2], v[-3]
        return v
    W = int(0.6 * fps)
    def low(z):
        m = np.empty(n)
        for i in range(n):
            m[i] = z[max(1, i - W):min(n, i + W)].min()
        return m
    za, zt = ank[:, 2], toe[:, 2]
    la, lt = low(za), low(zt)
    heel_down = (za < la + 0.045) & (speed(ank) < 0.45)
    toe_down = (zt < lt + 0.04) & (speed(toe) < 0.45)
    heel_down[0] = toe_down[0] = False
    return heel_down, toe_down, float(np.median(np.minimum(la, lt)[1:]))


def strikes(b, foot):
    """Frame indices of heel strikes (onset of contact) for one foot."""
    h, t, _ = contacts(b, foot)
    c = h | t
    on = [f for f in range(2, b.nf) if c[f] and not c[f - 1] and not c[f - 2]]
    return on


def cycle_window(b, margin=0.18, min_cycle=0.75):
    """Choose one left-foot gait cycle (strike to strike) in the steadiest part of the walk, preferring windows
    whose start and end poses match. Returns (f0, f1)."""
    s = strikes(b, "Left")
    hips = b.pos("Hips")
    fps = 1 / b.dt
    best, cand = None, []
    for a, c in zip(s, s[1:]):
        if c - a < min_cycle * fps or c - a > 1.6 * fps:  # walks 0.75-1.6 s; runs (~0.6-0.8 s) pass min_cycle=0.5
            continue
        if a < 2:
            continue
        d = hips[c, :2] - hips[a, :2]
        v = np.linalg.norm(d) / ((c - a) / fps)
        if v < 0.35:
            continue
        cand.append((a, c, v))
    if not cand:
        raise RuntimeError("no gait cycle found")
    vs = np.array([x[2] for x in cand])
    med = np.median(vs)
    for a, c, v in cand:
        # pose mismatch between the cycle's ends (root-relative joints)
        pa = b.P[a] - b.P[a, 0]
        pc = b.P[c] - b.P[c, 0]
        dirv = hips[c, :2] - hips[a, :2]
        yaw = math.atan2(dirv[0], -dirv[1])
        err = np.abs(pa - pc).mean() + abs(v - med) * 0.5
        if best is None or err < best[0]:
            best = (err, a, c, v)
    return best[1], best[2]


# ------------------------------------------------------------------------------------------------ analysis
def angle(u, v):
    u = u / np.linalg.norm(u, axis=-1, keepdims=True)
    v = v / np.linalg.norm(v, axis=-1, keepdims=True)
    return np.degrees(np.arccos(np.clip((u * v).sum(-1), -1, 1)))


def metrics_from_points(J, fwd):
    """Gait metrics from per-frame joint positions (dict name -> (N,3) arrays in MPFB-like axes, the walker
    moving along `fwd` (unit, horizontal)). Keys: hipL, hipR, kneeL/R, ankL/R, toeL/R, shL/R, elbL/R, wrL/R,
    neck, head, headTop, pelvisC. Angles in degrees over the cycle."""
    up = np.array([0, 0, 1.0])
    f = np.array(fwd, float)
    lat = np.cross(up, f)  # left
    out = {}
    for s in "LR":
        th = J["knee" + s] - J["hip" + s]
        sh = J["ank" + s] - J["knee" + s]
        out["knee_" + s] = angle(th, sh)  # flexion: 0 = straight
        # hip flexion in the sagittal plane: thigh vs vertical (+ = forward)
        out["hip_" + s] = np.degrees(np.arctan2(-(th @ f) * -1, -(th @ up)))
        ua = J["elb" + s] - J["sh" + s]
        out["shoulder_" + s] = np.degrees(np.arctan2(ua @ f, -(ua @ up)))
        out["elbow_" + s] = angle(ua, J["wr" + s] - J["elb" + s])
    hl = J["hipL"] - J["hipR"]
    out["pelvis_yaw"] = np.degrees(np.arctan2(-(hl @ f), hl @ lat))
    out["pelvis_obliq"] = np.degrees(np.arctan2(hl @ up, hl @ lat))
    sl = J["shL"] - J["shR"]
    out["thorax_yaw"] = np.degrees(np.arctan2(-(sl @ f), sl @ lat))
    out["head_z"] = J["head"] @ up
    out["pelvis_z"] = J["pelvisC"] @ up
    hd = J["headTop"] - J["head"]
    out["head_pitch"] = np.degrees(np.arctan2(hd @ f, hd @ up))
    out["head_lat"] = J["head"] @ lat
    # step width: lateral distance between the ankles at their lowest points
    out["step_width"] = abs(np.median(J["ankL"] @ lat) - np.median(J["ankR"] @ lat))
    return out


def bvh_points(b, f0, f1):
    """Root-relative joint positions over [f0, f1] (straight-line root at the mean velocity), walking along -Y."""
    hips = b.pos("Hips")
    d = hips[f1, :2] - hips[f0, :2]
    yaw = math.atan2(d[0], -d[1])  # rotate the walk direction onto -Y
    c, s = math.cos(-yaw), math.sin(-yaw)
    Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    names = dict(hipL="LeftUpLeg", hipR="RightUpLeg", kneeL="LeftLeg", kneeR="RightLeg", ankL="LeftFoot", ankR="RightFoot",
                 toeL="LeftToeBase", toeR="RightToeBase", shL="LeftArm", shR="RightArm", elbL="LeftForeArm", elbR="RightForeArm",
                 wrL="LeftHand", wrR="RightHand", neck="Neck", head="Head", pelvisC="Hips")
    J = {}
    for k, n in names.items():
        J[k] = (b.pos(n)[f0:f1 + 1] - np.append(hips[f0, :2], 0)) @ Rz.T
    hj = b.idx["Head"]
    J["headTop"] = (b.endP[hj][f0:f1 + 1] - np.append(hips[f0, :2], 0)) @ Rz.T
    return J


def summary(m):
    r = {}
    for k, v in m.items():
        if np.ndim(v) == 0:
            r[k] = round(float(v), 3)
        elif k in ("head_z", "pelvis_z", "head_lat"):
            r[k + "_range_cm"] = round(float(v.max() - v.min()) * 100, 1)
        else:
            r[k + "_min"] = round(float(v.min()), 1)
            r[k + "_max"] = round(float(v.max()), 1)
    return r


def fetch(clips=None):
    import urllib.request
    os.makedirs(DIR, exist_ok=True)
    for c in clips or USED:
        fn = path(c)
        if os.path.exists(fn):
            continue
        s = int(c.split("_")[0])
        print("fetch", c)
        urllib.request.urlretrieve(URL.format(s=s, c=c), fn)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    if cmd == "fetch":  # fetch [all | clip ...]
        fetch(list(CLIPS) if sys.argv[2:] == ["all"] else (sys.argv[2:] or None))
    elif cmd == "info":
        import json
        res = {}
        for c in sys.argv[2:] or CLIPS:
            if not os.path.exists(path(c)):
                continue
            b = BVH(path(c))
            try:
                f0, f1 = cycle_window(b)
            except RuntimeError as e:
                print(c, "ERR", e)
                continue
            T = (f1 - f0) * b.dt
            hips = b.pos("Hips")
            v = np.linalg.norm(hips[f1, :2] - hips[f0, :2]) / T
            leg = np.linalg.norm(b.offset[b.j("LeftLeg")]) * UNIT + np.linalg.norm(b.offset[b.j("LeftFoot")]) * UNIT
            m = metrics_from_points(bvh_points(b, f0, f1), (0, -1, 0))
            res[c] = dict(desc=CLIPS.get(c, ""), frames=b.nf, fps=round(1 / b.dt), cycle_s=round(T, 3), v=round(v, 3), leg=round(leg, 3),
                          stride=round(v * T, 3), **summary(m))
            print(c, json.dumps(res[c]))
        out = os.path.join(ROOT, "assets-src", "people_tmp", "mocap_info.json")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w") as f:
            json.dump(res, f, indent=1)
