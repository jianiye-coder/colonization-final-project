"""Clips for the Nanking Road crowd: hand-keyed poses (as in chen.py: bones aimed in armature space) with
an analytic two-bone IK for legs and arms.

Gait: each foot is planted on a pivot (heel, then ball) that moves backwards at exactly the root speed v,
so when the game moves the root at v the planted foot stays put. The pelvis height comes from leg reach
(the leg never over-straightens), which also gives the natural rise and fall of a walk.
MPFB axes: the human faces -Y, +X is his left, Z up.
"""
import math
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


class Poser:
    """Rest data + pose helpers for one MPFB game_engine rig."""

    def __init__(self, P):
        self.P = P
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
            self.rest[s] = dict(ankle=ank, ball=Vector((ball.x, ball.y, 0.0)), heel=Vector((ank.x, heel_y, 0.0)),
                                foot_dir=(ft.tail_local - ft.head_local).normalized(), ball_dir=(ba.tail_local - ba.head_local).normalized(),
                                hip=th.head_local.copy())
            self.L[s] = (th.length, ca.length)
            ua, la = B[f"upperarm_{s}"], B[f"lowerarm_{s}"]
            self.L["arm_" + s] = (ua.length, la.length)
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
        r = self.rest[s]
        aim_bone(self.rig, f"foot_{s}", Rx(-pitch) @ r["foot_dir"])
        aim_bone(self.rig, f"ball_{s}", r["ball_dir"] if toe_flat else Rx(-pitch) @ r["ball_dir"])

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

    def key(self, frame):
        for pb in self.rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
        self.rig.pose.bones["pelvis"].keyframe_insert("location", frame=frame, group="pelvis")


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
                    piv = Vector((x, r["ball"].y + y_strike + dy, 0.0))
                    ank = Z.ankle_from_pivot(s, "ball", piv, pitch)
                    legs[s] = (ank, pitch, True, ("ball", piv))
            else:
                t = (q - stance) / (1 - stance)
                a_off = Z.ankle_from_pivot(s, "ball", Vector((x, r["ball"].y + y_strike + v * T * stance, 0.0)), toe_pitch)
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
                            y_center=gait.get("y_center", 0.0))

    def pre(fr, pre=False):
        p = fr / N
        rotate_bone(rig, "pelvis", (1, 0, 0), 4)  # with lean 13: trunk (pelvis→neck) 15° forward, measured
        upper_body(Z, yaw=3 * math.sin(2 * math.pi * p), lean=lean, head_pitch=-4)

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


def clip_pull_idle(Z, name, shafts, wrists, seconds=4, lean=7.0, roll=0.0):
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
            Z.leg(s, r["ankle"] + Vector((sx * 0.02, 0.06 if s == "l" else -0.08, 0)), 0.0, True)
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
