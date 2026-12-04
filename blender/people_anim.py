"""Clips for the Nanking Road crowd: hand-keyed poses (as in chen.py: bones aimed in armature space) with
an analytic two-bone IK for legs and arms.

Gait: each foot is planted on a pivot (heel, then ball) that moves backwards at exactly the root speed v,
so when the game moves the root at v the planted foot stays put. The pelvis height comes from leg reach
(the leg never over-straightens), which also gives the natural rise and fall of a walk.
MPFB axes: the human faces -Y, +X is his left, Z up.
"""
import math
import os
import bpy
from mathutils import Matrix, Quaternion, Vector

FPS = 30


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()


def upd():
    bpy.context.view_layer.update()


def aim_bone(rig, name, direction, roll_ref=None):
    pb = rig.pose.bones[name]
    M = pb.matrix.copy()
    cur = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(direction).normalized())
    t = M.translation.copy()
    M.translation = (0, 0, 0)
    M = q.to_matrix().to_4x4() @ M
    M.translation = t
    pb.matrix = M
    upd()


def rotate_bone(rig, name, axis, deg, local=False):
    pb = rig.pose.bones[name]
    if local:
        pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(Vector(axis), math.radians(deg))
        upd()
        return
    M = pb.matrix.copy()
    t = M.translation.copy()
    M.translation = (0, 0, 0)
    M = Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ M
    M.translation = t
    pb.matrix = M
    upd()


def move_pelvis(rig, d):
    pb = rig.pose.bones["pelvis"]
    M = pb.matrix.copy()
    M.translation += Vector(d)
    pb.matrix = M
    upd()


def fwd(deg, side=0.0):
    a = math.radians(deg)
    return Vector((side, -math.sin(a), -math.cos(a))).normalized()


def Rx(deg):
    return Matrix.Rotation(math.radians(deg), 3, "X")


_POSERS = []


class Poser:
    """Rest data + pose helpers for one MPFB game_engine rig."""

    def __init__(self, P):
        self.P = P
        _POSERS.append(self)
        rig = self.rig = P.rig
        B = rig.data.bones
        self.L = {}
        self.rest = {}
        for s in "lr":
            th, ca, ft, ba = B[f"thigh_{s}"], B[f"calf_{s}"], B[f"foot_{s}"], B[f"ball_{s}"]
            ank = ft.head_local.copy()
            ball = ba.head_local.copy()
            pts = P.meta.get(f"foot_pts_{s}") or []
            heel_y = max(p.y for p in pts) - 0.01 if pts else ank.y + 0.05
            toe_y = min(p.y for p in pts) + 0.01 if pts else ball.y - 0.06
            self.rest[s] = dict(ankle=ank, ball=Vector((ball.x, ball.y, 0.0)), heel=Vector((ank.x, heel_y, 0.0)), toe=Vector((ball.x, toe_y, 0.0)),
                                foot_dir=(ft.tail_local - ft.head_local).normalized(), ball_dir=(ba.tail_local - ba.head_local).normalized(),
                                hip=th.head_local.copy())
            self.L[s] = (th.length, ca.length)
            ua, la = B[f"upperarm_{s}"], B[f"lowerarm_{s}"]
            self.L["arm_" + s] = (ua.length, la.length)
        self.panels = P.meta.get("skirt_panels")
        self.alpha_log = []
        if self.panels:
            sp = self.panels
            self.panel_axes = []
            for k in range(sp["K"]):
                a = 2 * math.pi * k / sp["K"]
                d = Vector((math.cos(a), math.sin(a), 0))
                ax = Vector((0, 0, 1)).cross(d)
                v = d * 0.2 - Vector((0, 0, 0.5))  # a hem point below the pivot: + rotation must move it out
                if (Matrix.Rotation(0.1, 3, ax) @ v).dot(d) < v.dot(d):
                    ax = -ax
                self.panel_axes.append((d, ax))
        self.fingers = [b.name for b in B if any(b.name.startswith(k) for k in ("index", "middle", "ring", "pinky"))]
        self.thumbs = [b.name for b in B if b.name.startswith("thumb")]

    def head(self, name):
        return self.rig.pose.bones[name].head.copy()

    def tail(self, name):
        return self.rig.pose.bones[name].tail.copy()

    # --- IK
    def two_bone(self, upper, lower, target, pole, lengths):
        L1, L2 = lengths
        H = self.head(upper)
        d = Vector(target) - H
        dist = min(max(d.length, 1e-4), (L1 + L2) * 0.9995)
        u = d.normalized()
        w = Vector(pole) - u * Vector(pole).dot(u)
        if w.length < 1e-6:
            w = Vector((0, -1, 0)) - u * (-u.y)
        w.normalize()
        ca = (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist)
        a = math.acos(max(-1.0, min(1.0, ca)))
        knee = H + (u * math.cos(a) + w * math.sin(a)) * L1
        aim_bone(self.rig, upper, knee - H)
        aim_bone(self.rig, lower, Vector(target) - self.head(lower))
        return knee

    def leg(self, s, ankle, pitch, toe_flat):
        """Ankle target (armature space), foot pitch in degrees (+ = toes up)."""
        sx = 1 if s == "l" else -1
        pole = Vector((0.08 * sx, -1.0, 0.0))  # knees forward, a touch outward
        self.two_bone(f"thigh_{s}", f"calf_{s}", ankle, pole, self.L[s])
        # the foot's whole orientation (roll included), so the heel / ball pivots sit exactly where
        # ankle_from_pivot assumed (aiming only the bone left the roll to the calf: mm of drift at hand-overs)
        set_world_rot(self.rig, f"foot_{s}", Rx(-pitch))
        set_world_rot(self.rig, f"ball_{s}", Matrix.Identity(3) if toe_flat else Rx(-pitch))

    def arm(self, s, wrist, pole):
        self.two_bone(f"upperarm_{s}", f"lowerarm_{s}", wrist, pole, self.L["arm_" + s])

    def ankle_from_pivot(self, s, pivot_kind, pivot, pitch, dx=0.0):
        r = self.rest[s]
        pr = r["heel"] if pivot_kind == "heel" else r["ball"]
        return Vector(pivot) + Rx(-pitch) @ (r["ankle"] - pr)

    def curl(self, deg, thumb=None, which=None):
        for n in (which or self.fingers):
            k = 1.0 if n.endswith(("_01_l", "_01_r")) else 1.1
            rotate_bone(self.rig, n, (1, 0, 0), deg * k, local=True)
        if thumb:
            for n in self.thumbs:
                rotate_bone(self.rig, n, (1, 0, 0), thumb, local=True)

    # --- skirt panels (people_lib.skirt(panels=K)): two-segment panels swung just enough to clear the legs
    def skirt_alpha(self, pad=0.012):
        """Per panel (upper swing, lower swing), radians, both relative to the rest cloth in the pelvis frame:
        the upper segment clears the thigh, the lower hangs from the (pushed-out) knee-height hinge and swings
        only as far as the knee / shin need."""
        sp = self.panels
        rig = self.rig
        Mp = rig.pose.bones["pelvis"].matrix
        Mr = rig.data.bones["pelvis"].matrix_local
        T = Mr @ Mp.inverted()  # posed armature space -> the pelvis's rest frame (where the skirt was built)
        c = Vector((sp["cx"], sp["cy"], 0))
        z0, zk, band, hz = sp["z0"], sp["zk"], sp["band"], sp["hem_z"]
        B = rig.data.bones
        pts = []
        for s in "lr":
            for bn, t, rad in sp["legs"][s]:
                p = self.head(bn).lerp(self.tail(bn), t)
                p0 = B[bn].head_local.lerp(B[bn].tail_local, t)  # the same sample in the rest pose
                pts.append((T @ p, rad, p0))
            # the heel of the shoe sticks out behind the ankle (the foot bone runs ankle -> ball): it is what pokes
            # through the back of a gown when a running foot kicks up
            fb = f"foot_{s}"
            ph = self.head(fb) + (self.head(fb) - self.tail(fb)) * 0.6
            ph0 = B[fb].head_local + (B[fb].head_local - B[fb].tail_local) * 0.6
            pts.append((T @ ph, 0.05, ph0))
        hk = z0 - zk
        out = []
        for k, (d, ax) in enumerate(self.panel_axes):
            Rh = self._ring_r(k, zk)
            reqs = []
            for p, rad, p0 in pts:
                if p.z > z0 - 0.05 or p.z < hz + 0.03:  # a shoe in front of the hem is fine
                    continue
                rel = Vector((p.x - c.x, p.y - c.y, 0))
                if rel.length > 1e-6 and rel.normalized().dot(d) < 0.55:
                    continue  # another panel's business
                # calibrated on the rest pose (the cloth was built to clear the legs there): only how much further
                # out than at rest the leg reaches counts
                rel0 = Vector((p0.x - c.x, p0.y - c.y, 0))
                q = rel.dot(d) + rad + pad - max(0.0, rel0.dot(d) + rad + pad - self._ring_r(k, p0.z))
                reqs.append((p.z, q))
            # upper segment: thigh points above the hinge band, where the upper weight is (mostly) in charge
            au = 0.0
            for z, q in reqs:
                if z < zk - band:
                    continue
                R = self._ring_r(k, z)
                if q <= R:
                    continue
                # people_lib._skirt_panels weights; round the hinge the cloth is on the upper or the lower segment,
                # and the lower is the upper's child, so it carries the upper swing in full there
                wu = 1.0 if z < zk + band else smooth((z0 - z) / (z0 - zk - band) * 2.0)
                if wu < 0.7:
                    continue
                h = z0 - z
                A = math.hypot(R, h)
                q = R + (q - R) / wu
                au = max(au, math.asin(min(1.0, q / A)) - math.atan2(R, h))
            # the hinge after the upper swing (radial), then the lower segment's own swing from vertical-ish rest
            rh2 = Rh * math.cos(au) + hk * math.sin(au)
            bl = 0.0
            for z, q in reqs:
                if z >= zk + band:
                    continue
                Lz = max(zk - z, 0.08)
                dl = self._ring_r(k, z) - Rh
                A = math.hypot(dl, Lz)
                need = q - rh2
                if need <= dl:
                    continue
                bl = max(bl, math.asin(min(1.0, need / A)) - math.atan2(dl, Lz))
            out.append((min(au, math.radians(35)), min(bl, math.radians(50))))
        return out

    def _ring_r(self, k, z):
        rings = self.panels["rings"]
        zz = max(min(z, rings[0][0]), rings[-1][0])
        for (za, ra), (zb, rb) in zip(rings, rings[1:]):
            if zb <= zz <= za:
                w = (za - zz) / max(za - zb, 1e-6)
                return ra[k] * (1 - w) + rb[k] * w
        return rings[-1][1][k]

    def set_panels(self, alphas):
        for k, (au, bl) in enumerate(alphas):
            d, ax = self.panel_axes[k]
            for name, ang in ((f"skirt_{k}", au), (f"skirt_{k}_lo", bl - au)):
                pb = self.rig.pose.bones[name]
                r3 = self.rig.data.bones[name].matrix_local.to_3x3()
                pb.rotation_quaternion = (r3.inverted() @ Matrix.Rotation(ang, 3, ax) @ r3).to_quaternion()
        upd()

    def key(self, frame):
        if self.panels:
            al = self.skirt_alpha()
            self.set_panels(al)
            self.alpha_log.append((frame, al))
        for pb in self.rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
        self.rig.pose.bones["pelvis"].keyframe_insert("location", frame=frame, group="pelvis")

    def lag_panels(self, N, omega=float(os.environ.get('PANEL_OMEGA', 13.0)), zeta=0.9):
        """Follow-through for a looping clip: a damped spring chases each panel's required swing (3 laps so the
        loop settles), never below what clears the legs; re-keys the panel bones."""
        if not self.panels or not self.alpha_log:
            return
        log = sorted(self.alpha_log[-N:])
        req = [[x for pair in a for x in pair] for _, a in log]  # (upper, lower) per panel, flattened
        if os.environ.get("MOCAP_DEBUG"):
            for f, a in log:
                print("ALPHA", f, [(round(math.degrees(u)), round(math.degrees(l))) for u, l in a])
        K = len(req[0])
        dt = 1.0 / FPS
        x = list(req[0])
        v = [0.0] * K
        out = [None] * N
        for lap in range(3):
            for f in range(N):
                for k in range(K):
                    acc = omega * omega * (req[f][k] - x[k]) - 2 * zeta * omega * v[k]
                    v[k] += acc * dt
                    x[k] += v[k] * dt
                    if x[k] < req[f][k]:
                        x[k] = req[f][k]
                        v[k] = max(v[k], 0.0)
                out[f] = list(x)
        for f in range(N):
            self.set_panels([(out[f][2 * k], out[f][2 * k + 1]) for k in range(K // 2)])
            for k in range(K // 2):
                for nm in (f"skirt_{k}", f"skirt_{k}_lo"):
                    self.rig.pose.bones[nm].keyframe_insert("rotation_quaternion", frame=f, group=nm)
        self.alpha_log = []


def upper_body(Z, yaw=0.0, lean=0.0, breath=0.0, head_pitch=0.0, head_yaw=0.0, side_tilt=0.0):
    rig = Z.rig
    if yaw:
        rotate_bone(rig, "pelvis", (0, 0, 1), yaw)
        rotate_bone(rig, "spine_01", (0, 0, 1), -yaw * 0.8)
    if side_tilt:
        rotate_bone(rig, "pelvis", (0, 1, 0), side_tilt)
        rotate_bone(rig, "spine_01", (0, 1, 0), -side_tilt * 1.2)
    if lean:
        rotate_bone(rig, "spine_01", (1, 0, 0), lean * 0.55)   # + about X tips the trunk forward (-Y)
        rotate_bone(rig, "spine_02", (1, 0, 0), lean * 0.45)
    if breath:
        rotate_bone(rig, "spine_03", (1, 0, 0), -breath)
    if head_pitch or head_yaw or lean:
        rotate_bone(rig, "head", (0, 0, 1), head_yaw)
        rotate_bone(rig, "neck_01", (1, 0, 0), -lean * 0.45)  # keep the eyes on the street when leaning
        rotate_bone(rig, "head", (1, 0, 0), -head_pitch - lean * 0.3)


def hang_arms(Z, l=(2, 12, 0.13), r=(2, 12, 0.13), hand_bend=4):
    for s, (ua, ea, ux) in (("l", l), ("r", r)):
        sx = 1 if s == "l" else -1
        aim_bone(Z.rig, f"upperarm_{s}", fwd(ua, sx * ux))
        aim_bone(Z.rig, f"lowerarm_{s}", fwd(ua + ea, sx * 0.05))
        aim_bone(Z.rig, f"hand_{s}", fwd(ua + ea + hand_bend, sx * 0.04))


def standing_legs(Z, spread=0.0, weight=0.0, knee=0.0):
    """Both feet flat at rest positions (+spread each side); weight shifts the pelvis sideways."""
    for s in "lr":
        r = Z.rest[s]
        sx = 1 if s == "l" else -1
        a = r["ankle"] + Vector((sx * spread, 0, 0))
        Z.leg(s, a, 0.0, True)


def new_action(rig, name):
    for Z in _POSERS:
        Z.alpha_log = []
    act = bpy.data.actions.new(name)
    rig.animation_data_create()
    rig.animation_data.action = act
    return act


def push(Z, clips):
    rig = Z.rig
    for act, n in clips:
        tr = rig.animation_data.nla_tracks.new()
        tr.name = act.name
        st = tr.strips.new(act.name, 0, act)
        st.frame_end = n
    rig.animation_data.action = None
    reset_pose(rig)


def standing_pose(Z, ph, style="plain", amp=1.0, drop=0.012):
    """One frame of a standing idle at phase ph (radians). Styles: plain, behind (hands behind the back),
    clasp (hands clasped in front), atease (feet apart, hands behind), watch (constable: arms at sides)."""
    rig = Z.rig
    reset_pose(rig)
    sway = 0.008 * math.sin(ph) * amp
    move_pelvis(rig, (sway, 0, -drop - 0.003 * (1 - math.cos(2 * ph)) * amp))
    upper_body(Z, breath=1.3 * math.sin(2 * ph), head_pitch=1.5 * math.sin(ph + 1) * amp, head_yaw=(7 if style == "watch" else 3) * math.sin(ph * 0.5) * amp,
               side_tilt=-1.0 * math.sin(ph) * amp)
    spread = 0.07 if style == "atease" else 0.0
    standing_legs(Z, spread=spread)
    if style == "plain" or style == "watch":
        hang_arms(Z, l=(1 + 0.8 * math.sin(ph), 12, 0.13), r=(1 + 0.8 * math.sin(ph + 0.4), 12, 0.13))
        Z.curl(14)
    elif style in ("behind", "atease"):
        # hands meet at the small of the back: wrists behind the pelvis
        back = Z.head("spine_01")
        for s in "lr":
            sx = 1 if s == "l" else -1
            w = back + Vector((sx * 0.05, 0.16, -0.06))
            Z.arm(s, w, Vector((sx * 1.0, 0.3, 0.0)))
            aim_bone(rig, f"hand_{s}", Vector((-sx * 0.8, 0.25, -0.5)))
        Z.curl(35)
    elif style == "clasp":
        front = Z.head("spine_01")
        for s in "lr":
            sx = 1 if s == "l" else -1
            w = front + Vector((sx * 0.06, -0.2, -0.06))
            Z.arm(s, w, Vector((sx * 1.0, 0.4, 0.0)))
            aim_bone(rig, f"hand_{s}", Vector((-sx * 0.8, -0.3, -0.45)))
        Z.curl(35)


def clip_idle(Z, name="Idle", seconds=4, style="plain", amp=1.0):
    act = new_action(Z.rig, name)
    N = int(seconds * FPS)
    for fr in range(0, N + 1, 3):
        standing_pose(Z, 2 * math.pi * fr / N, style, amp)
        Z.key(fr)
    return act, N


# ------------------------------------------------------------------------------------------------ gait
def gait_frames(Z, v, T, stance, lift, heel_pitch=10.0, toe_pitch=-30.0, width=0.0, y_center=0.0):
    """Per-frame (ankle, pitch, toe_flat, contact) per leg for a cycle of T seconds at v m/s."""
    N = int(round(T * FPS))
    T = N / FPS  # the clip's real duration: distance per cycle / duration must equal v exactly
    D = v * T * stance  # distance the planted foot travels (backwards, +Y) while on the ground
    frames = []
    s1, s2 = 0.14, 0.62  # within stance: heel rock ends, heel rise starts
    for fr in range(N):
        legs = {}
        for s, off in (("l", 0.0), ("r", 0.5)):
            q = (fr / N + off) % 1.0
            r = Z.rest[s]
            sx = 1 if s == "l" else -1
            x = r["ankle"].x - sx * width
            y_strike = -D / 2 + y_center   # heel contact point at strike (in front, -Y)
            if q < stance:
                sq = q / stance
                dy = v * T * q
                if sq < s1:
                    pitch = heel_pitch * (1 - smooth(sq / s1))
                    piv = Vector((x, r["heel"].y + y_strike + dy, 0.0))
                    ank = Z.ankle_from_pivot(s, "heel", piv, pitch)
                    legs[s] = (ank, pitch, True, ("heel", piv))
                elif sq < s2:
                    piv = Vector((x, r["heel"].y + y_strike + dy, 0.0))
                    ank = Z.ankle_from_pivot(s, "heel", piv, 0.0)
                    legs[s] = (ank, 0.0, True, ("flat", piv))
                else:
                    pitch = toe_pitch * smooth((sq - s2) / (1 - s2)) ** 1.2
                    piv = Vector((x + r["ball"].x - r["ankle"].x, r["ball"].y + y_strike + dy, 0.0))  # the ball sits a few mm off the ankle line
                    ank = Z.ankle_from_pivot(s, "ball", piv, pitch)
                    legs[s] = (ank, pitch, True, ("ball", piv))
            else:
                t = (q - stance) / (1 - stance)
                a_off = Z.ankle_from_pivot(s, "ball", Vector((x + r["ball"].x - r["ankle"].x, r["ball"].y + y_strike + v * T * stance, 0.0)), toe_pitch)
                a_on = Z.ankle_from_pivot(s, "heel", Vector((x, r["heel"].y + y_strike, 0.0)), heel_pitch)
                # Hermite in y with end tangents equal to the ground's speed, so the foot leaves and meets the
                # ground moving with it (zero slip at toe-off and heel strike)
                m = v * T * (1 - stance)
                h00, h10, h01, h11 = 2 * t ** 3 - 3 * t * t + 1, t ** 3 - 2 * t * t + t, -2 * t ** 3 + 3 * t * t, t ** 3 - t * t
                ank = a_off.lerp(a_on, smooth(t))
                ank.y = h00 * a_off.y + h10 * m + h01 * a_on.y + h11 * m
                ank.z += lift * math.sin(math.pi * t) ** 1.3
                pitch = toe_pitch + (heel_pitch - toe_pitch) * smooth(min(1.0, t * 1.4))
                legs[s] = (ank, pitch, False, None)
        frames.append(legs)
    return frames, N


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def pelvis_offsets(Z, frames, reach=0.985, base_drop=0.012, style_fn=None):
    """Lowest pelvis offset per frame so neither leg over-straightens, smoothed over the loop."""
    rig = Z.rig
    need = []
    for fr, legs in enumerate(frames):
        reset_pose(rig)
        if style_fn:
            style_fn(fr, pre=True)
        req = -base_drop
        for s in "lr":
            hip = Z.head(f"thigh_{s}")
            ank = legs[s][0]
            L = sum(Z.L[s]) * reach
            hz = math.hypot(hip.x - ank.x, hip.y - ank.y)
            zmax = ank.z + math.sqrt(max(0.0, L * L - hz * hz))
            req = min(req, zmax - hip.z)
        need.append(req)
    n = len(need)
    sm = [sum(need[(i + k) % n] for k in range(-2, 3)) / 5 for i in range(n)]
    return [min(sm[i], need[i] + 0.004) for i in range(n)]


def clip_walk(Z, name="Walk", v=1.1, T=1.1, stance=0.62, lift=0.06, arm=0.8, lean=3.0, yaw=5.0, heel=10.0, toe=-30.0,
              arm_fn=None, extra_drop=0.0, compress=0.0, head_pitch=-2.0, ux=0.12):
    rig = Z.rig
    act = new_action(rig, name)
    frames, N = gait_frames(Z, v, T, stance, lift, heel, toe)

    def pre(fr, pre=False):
        p = fr / N
        move_pelvis(rig, (0.006 * math.sin(2 * math.pi * p), 0, 0))
        upper_body(Z, yaw=yaw * math.sin(2 * math.pi * p), lean=lean, head_pitch=head_pitch)

    offs = pelvis_offsets(Z, frames, style_fn=pre, base_drop=0.012 + extra_drop)
    for fr, legs in enumerate(frames):
        p = fr / N
        reset_pose(rig)
        comp = 0.0
        if compress:
            for s in "lr":
                if legs[s][2]:
                    q = (p + (0.0 if s == "l" else 0.5)) % 1.0
                    comp += compress * math.sin(math.pi * min(1.0, q / stance))
        move_pelvis(rig, (0, 0, offs[fr] - comp))
        pre(fr)
        for s in "lr":
            ank, pitch, flat, _ = legs[s]
            Z.leg(s, ank, pitch, flat and pitch <= 0.0)
        if arm_fn:
            arm_fn(fr, p)
        else:
            # arms swing opposite the legs (left arm with the right leg)
            swing = lambda q: -math.cos(2 * math.pi * q)  # +1 when that leg is back... sign below
            for s, other in (("l", 0.5), ("r", 0.0)):
                sx = 1 if s == "l" else -1
                ph = math.sin(2 * math.pi * (p + other) + math.pi / 2)
                ua = 3 + 16 * arm * ph
                hang_arms_side(Z, s, ua, 14 + 10 * max(0.0, ph) * arm, ux)
            Z.curl(16)
        Z.key(fr)
    # close the loop
    act_fc_copy_first(rig, act, N)
    return act, N, frames


def hang_arms_side(Z, s, ua, ea, ux):
    sx = 1 if s == "l" else -1
    aim_bone(Z.rig, f"upperarm_{s}", fwd(ua, sx * ux))
    aim_bone(Z.rig, f"lowerarm_{s}", fwd(ua + ea, sx * 0.05))
    aim_bone(Z.rig, f"hand_{s}", fwd(ua + ea + 4, sx * 0.04))


def act_fc_copy_first(rig, act, N):
    """Key frame N with frame 0's values so the cycle loops exactly."""
    for fc in act_fcurves(act):
        k0 = fc.evaluate(0)
        fc.keyframe_points.insert(N, k0, options={"FAST"})


def act_fcurves(act):
    try:
        return list(act.fcurves)
    except AttributeError:  # Blender 5 layered actions
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out += list(bag.fcurves)
        return out


# ------------------------------------------------------------------------------------------------ sitting
def sit_pose(Z, ph, hip_h=0.47, knee_fwd=0.46, feet_fwd=0.40, hands="knees"):
    rig = Z.rig
    reset_pose(rig)
    hip = Z.rest["l"]["hip"]
    move_pelvis(rig, (0, 0.02, hip_h - hip.z))
    rotate_bone(rig, "pelvis", (1, 0, 0), 8)          # pelvis rolls back on the seat
    upper_body(Z, lean=-4, breath=1.2 * math.sin(2 * ph), head_pitch=2 + 1.5 * math.sin(ph), head_yaw=6 * math.sin(ph * 0.5))
    for s in "lr":
        r = Z.rest[s]
        sx = 1 if s == "l" else -1
        ank = Vector((r["ankle"].x + sx * 0.02, r["ankle"].y - feet_fwd, r["ankle"].z))
        hipp = Z.head(f"thigh_{s}")
        Z.two_bone(f"thigh_{s}", f"calf_{s}", ank, Vector((0, -1.0, 1.4)), Z.L[s])
        aim_bone(rig, f"foot_{s}", r["foot_dir"])
        aim_bone(rig, f"ball_{s}", r["ball_dir"])
    for s in "lr":
        sx = 1 if s == "l" else -1
        knee = Z.head(f"calf_{s}")
        hipp = Z.head(f"thigh_{s}")
        w = hipp.lerp(knee, 0.62) + Vector((sx * 0.02, 0, 0.09))
        Z.arm(s, w, Vector((sx * 0.9, 0.6, -0.2)))
        aim_bone(rig, f"hand_{s}", (knee - hipp).normalized() + Vector((0, 0, -0.35)))
    Z.curl(22)


def clip_sit(Z, name="Sit", seconds=4, **kw):
    act = new_action(Z.rig, name)
    N = int(seconds * FPS)
    for fr in range(0, N + 1, 3):
        sit_pose(Z, 2 * math.pi * fr / N, **kw)
        Z.key(fr)
    return act, N


# ------------------------------------------------------------------------------------------------ measurement
def foot_drift(Z, act, N, v, thresh=0.005):
    """Max drift (m) of a planted heel or ball, in world space with the root moving forward at v."""
    rig = Z.rig
    scn = bpy.context.scene
    rig.animation_data.action = act
    samples = {s: [] for s in "lr"}
    for fr in range(2 * N):  # two cycles, so stances that wrap the loop point stay contiguous
        scn.frame_set(fr % N)
        t = fr / FPS
        for s in "lr":
            r = Z.rest[s]
            pb = rig.pose.bones[f"foot_{s}"]
            # heel and ball in world: bone matrix applied to the rest offsets
            Mrest = rig.data.bones[f"foot_{s}"].matrix_local
            Mpose = pb.matrix
            heel = Mpose @ (Mrest.inverted() @ r["heel"])
            ball = Mpose @ (Mrest.inverted() @ r["ball"])
            samples[s].append((fr, heel - Vector((0, v * t, 0)), ball - Vector((0, v * t, 0))))
    rig.animation_data.action = None
    worst = 0.0
    per = {}
    for s in "lr":
        for which in (1, 2):
            seg = []
            segs = []
            for fr, h, b in samples[s]:
                p = (h, b)[which - 1]
                if p.z < thresh:
                    seg.append(p)
                    if os.environ.get("MOCAP_DEBUG"):
                        print(f"FD {s}{which} fr={fr} ({p.x:.3f},{p.y:.3f},{p.z:.4f})")
                else:
                    if len(seg) > 1:
                        segs.append(seg)
                    seg = []
            if len(seg) > 1:
                segs.append(seg)
            for sg in segs:
                d = max((a.xy - c.xy).length for a in sg for c in sg)
                worst = max(worst, d)
                per[f"{s}{'heel' if which == 1 else 'ball'}"] = max(per.get(f"{s}{'heel' if which == 1 else 'ball'}", 0), d)
    return worst, per


# ------------------------------------------------------------------------------------------------ rickshaw pulling
NO_KEY = {"cart", "wheel_l", "wheel_r"}


def key_body(Z, frame):
    for pb in Z.rig.pose.bones:
        if pb.name in NO_KEY:
            continue
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
    Z.rig.pose.bones["pelvis"].keyframe_insert("location", frame=frame, group="pelvis")


def grip_center(Z, s):
    pts = [Z.head(f"index_01_{s}"), Z.head(f"pinky_01_{s}"), Z.tail(f"index_02_{s}"), Z.tail(f"pinky_02_{s}")]
    return sum(pts, Vector()) / 4


def closest_on_line(p, a, d):
    return a + d * (p - a).dot(d)


def hold(Z, shafts, wrists, hand_dir=(0, -0.3, -1.0), roll=0.0, iters=4, curl=78):
    """Hands closed round the shafts: arm IK to a wrist target, then move the target until the grip
    centre lies on the shaft axis. shafts[s] = (point, unit dir); wrists[s] = starting wrist guess."""
    for s in "lr":
        first = True
        sx = 1 if s == "l" else -1
        W = Vector(wrists[s])
        a, d = shafts[s]
        for it in range(iters):
            Z.arm(s, W, Vector((sx * 0.35, 1.0, 0.1)))
            aim_bone(Z.rig, f"hand_{s}", Vector((sx * 0.05, hand_dir[1], hand_dir[2])))
            if roll:
                hd = (Z.tail(f"hand_{s}") - Z.head(f"hand_{s}")).normalized()
                rotate_bone(Z.rig, f"hand_{s}", hd, -sx * roll)
            if first:
                fingers = [n for n in Z.fingers if n.endswith("_" + s)]
                thumbs = [n for n in Z.thumbs if n.endswith("_" + s)]
                Z.curl(curl, which=fingers)
                for n in thumbs:
                    rotate_bone(Z.rig, n, (1, 0, 0), 35, local=True)
                first = False
            c = grip_center(Z, s)
            e = closest_on_line(c, a, d) - c
            W = W + e
    return {s: grip_center(Z, s) for s in "lr"}


def clip_pull(Z, name, shafts, wrists, gait, lean=12.0, roll=0.0):
    rig = Z.rig
    act = new_action(rig, name)
    frames, N = gait_frames(Z, gait["v"], gait["T"], gait["stance"], gait["lift"], gait.get("heel", 5.0), gait.get("toe", -30.0),
                            width=gait.get("width", 0.0), y_center=gait.get("y_center", 0.0))

    def pre(fr, pre=False):
        p = fr / N
        rotate_bone(rig, "pelvis", (1, 0, 0), 4)  # with lean 13: trunk (pelvis→neck) 15° forward, measured
        # pelvis drops on the swing side (obliquity) and turns with the leading leg; the trunk counters both
        upper_body(Z, yaw=gait.get("yaw", 5.0) * math.sin(2 * math.pi * p), side_tilt=-gait.get("list", 3.5) * math.cos(2 * math.pi * (p - 0.1)),  # + tilt drops his left
                   lean=lean, head_pitch=-4)

    offs = pelvis_offsets(Z, frames, style_fn=pre, base_drop=0.02 + gait.get("drop", 0.0))
    errs = []
    for fr, legs in enumerate(frames):
        p = fr / N
        reset_pose(rig)
        comp = 0.0
        for s in "lr":
            if legs[s][2]:
                q = (p + (0.0 if s == "l" else 0.5)) % 1.0
                comp += gait.get("compress", 0.0) * math.sin(math.pi * min(1.0, q / gait["stance"]))
        move_pelvis(rig, (0, 0, offs[fr] - comp))
        pre(fr)
        for s in "lr":
            ank, pitch, flat, _ = legs[s]
            Z.leg(s, ank, pitch, flat and pitch <= 0.0)
        g = hold(Z, shafts, wrists, roll=roll)
        errs += [(g[s] - closest_on_line(g[s], *shafts[s])).length for s in "lr"]
        key_body(Z, fr)
    act_fc_copy_first(rig, act, N)
    return act, N, frames, max(errs)


def clip_pull_idle(Z, name, shafts, wrists, seconds=4, lean=7.0, roll=0.0, width=0.0):
    rig = Z.rig
    act = new_action(rig, name)
    N = int(seconds * FPS)
    errs = []
    for fr in range(0, N + 1, 3):
        ph = 2 * math.pi * fr / N
        reset_pose(rig)
        move_pelvis(rig, (0.006 * math.sin(ph), 0, -0.02 - 0.004 * (1 - math.cos(2 * ph))))
        rotate_bone(rig, "pelvis", (1, 0, 0), 2)
        upper_body(Z, lean=lean, breath=1.8 * math.sin(2 * ph), head_pitch=-2 + 2 * math.sin(ph + 1), head_yaw=8 * math.sin(ph * 0.5))
        for s in "lr":
            r = Z.rest[s]
            sx = 1 if s == "l" else -1
            # feet on the same lines as in the pull gaits (width brings those in), so the fade into the stand
            # doesn't slide them sideways
            Z.leg(s, r["ankle"] + Vector((-sx * width, 0.06 if s == "l" else -0.08, 0)), 0.0, True)
        g = hold(Z, shafts, wrists, roll=roll)
        errs += [(g[s] - closest_on_line(g[s], *shafts[s])).length for s in "lr"]
        key_body(Z, fr)
    return act, N, max(errs)


def hand_contact(Z, act, N, shafts, length=(-0.16, 2.2)):
    """Max distance from the grip centre to the shaft segment (tip to rear), every frame of the baked
    action (the glTF exporter samples that same action per frame)."""
    rig = Z.rig
    rig.animation_data.action = act
    worst = 0.0
    for fr in range(N):
        bpy.context.scene.frame_set(fr)
        for s in "lr":
            c = grip_center(Z, s)
            a, d = shafts[s]
            t = max(length[0], min(length[1], (c - a).dot(d)))
            worst = max(worst, (c - (a + d * t)).length)
    rig.animation_data.action = None
    return worst


def clip_serve(Z, name="Serve", seconds=4):
    """Old Xu reaches down to the pot (his left, in front), lifts an egg, offers it, and straightens."""
    rig = Z.rig
    act = new_action(rig, name)
    N = int(seconds * FPS)
    for fr in range(0, N + 1, 2):
        t = fr / N
        g = math.sin(math.pi * min(1.0, t / 0.55)) ** 1.5 if t < 0.55 else 0.0       # reach down and back
        o = math.sin(math.pi * max(0.0, (t - 0.45) / 0.45)) if 0.45 < t < 0.9 else 0.0  # offer forward
        ph = 2 * math.pi * t
        reset_pose(rig)
        move_pelvis(rig, (0.004 * math.sin(ph), 0, -0.012 - 0.02 * g))
        upper_body(Z, lean=4 + 16 * g + 4 * o, breath=1.2 * math.sin(2 * ph), head_pitch=6 * g - 2 * o, head_yaw=10 * g)
        standing_legs(Z)
        hang_arms_side(Z, "r", 2, 12, 0.13)
        sh = Z.head("upperarm_l")
        rest_w = Z.tail("lowerarm_l")
        reach = Vector((0.36, -0.5, 0.55))
        offer = Vector((0.18, -0.42, 1.05))
        w = rest_w.lerp(reach, g)
        w = w.lerp(offer, o)
        Z.arm("l", w, Vector((0.8, 0.4, -0.2)))
        aim_bone(rig, "hand_l", (w - sh).normalized() + Vector((0, -0.4 * o, 0.0)))
        Z.curl(18 + 30 * g)
        Z.key(fr)
    return act, N


# ------------------------------------------------------------------------------------------------ mocap walk
# A captured walk cycle (CMU, people_mocap.py) retargeted onto the MPFB game_engine rig, then cleaned the way a
# game's locomotion pipeline would:
#   - one strike-to-strike cycle from the steadiest stretch, resampled to 30 fps, looped (end residual ramped out)
#     and straightened onto a constant-velocity root, so the game can move the root at v;
#   - trunk, neck and head take the capture's rotations (delta from its T-pose): pelvis rotation and obliquity,
#     thoracic counter-rotation, head bob all come from a real person; trunk lean and head pitch are re-centred
#     on the character's style (the head is stabilised: only part of its pitch variation is kept);
#   - arms aim along the captured bone directions, with swing amplitude and a minimum abduction per costume;
#   - legs: two-bone IK. Planted feet are pinned on a heel / ball pivot that moves back at exactly v (the old
#     procedural foot-plant, now a correction pass); in swing the captured ankle path is used plus a correction
#     blended between the two stances. Stride warping (stride < 1 shortens the step about the pelvis) and the
#     pelvis height comes from the capture's own leg extension, so short strides don't crouch.
MOCAP_BONES = (("pelvis", "Hips"), ("spine_01", "LowerBack"), ("spine_02", "Spine"), ("spine_03", "Spine1"), ("neck_01", "Neck"),
               ("head", "Head"), ("clavicle_l", "LeftShoulder"), ("clavicle_r", "RightShoulder"))


def _m3(a):
    return Matrix([list(r) for r in a])


def set_world_rot(rig, name, R):
    """Give a pose bone the armature-space orientation R @ rest (its head stays where its parent puts it)."""
    pb = rig.pose.bones[name]
    rest = rig.data.bones[name].matrix_local.to_3x3()
    M = (R @ rest).to_4x4()
    M.translation = pb.matrix.translation
    pb.matrix = M
    upd()


def _pitch_fwd(v):
    """Forward pitch (deg) of a mostly-vertical vector: + = top forward (-Y)."""
    return math.degrees(math.atan2(-v[1], v[2]))


def mocap_cycle(Z, src, f0=None, f1=None, stride=1.0, cadence=1.0, width=1.0, step=None, min_cycle=0.75):
    """Resample, straighten, loop and scale one captured gait cycle. Returns a dict of per-frame arrays."""
    import numpy as np
    import people_mocap as MC
    b = MC.BVH(MC.path(src))
    if f0 is None:
        f0, f1 = MC.cycle_window(b, min_cycle=min_cycle)
    dt = b.dt
    T_src = (f1 - f0) * dt
    T = T_src / cadence
    N = int(round(T * FPS))
    T = N / FPS
    hips = b.pos("Hips")
    d = hips[f1, :2] - hips[f0, :2]
    yaw = math.atan2(d[0], -d[1])
    c, s = math.cos(-yaw), math.sin(-yaw)
    Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    v_src = float(np.linalg.norm(d)) / T_src
    # the deltas below assume the BVH's frame-0 T-pose faces +Z (cgspeed's convention): check it
    tp = b.pos("LeftUpLeg")[0] - b.pos("RightUpLeg")[0]
    tyaw = math.degrees(math.atan2(tp[1], tp[0]))
    if abs(tyaw) > 5:
        print(f"MOCAP WARNING {src}: the T-pose is yawed {tyaw:.1f} deg; trunk and head will be turned by that much")
    # scale: our leg (thigh + calf) over the actor's
    leg_src = float(np.linalg.norm(b.offset[b.j("LeftLeg")]) + np.linalg.norm(b.offset[b.j("LeftFoot")])) * MC.UNIT
    k = sum(Z.L["l"]) / leg_src
    _, _, floor = MC.contacts(b, "Left")
    def sample(name, kind):
        out = []
        for i in range(N + 1):
            ft = f0 + (f1 - f0) * i / N
            a = int(math.floor(ft))
            w = ft - a
            a2 = min(a + 1, b.nf - 1)
            if kind == "p":
                p = (b.pos(name)[a] * (1 - w) + b.pos(name)[a2] * w) if name in b.idx else None
                out.append(p)
            else:
                qa = _m3(b.rotm(name)[a]).to_quaternion()
                qb = _m3(b.rotm(name)[a2]).to_quaternion()
                out.append(qa.slerp(qb, w))
        return out
    pts = {}
    origin = np.array([hips[f0, 0], hips[f0, 1], floor])
    names_p = ("Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase",
               "LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "LeftFingerBase", "RightFingerBase",
               "Neck", "Head", "LowerBack", "Spine1")
    for n in names_p:
        arr = np.array(sample(n, "p"))
        arr = (arr - origin) @ Rz.T
        # straighten onto the constant-velocity root (walking along -Y: clip y = world y + v t)
        tt = np.arange(N + 1) / N * T_src
        arr[:, 1] += v_src * tt
        pts[n] = arr
    hj = b.idx["Head"]
    he = []
    for i in range(N + 1):
        ft = f0 + (f1 - f0) * i / N
        a = int(ft)
        he.append(b.endP[hj][a])
    he = (np.array(he) - origin) @ Rz.T
    he[:, 1] += v_src * np.arange(N + 1) / N * T_src
    pts["HeadEnd"] = he
    # loop: ramp out the end-minus-start residual
    for n, arr in pts.items():
        e = arr[N] - arr[0]
        arr -= np.outer(np.arange(N + 1) / N, e)
        pts[n] = arr[:N]
    # centre the pelvis laterally and fore-aft on the rest pelvis
    rest_hip = (Z.rest["l"]["hip"] + Z.rest["r"]["hip"]) / 2
    hipc = (pts["LeftUpLeg"] + pts["RightUpLeg"]) / 2
    off = np.array([hipc[:, 0].mean(), hipc[:, 1].mean(), 0.0])
    for n in pts:
        pts[n] = (pts[n] - off) * k + np.array([rest_hip.x, rest_hip.y, 0.0])
    hipc = (pts["LeftUpLeg"] + pts["RightUpLeg"]) / 2
    # stride warping (fore-aft offsets of the legs about the hip centre) and step width (a factor, or an absolute
    # target in m between the ankle lines)
    # leg extension of the unwarped capture (the pelvis height keeps it after a stride warp)
    ext = {s: np.linalg.norm(pts[side + "UpLeg"] - pts[side + "Foot"], axis=1) / sum(Z.L[s]) for s, side in (("l", "Left"), ("r", "Right"))}
    # Lateral changes are made about the cycle's mean centre line, never the swaying hips (scaling about the
    # per-frame hips dragged the planted foot sideways with the sway and threw the swing foot outward)
    cx = float(hipc[:, 0].mean())
    for n in ("LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"):
        rel = pts[n] - hipc
        rel[:, 1] *= stride
        pts[n] = hipc + rel
        pts[n][:, 0] = cx + (pts[n][:, 0] - cx) * width
    if step:
        # step width: shift each leg's line out (or in) by a constant, so the gap between the ankle lines is `step`
        sw = float(np.median(pts["LeftFoot"][:, 0]) - np.median(pts["RightFoot"][:, 0]))  # signed: crossed feet < 0
        d = (step - sw) / 2
        for side, sg in (("Left", 1.0), ("Right", -1.0)):
            for n in (side + "Leg", side + "Foot", side + "ToeBase"):
                pts[n][:, 0] += sg * d
    rots = {}
    q0 = {}
    RzM = _m3(Rz)
    for _, n in MOCAP_BONES:
        qs = sample(n, "q")
        R0 = _m3(b.rotm(n)[0])  # the T-pose
        Rs = [RzM @ q.to_matrix() @ R0.inverted() for q in qs]
        # loop the rotations too
        qe = (Rs[N] @ Rs[0].inverted()).to_quaternion()
        out = []
        for i in range(N):
            corr = Quaternion().slerp(qe, i / N).inverted()
            out.append(corr.to_matrix() @ Rs[i])
        rots[n] = out
    v = v_src * k * stride * cadence
    # contacts (on the source, resampled)
    hd, td, _ = MC.contacts(b, "Left")
    cont = {}
    for s, side in (("l", "Left"), ("r", "Right")):
        h, t, _ = MC.contacts(b, side)
        cc = h | t
        cont[s] = one_stance([bool(cc[int(round(f0 + (f1 - f0) * i / N))]) for i in range(N)])
    return dict(N=N, T=T, v=v, k=k, pts=pts, rots=rots, contact=cont, ext=ext, v_src=v_src, src=src, f0=f0, f1=f1)


def one_stance(c, gap=5):
    """A walking foot has one stance per cycle: close short gaps (a real swing lasts >= 0.35 s, 10+ frames), keep
    the longest (cyclic) contact run."""
    N = len(c)
    c = list(c)
    runs = sum(1 for i in range(N) if c[i] and not c[i - 1])
    if runs > 1:
        print(f"STANCE {runs} contact runs in the capture's cycle: bridging gaps <= {gap} frames, keeping the longest")
    for i in range(N):  # close gaps of <= gap frames
        if not c[i]:
            for g in range(1, gap + 1):
                if c[i - 1] and c[(i + g) % N] and all(not c[(i + k) % N] for k in range(g)):
                    for k in range(g):
                        c[(i + k) % N] = True
                    break
    best, run = None, None
    starts = [i for i in range(N) if c[i] and not c[i - 1]]
    for st in starts:
        n = 0
        while c[(st + n) % N] and n < N:
            n += 1
        if best is None or n > best[1]:
            best = (st, n)
    out = [False] * N
    if best:
        for k in range(best[1]):
            out[(best[0] + k) % N] = True
    return out


def clip_mocap(Z, name, src, f0=None, f1=None, stride=1.0, cadence=1.0, width=1.0, step=None, lift=1.0, lean=3.0, head=-3.0, head_keep=0.35, arm=1.0,
               abduct=11.0, toe_out=5.0, trunk=1.0, min_cycle=0.75, heel_max=18.0, toe_min=-40.0, ext_max=0.997, elbow=0.0, curl=16, key_fn=None, neck=None,
               roll_keep=0.25):
    """Bake a retargeted, foot-planted walk cycle into an action. Returns (action, N, info).
    neck: forward tilt of the neck from vertical (deg) to hold; None keeps the capture's. Some captured walkers
    carry the head far ahead of the chest (woman_a's 142_13: 53 deg, against about 25 standing).
    roll_keep: how much of the head's sideways tilt to keep. The captures carry it tilted (woman_b's walk 12 deg
    the whole way, jacket_a's 9, woman_a's swinging 2-12); standing, everyone holds the head level."""
    import numpy as np
    rig = Z.rig
    C = mocap_cycle(Z, src, f0, f1, stride, cadence, width, step, min_cycle)
    N, v, P = C["N"], C["v"], C["pts"]
    if trunk != 1.0:
        # restrained hips and trunk (gowns): scale each rotation's swing about its cycle mean
        for n in ("Hips", "LowerBack", "Spine", "Spine1"):
            qs = [m.to_quaternion() for m in C["rots"][n]]
            mq = qs[0].copy()
            acc = Vector((0, 0, 0, 0))
            for q in qs:
                if q.dot(mq) < 0:
                    q.negate()
                acc += Vector(q)
            mq = Quaternion(acc.normalized())
            C["rots"][n] = [mq.slerp(q, trunk).to_matrix() for q in qs]
    act = new_action(rig, name)
    # --- trunk lean / head pitch re-centred (measured on the capture)
    tv = P["Neck"] - P["Hips"]
    lean_src = np.degrees(np.arctan2(-tv[:, 1], tv[:, 2])).mean()
    hv = P["HeadEnd"] - P["Head"]
    hp_src = np.degrees(np.arctan2(-hv[:, 1], hv[:, 2]))
    hp_rel = hp_src - hp_src.mean()
    dlean = lean - lean_src
    # --- arm directions (mean over the cycle, for the swing amplitude)
    def dirs(a, b_):
        dd = P[b_] - P[a]
        return dd / np.linalg.norm(dd, axis=1, keepdims=True)
    arms = {}
    for s, side in (("l", "Left"), ("r", "Right")):
        for seg, (a, b_) in (("ua", (side + "Arm", side + "ForeArm")), ("la", (side + "ForeArm", side + "Hand")), ("ha", (side + "Hand", side + "FingerBase"))):
            dd = dirs(a, b_)
            m = dd.mean(0)
            dd = m + (dd - m) * arm
            arms[s + seg] = dd / np.linalg.norm(dd, axis=1, keepdims=True)
    # --- feet: pitch from the capture (relative to flat stance), contacts, pinned pivots
    feet = {}
    for s, side in (("l", "Left"), ("r", "Right")):
        r = Z.rest[s]
        sx = 1 if s == "l" else -1
        yawm = Matrix.Rotation(math.radians(sx * toe_out), 3, "Z")
        FR = lambda p_, _y=yawm: _y @ Rx(-p_)  # the foot's whole orientation (set exactly, roll included, below)
        fv = P[side + "ToeBase"] - P[side + "Foot"]
        pitch = np.degrees(np.arctan2(fv[:, 2], -fv[:, 1]))
        con = C["contact"][s]
        flat = [pitch[i] for i in range(N) if con[i]]
        base = float(np.median(flat)) if flat else float(np.median(pitch))
        pitch = np.clip(pitch - base, toe_min, heel_max)
        # a dead zone so the foot lies flat in mid-stance
        pitch = np.where(np.abs(pitch) < 1.5, 0.0, pitch - np.sign(pitch) * 1.5)
        ank_src = P[side + "Foot"].copy()
        # height: flat-stance ankle at the rest ankle height
        zs = [ank_src[i, 2] for i in range(N) if con[i] and pitch[i] == 0.0] or [ank_src[:, 2].min()]
        ank_src[:, 2] += r["ankle"].z - float(np.median(zs))
        heel_off = r["heel"] - r["ankle"]
        ball_off = r["ball"] - r["ankle"]
        hb = yawm @ Vector((ball_off.x - heel_off.x, ball_off.y - heel_off.y, 0.0))
        # stance intervals (cyclic)
        starts = [i for i in range(N) if con[i] and not con[i - 1]]
        pins = [None] * N
        prog = [0.0] * N  # how far through its stance each planted frame is
        for st in starts:
            idx = []
            i = st
            while con[i % N] and len(idx) < N:
                idx.append(i)
                i += 1
            # heel-equivalent anchor: where our heel (heel phase) or ball (toe phase, shifted back by the
            # heel-to-ball offset) would be, unwound by the root motion
            anc = []
            for u in idx:
                f = u % N
                a = Vector(ank_src[f])
                if pitch[f] >= 0:
                    p_ = a + FR(pitch[f]) @ heel_off
                else:
                    p_ = a + FR(pitch[f]) @ ball_off - hb
                anc.append(Vector((p_.x, p_.y - v * u / FPS, 0.0)))
            A = sum(anc, Vector()) / len(anc)
            for j, u in enumerate(idx):
                prog[u % N] = j / max(1, len(idx) - 1)
            for u in idx:
                f = u % N
                hp = Vector((A.x, A.y + v * u / FPS, 0.0))
                if pitch[f] >= 0:
                    pins[f] = ("heel", hp)
                else:
                    pins[f] = ("ball", hp + hb)
        ank = [None] * N
        for f in range(N):
            if pins[f]:
                kind, pv = pins[f]
                ank[f] = pv - FR(pitch[f]) @ (heel_off if kind == "heel" else ball_off)
        if not any(pins) or all(pins):
            raise RuntimeError(f"clip_mocap {name} ({src}): foot {s} has {'no stance' if not any(pins) else 'no swing'} after contact clean-up; "
                               "check the cycle window / cadence")
        feet[s] = dict(ank=ank, pitch=pitch, pins=pins, con=con, src=ank_src, FR=FR, off=dict(heel=heel_off, ball=ball_off), prog=prog, hb=hb,
                       tip=r["toe"] - r["ankle"], pitch0=pitch.copy())
    # knee poles from the capture
    poles = {}
    for s, side in (("l", "Left"), ("r", "Right")):
        hip = (P[side + "UpLeg"])
        mid = (hip + P[side + "Foot"]) / 2
        poles[s] = P[side + "Leg"] - mid
    ext = C["ext"]
    hipc = (P["LeftUpLeg"] + P["RightUpLeg"]) / 2

    def hips_at(f):
        """Thigh heads with the pelvis posed (capture rotation) and its centre on the capture's (scaled) hips."""
        reset_pose(rig)
        set_world_rot(rig, "pelvis", C["rots"]["Hips"][f])
        cur = (Z.head("thigh_l") + Z.head("thigh_r")) / 2
        w = Vector(hipc[f]) - cur
        return w, {s: Z.head(f"thigh_{s}") + w for s in "lr"}

    def zroom(hip, a, e, L):
        hz = math.hypot(hip.x - a.x, hip.y - a.y)
        return a.z + math.sqrt(max(0.0, (e * L) ** 2 - hz * hz)) - hip.z

    H = [hips_at(f) for f in range(N)]
    # pelvis height: the capture's own rise and fall (scaled), shifted as a whole so the stance legs keep the
    # capture's mean extension (a warped, shorter stride raises the pelvis instead of crouching)
    es = []
    for f in range(N):
        w, hips = H[f]
        st = [zroom(hips[s], feet[s]["ank"][f], min(ext[s][f], ext_max), sum(Z.L[s])) for s in "lr" if feet[s]["pins"][f]]
        if st:
            es.append(min(st))
    # (averaged over the frames with a foot down: a run spends half its cycle in the air)
    shift = sum(es) / max(1, len(es))
    # a stance leg that can't reach at that height rolls further onto the ball (trailing foot) or lifts its toes
    # (leading heel) before the pelvis is lowered: the pivot stays pinned, so the foot never slides
    for f in range(N):
        w, hips = H[f]
        for s in "lr":
            Fd = feet[s]
            pin = Fd["pins"][f]
            if not pin:
                continue
            Lg = sum(Z.L[s])
            hip = hips[s] + Vector((0, 0, shift))
            kind, pv = pin
            p0 = float(Fd["pitch"][f])
            if kind == "heel" and Fd["prog"][f] > 0.4:
                # late in the stance the foot rolls onto the ball (the heel lifts); toes-up only helps a fresh heel
                off0 = Fd["off"]["heel"]
                if (hip - (pv - Fd["FR"](p0) @ off0)).length / Lg > ext_max:
                    kind, pv, p0 = "ball", pv + Fd["hb"], min(p0, 0.0)
                    Fd["pins"][f] = (kind, pv)
            off = Fd["off"][kind]
            def reach(pp):
                return (hip - (pv - Fd["FR"](pp) @ off)).length / Lg
            if reach(p0) <= ext_max:
                Fd["pitch"][f] = p0
                Fd["ank"][f] = pv - Fd["FR"](p0) @ off
                continue
            lo, hi = (p0, -60.0) if kind == "ball" else (p0, heel_max + 10.0)
            if reach(hi) > ext_max:
                pp = hi
            else:
                for _ in range(24):
                    mid = (lo + hi) / 2
                    if reach(mid) > ext_max:
                        lo = mid
                    else:
                        hi = mid
                pp = hi
            Fd["pitch"][f] = pp
            Fd["ank"][f] = pv - Fd["FR"](pp) @ off
    # once a foot has rolled onto its ball it stays there and only rolls further (no flicker back to the heel)
    for s in "lr":
        Fd = feet[s]
        pins = Fd["pins"]
        for st in [i for i in range(N) if pins[i] and not pins[i - 1]]:
            rolled, last = False, 0.0
            u = st
            while pins[u % N] and u < st + N:
                f = u % N
                kind, pv = pins[f]
                if kind == "ball" and (rolled or Fd["prog"][f] > 0.4):  # (a toe-first touch-down isn't a roll)
                    if rolled:
                        Fd["pitch"][f] = min(float(Fd["pitch"][f]), last)
                    rolled = True
                elif rolled:
                    pins[f] = ("ball", pv + Fd["hb"])
                    Fd["pitch"][f] = min(float(Fd["pitch"][f]), last, 0.0)
                if pins[f][0] == "ball":
                    last = float(Fd["pitch"][f])
                    Fd["ank"][f] = pins[f][1] - Fd["FR"](last) @ Fd["off"]["ball"]
                u += 1
    # swing: the captured ankle path plus a correction (position and pitch) blended between the two stances
    for s in "lr":
        Fd = feet[s]
        ank, pitch, pins = Fd["ank"], Fd["pitch"], Fd["pins"]
        corr = [None] * N
        pc = [0.0] * N
        for f in range(N):
            if pins[f]:
                corr[f] = ank[f] - Vector(Fd["src"][f])
                pc[f] = pitch[f] - Fd["pitch0"][f]
        for f in range(N):
            if pins[f]:
                continue
            a = f
            while corr[a % N] is None:
                a -= 1
            bb = f
            while corr[bb % N] is None:
                bb += 1
            t = smooth((f - a) / (bb - a))
            pitch[f] = Fd["pitch0"][f] + pc[a % N] * (1 - t) + pc[bb % N] * t
            ank[f] = Vector(Fd["src"][f]) + corr[a % N].lerp(corr[bb % N], t)
            if lift != 1.0:
                # a lower swing (gowns, skirts): less knee and hip flexion, the foot skims the ground
                base = Z.rest[s]["ankle"].z + corr[a % N].z * (1 - t) + corr[bb % N].z * t
                ank[f].z = base + (ank[f].z - base) * lift
                pitch[f] *= 0.5 + 0.5 * lift
            # never below the ground: lift if the heel / ball / toe tip would dip
            low = min((ank[f] + Fd["FR"](pitch[f]) @ o).z for o in (Fd["off"]["heel"], Fd["off"]["ball"], Fd["tip"]))
            if low < 0.012:
                ank[f].z += 0.012 - low
            if os.environ.get("MOCAP_DEBUG"):
                print(f"SW {s} f={f} pitch={pitch[f]:.1f} ank=({ank[f].x:.3f},{ank[f].y:.3f},{ank[f].z:.3f}) low={low:.3f}")
    # lowered only where a stance leg would still over-straighten; smoothed (cyclic, 3 taps). A swing leg that
    # can't reach lifts its foot instead (below), so a low, short gown step never drags the pelvis down.
    zs, lim = [], []
    for f in range(N):
        w, hips = H[f]
        zmax = min([zroom(hips[s], feet[s]["ank"][f], ext_max, sum(Z.L[s])) for s in "lr" if feet[s]["pins"][f]] or [1.0])
        zs.append(w.z + min(shift, zmax))
        lim.append(w.z + zmax)
    if os.environ.get("MOCAP_DEBUG"):
        print("PZ shift", round(shift, 4), [round(z, 3) for z in zs])
        for f in range(N):
            w, hips = H[f]
            print("EXT", f, " ".join(f"{s}:src={ext[s][f]:.3f} pin={'-' if not feet[s]['pins'][f] else feet[s]['pins'][f][0]} p={feet[s]['pitch'][f]:.0f} "
                  f"ours={(hips[s] + Vector((0, 0, zs[f] - w.z)) - feet[s]['ank'][f]).length / sum(Z.L[s]):.3f} dy={feet[s]['ank'][f].y - Vector(feet[s]['src'][f]).y:+.3f}" for s in "lr"))
    sm = [(zs[i - 1] + 2 * zs[i] + zs[(i + 1) % N]) / 4 for i in range(N)]
    zoff = [Vector((H[i][0].x, H[i][0].y, min(sm[i], lim[i]))) for i in range(N)]
    for s in "lr":
        Lg = sum(Z.L[s]) * ext_max
        for f in range(N):
            if feet[s]["pins"][f]:
                continue
            hip = H[f][1][s] + Vector((0, 0, zoff[f].z - H[f][0].z))
            a = feet[s]["ank"][f]
            hz = math.hypot(hip.x - a.x, hip.y - a.y)
            if (hip - a).length > Lg and hz < Lg:
                a.z = hip.z - math.sqrt(Lg * Lg - hz * hz)
    worst_ext = 0.0
    for f in range(N):
        reset_pose(rig)
        R = C["rots"]
        tilt = Matrix.Rotation(math.radians(dlean), 3, "X")
        set_world_rot(rig, "pelvis", R["Hips"][f])
        move_pelvis(rig, zoff[f])
        set_world_rot(rig, "spine_01", Matrix.Rotation(math.radians(dlean / 3), 3, "X") @ R["LowerBack"][f])
        set_world_rot(rig, "spine_02", Matrix.Rotation(math.radians(dlean * 2 / 3), 3, "X") @ R["Spine"][f])
        set_world_rot(rig, "spine_03", tilt @ R["Spine1"][f])
        set_world_rot(rig, "neck_01", tilt @ R["Neck"][f])
        set_world_rot(rig, "head", tilt @ R["Head"][f])
        if neck is not None:  # bring the neck up to the wanted tilt; the head is levelled after, as for everyone
            rotate_bone(rig, "neck_01", (1, 0, 0), neck - _pitch_fwd(Z.tail("neck_01") - Z.head("neck_01")))
        # head: stabilised pitch (style + a part of the captured nod), yaw/roll as captured
        hd = Z.tail("head") - Z.head("head")
        rest_hd = rig.data.bones["head"].tail_local - rig.data.bones["head"].head_local
        want = _pitch_fwd(rest_hd) - head + head_keep * hp_rel[f]
        dp = want - _pitch_fwd(hd)
        nk = 0.0 if neck is not None else 0.4  # with the neck held, the head alone levels the gaze
        rotate_bone(rig, "neck_01", (1, 0, 0), dp * nk)
        rotate_bone(rig, "head", (1, 0, 0), dp * (1 - nk))
        if roll_keep < 1.0:  # level the head side to side (about the forward axis), keeping a little of the sway
            side = rig.pose.bones["head"].matrix.to_3x3().col[0].normalized()
            r = math.degrees(math.asin(max(-1.0, min(1.0, side.z))))
            rotate_bone(rig, "head", (0, 1, 0), r * (1 - roll_keep))
        for s in "lr":
            sx = 1 if s == "l" else -1
            set_world_rot(rig, f"clavicle_{s}", R["LeftShoulder" if s == "l" else "RightShoulder"][f])
            ua = Vector(arms[s + "ua"][f])
            # minimum abduction (frontal plane), so sleeves clear the jacket / gown
            a = math.degrees(math.atan2(sx * ua.x, -ua.z))
            Rab = Matrix.Rotation(math.radians(-sx * (abduct - a)), 3, "Y") if a < abduct else Matrix.Identity(3)
            aim_bone(rig, f"upperarm_{s}", Rab @ ua)
            la = Rab @ Vector(arms[s + "la"][f])
            if elbow:
                la = Matrix.Rotation(math.radians(elbow), 3, Rab @ Vector((1, 0, 0))) @ la
            aim_bone(rig, f"lowerarm_{s}", la)
            # wrist: straight with a touch of flexion (the capture's hand segment is too short to trust)
            aim_bone(rig, f"hand_{s}", (la.normalized() + Vector((0, -0.06, 0))).normalized())
        for s in "lr":
            sx = 1 if s == "l" else -1
            Fd = feet[s]
            pitch = float(Fd["pitch"][f])
            ank = Fd["ank"][f]
            pole = Vector(poles[s][f]).normalized() + Vector((0.08 * sx, 0, 0))
            r = Z.rest[s]
            yawm = Matrix.Rotation(math.radians(sx * toe_out), 3, "Z")
            pin = Fd["pins"][f]
            toe_flat = pin is not None and pin[0] == "ball"
            for it in range(3 if pin else 1):
                Z.two_bone(f"thigh_{s}", f"calf_{s}", ank, pole, Z.L[s])
                set_world_rot(rig, f"foot_{s}", yawm @ Rx(-pitch))
                set_world_rot(rig, f"ball_{s}", yawm if toe_flat else yawm @ Rx(-pitch))
                if pin:
                    # correction pass: measure where the pivot really is and move the ankle target by the error
                    Mr = rig.data.bones[f"foot_{s}"].matrix_local
                    got = rig.pose.bones[f"foot_{s}"].matrix @ (Mr.inverted() @ r[pin[0]])
                    err = pin[1] - got
                    if err.length < 2e-4:
                        break
                    ank = ank + err
            hip = Z.head(f"thigh_{s}")
            worst_ext = max(worst_ext, (ank - hip).length / sum(Z.L[s]))
            if os.environ.get("MOCAP_DEBUG") and pin:
                Mr = rig.data.bones[f"foot_{s}"].matrix_local
                got = rig.pose.bones[f"foot_{s}"].matrix @ (Mr.inverted() @ r[pin[0]])
                print(f"DBG {s} f={f} {pin[0]} pitch={pitch:.1f} pin=({pin[1].x:.3f},{pin[1].y:.3f},{pin[1].z:.3f}) err={(pin[1] - got).length * 1000:.1f}mm ext={(ank - hip).length / sum(Z.L[s]):.4f}")
        Z.curl(curl)
        if key_fn:
            key_fn(Z, f)
        else:
            Z.key(f)
    Z.lag_panels(N)
    act_fc_copy_first(rig, act, N)
    stance = {s: sum(feet[s]["con"]) / N for s in "lr"}
    # per-frame planted flags (the game's foot lock reads them): "1" = that foot is pinned in this frame
    contact = {s: "".join("1" if feet[s]["pins"][f] else "0" for f in range(N)) for s in "lr"}
    info = dict(src=src, contact=contact, f0=C["f0"], f1=C["f1"], v=round(v, 3), T=round(C["T"], 3), N=N, k=round(C["k"], 3), v_src=round(C["v_src"], 3),
                stride=stride, cadence=cadence, step=step, lift=lift, trunk=trunk, stance=stance, lean_src=round(float(lean_src), 1), max_ext=round(worst_ext, 4))
    print("MOCAP", name, {k: v for k, v in info.items() if k != "contact"})
    return act, N, info
