"""Build the Nanking Road crowd (30 May 1925) as single-mesh MPFB2 people. All are composite characters.

Run one or more variants (each in its own Blender process is fastest):
  /opt/homebrew/bin/blender --background --factory-startup --python blender/people_build.py -- <variant>[,<variant>...] [--sheets]
  sh scripts/compress-models.sh   (then compress public/models/people/*.glb, see docs/people-notes.md)

Outputs public/models/people/<variant>.glb, previews + per-variant json in assets-src/people_tmp/prev/, and a line
`PEOPLE <variant> ...` plus `DRIFT` / `CONTACT` / `GOWN` measurements on stdout.
Clothing follows docs/research/architecture-1925.md §7.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import people_lib as L  # noqa: E402
from garment_finish import extend_jacket, fit_waistband
import people_anim as A  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WHICH = argv[0].split(",") if argv else ["jacket_a"]
SHEETS = "--sheets" in argv
OUT = os.environ.get("PEOPLE_OUT") or os.path.join(L.ROOT, "public", "models", "people")  # PEOPLE_OUT: trial builds
PREV = os.environ.get("PEOPLE_PREV") or os.path.join(L.ROOT, "assets-src", "people_tmp", "prev")  # raw previews + measurements (untracked)
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)
MH = L.MH

SKIN = {
    "young_asian": os.path.join(MH, "skins/young_asian_male/young_lightskinned_male_diffuse3.png"),
    "middle_asian": os.path.join(MH, "skins/middleage_asian_male/middleage_lightskinned_male_diffuse2.png"),
    "old_asian": os.path.join(MH, "skins/old_asian_male/old_lightskinned_male_diffuse2.png"),
    "young_asian_f": os.path.join(MH, "skins/young_asian_female/young_lightskinned_female_diffuse3.png"),
    "middle_asian_f": os.path.join(MH, "skins/middleage_asian_female/middleage_lightskinned_female_diffuse2.png"),
    "young_cauc": os.path.join(MH, "skins/young_caucasian_male/young_lightskinned_male_diffuse.png"),
    "middle_cauc": os.path.join(MH, "skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png"),
}
ASIAN = {"asian": 1.0, "caucasian": 0.0, "african": 0.0}
CAUC = {"asian": 0.0, "caucasian": 1.0, "african": 0.0}
# hairlines: (angle from the face, z offset from the eyes)
CROP = [(0.0, 0.07), (0.6, 0.062), (0.96, 0.03), (1.4, -0.004), (1.92, -0.02), (2.6, -0.065), (math.pi, -0.075)]
SHAVED = [(0.0, 0.085), (0.6, 0.075), (0.96, 0.045), (1.4, 0.01), (1.92, -0.01), (2.6, -0.055), (math.pi, -0.065)]
PARTED = [(0.0, 0.066), (0.6, 0.06), (0.96, 0.03), (1.4, -0.006), (1.92, -0.022), (2.6, -0.07), (math.pi, -0.08)]

# walk parameters (speed is what the game must move the root at; stride from the IK gait)
GAIT = {
    "walk": dict(v=1.15, T=1.08, stance=0.62, lift=0.06),
    "shuffle": dict(v=0.64, T=1.12, stance=0.66, lift=0.032, arm=0.3, yaw=3.0, heel=6.0, toe=-20.0, ux=0.27),
    "skirt": dict(v=0.84, T=1.02, stance=0.64, lift=0.035, arm=0.35, yaw=3.0, heel=6.0, toe=-22.0, ux=0.16),
    "stroll": dict(v=1.0, T=1.12, stance=0.63, lift=0.05, arm=0.4),
}
# captured walks (CMU mocap, blender/people_mocap.py) per variant: clip name -> people_anim.clip_mocap arguments.
# The speed each clip must be played at comes out of the retarget (actor's speed x leg-length ratio x stride x cadence).
# --gait=proc builds the old procedural Walk instead (for comparisons).
MOCAP = {
    # carter: a brisk working walk; WalkB (for the tinted twin) a different actor
    "jacket_a": {"Walk": dict(src="07_01", lean=4.0, arm=0.8, abduct=12.0, cadence=0.95),
                 "WalkB": dict(src="39_01", lean=3.0, arm=0.75, abduct=12.0, cadence=0.9, step=0.11),
                 # Run (Story.tsx: the crowd fleeing the volley): a frightened jog, arms working, leaning in
                 "Run": dict(min_cycle=0.5, src="02_03", lean=9.0, head=-1.0, arm=0.95, abduct=14.0, step=0.11)},
    "jacket_b": {"Walk": dict(src="16_15", lean=3.0, arm=1.0, abduct=12.0),
                 "WalkB": dict(src="35_01", lean=4.0, arm=0.8, abduct=12.0, stride=0.85, cadence=0.92),
                 "Run": dict(min_cycle=0.5, src="16_35", lean=9.0, head=-1.0, arm=1.0, abduct=14.0, step=0.11)},
    "western_a": {"Walk": dict(src="35_01", lean=2.0, arm=1.0, abduct=10.0, cadence=0.93)},
    "western_b": {"Walk": dict(src="82_09", lean=1.0, arm=0.9, abduct=11.0, step=0.10)},
    # long gowns: short, low steps, restrained hips; the cloth hangs from skirt panels (people_lib.skirt(panels=))
    "gown_a": {"Walk": dict(src="82_11", stride=0.7, lift=0.6, abduct=13.0, step=0.10, lean=1.0, trunk=0.7),
               "Run": dict(min_cycle=0.5, src="16_36", stride=0.66, lift=0.62, abduct=15.0, step=0.11, lean=8.0, head=-1.0, trunk=0.8)},
    "gown_b": {"Walk": dict(src="82_11", stride=0.7, lift=0.6, abduct=13.0, step=0.10, lean=1.0, trunk=0.7),
               "WalkB": dict(src="142_13", stride=0.72, lift=0.6, abduct=13.0, step=0.10, lean=2.0, trunk=0.7, cadence=1.2),
               "Run": dict(min_cycle=0.5, src="16_36", stride=0.66, lift=0.62, abduct=15.0, step=0.11, lean=8.0, head=-1.0, trunk=0.8)},
    "woman_a": {"Walk": dict(src="142_13", stride=0.8, lift=0.6, step=0.07, cadence=1.25, lean=1.0, arm=0.8, abduct=12.0, neck=24.0),  # the capture pokes the head forward (53 deg)
                "Run": dict(min_cycle=0.5, src="16_36", stride=0.72, lift=0.8, step=0.08, lean=7.0, head=-1.0, arm=0.85, abduct=13.0, trunk=0.85)},
    "woman_b": {"Walk": dict(src="82_11", stride=0.9, step=0.08, lean=2.0, arm=0.85, abduct=12.0),
                "Run": dict(min_cycle=0.5, src="16_35", stride=0.85, step=0.09, lean=8.0, head=-1.0, arm=0.9, abduct=13.0)},
}
# Tempo (Jenny, 28 Oct: the street felt slow): everyone a little brisker, re-baked so the planted feet still move with
# the ground. A faster walk is longer steps *and* quicker ones (v = stride x cadence), so split the increase between
# them: walkers x1.20, the long gowns and the girl's skirt x1.16 (still the slowest on the street).
TEMPO = {"walk": (1.09, 1.10), "robe": (1.07, 1.085)}  # (stride, cadence)
# and per person, so that everyone ends up brisker than the street Jenny saw (whose clips were also playing at
# 80% speed): walkers >= +15% over their old speeds, the gowns and the girl's skirt about +10-15%
TEMPO_EXTRA = {"jacket_b": 1.10, "western_b": 1.15, "woman_b": 1.20, "gown_a": 1.12, "gown_b": 1.12, "woman_a": 1.09}
for _name, _clips in MOCAP.items():
    _st, _ca = TEMPO["robe" if _name.startswith("gown") or _name == "woman_a" else "walk"]
    _x = math.sqrt(TEMPO_EXTRA.get(_name, 1.0))
    _st, _ca = _st * _x, _ca * _x
    for _cn, _kw in _clips.items():
        if _cn == "Run":
            continue  # runs play at their captured pace
        _kw["stride"] = round(_kw.get("stride", 1.0) * _st, 4)
        _kw["cadence"] = round(_kw.get("cadence", 1.0) * _ca, 4)
PROC = "--gait=proc" in argv


# ------------------------------------------------------------------------------------------------ variants
def cloth(P, key, color, slot, noise=0.07, size=128, grain=8, stripes=None, slant=1.0):
    return P.tile(key, kind="color", color=color, noise=noise, size=size, grain=grain, slot=slot, stripes=stripes, slant=slant)


def finish_shoes(P, kind="cloth", upper="#141416", sole="#d9d3c4", sock="#e4ddcc"):
    cloth(P, "shoe", upper, 0, noise=0.05, size=64)
    cloth(P, "sole", sole, 0, noise=0.04, size=64)
    cloth(P, "sock", sock, 0, noise=0.03, size=64)
    if kind == "boot":
        return L.shoes(P, "shoe", "sole", None, boot=0.17)
    if kind == "leather":
        return L.shoes(P, "shoe", "sole", "sock", height=0.05, sock_h=0.05)
    return L.shoes(P, "shoe", "sole", "sock")


def jacket_hem(P, j, tr, hem_z, walker=True):
    """A short jacket's skirt below the waist: the jacket runs on over the trousers (extend_jacket). Walkers: each
    side of it follows its own thigh more closely and stands further off, so a striding leg carries the hem with it
    instead of coming out through it (Jenny, jacket_b walking; panel bones were tried and the mocap walks don't
    swing them). walker=False (the pullers, whose Pull clips lean and stride differently): the built weighting."""
    extend_jacket(j, tr, P.pelvis_top - 0.04, hem_z, follow=0.75 if walker else 0.58)


def v_jacket(name, skin, age, ident, coat, trousers_c, hair=CROP, hat=None, seed=0, height=0.5, weight=0.45, muscle=0.55, sleeve=1.0, roll=0.04, hem_panels=1,
             shoes="cloth", bare_feet=False, tan=None, towel=False, stubble=None, coat_noise=0.07, drape_towel=False, under_eye=None, face_exclude=()):
    """Working man / shop hand in a short side-fastening jacket (短打) and loose trousers."""
    P = L.Person(name)
    if face_exclude:
        P.meta["face_exclude"] = face_exclude
    extra = ({} if stubble is None else {"stubble": stubble}) | ({} if under_eye is None else {"under": under_eye})
    L.build_human(P, dict(gender=1.0, age=age, muscle=muscle, weight=weight, proportions=0.55, height=height), ASIAN, ident,
                  skin=dict(path=SKIN[skin], tone=tan, sat=0.84, **extra))
    L.remember_feet(P)
    cloth(P, "coat", coat, 1, noise=coat_noise)
    cloth(P, "trousers", trousers_c, 2)
    cloth(P, "binding", shade(coat, 0.55), 1, noise=0.03, size=32)
    j = L.jacket(P, "coat", hem=-0.04, sleeve=sleeve, puff=0.017, flare=0.035, collar=False)
    L.dajin(P, j, "binding", 1)
    if drape_towel:  # over the left shoulder (+x), hanging down the front and the back, as in Zhou Desheng's portrait
        cloth(P, "towel", "#c9bea6", 0, noise=0.12, size=64, stripes=(5, 0.15))
        nb = P.neck_base
        L.surface_ribbon(P, j, [(0.10, -0.02, nb + 0.01), (0.11, -0.10, nb - 0.05), (0.115, -0.145, nb - 0.2), (0.115, -0.15, nb - 0.42)], 0.12, "towel", 0, lift=0.012, name="TowelFront")
        L.surface_ribbon(P, j, [(0.10, -0.02, nb + 0.01), (0.105, 0.06, nb - 0.02), (0.11, 0.125, nb - 0.16), (0.11, 0.13, nb - 0.36)], 0.12, "towel", 0, lift=0.012, name="TowelBack")
    tr = L.trousers(P, "trousers", hem=roll, puff=0.03, waist=-0.02)
    jacket_hem(P, j, tr, P.pelvis_top - 0.21, walker=hem_panels > 0)
    hat_and_hair(P, hat, hair)
    keep_skin = set()
    if bare_feet:
        keep_skin |= L.FEET
    kf = None
    if roll > 0.1:
        kf = lambda g, p: g in ("calf_l", "calf_r") and p.z < P.ankle_z + roll + 0.02
    if sleeve < 0.95:
        kf0 = kf
        kf = lambda g, p: (kf0 and kf0(g, p)) or (g in ("lowerarm_l", "lowerarm_r") and L.arm_t(P, p, g) > sleeve - 0.05)
    if towel:
        neck_towel(P)
    L.cull_body(P, keep_skin, kf)
    if bare_feet:
        cloth(P, "straw", "#b59a62", 0, noise=0.12, size=64, stripes=(4, 0.35))
        cloth(P, "strap", "#8d7448", 0, noise=0.08, size=32)
        L.sandals(P, "straw", "strap")
    else:
        finish_shoes(P, shoes)
    return P


def v_gown(name, skin, age, ident, gown, hat=None, hair=CROP, vest=None, seed=0, height=0.52, weight=0.45, hem=0.2):
    """Man in a long gown (长衫): cut-from-body torso and sleeves plus a lofted skirt to hem (m above the
    ground) whose lower rows partly follow the thighs. Optional black waistcoat (马甲)."""
    P = L.Person(name)
    L.build_human(P, dict(gender=1.0, age=age, muscle=0.45, weight=weight, proportions=0.6, height=height), ASIAN, ident,
                  skin=dict(path=SKIN[skin], sat=0.84))
    L.remember_feet(P)
    cloth(P, "gown", gown, 1, noise=0.06)
    cloth(P, "binding", shade(gown, 0.7), 1, noise=0.03, size=32)
    cloth(P, "trousers", "#2a2a2e", 2)
    g = L.jacket(P, "gown", hem=-0.06, sleeve=1.0, puff=0.016, flare=0.03, ring=bool(vest))
    if not vest:  # its own fitted stand collar with a piping (the generic ring, sized to the neck above the collar, sat
        # inside the gown's toothed neckline and the teeth showed round it: the collar read as torn). Under a waistcoat
        # the fitted foot spread over the waistcoat's neckline, so gown_a keeps the ring
        L.fitted_collar(P, g, "gown", 1, piping="binding")
    if not vest:  # under a waistcoat the 大襟 is hidden, and where it ran out to the armpit it read as a tear
        L.dajin(P, g, "binding", 1)
    # the panels swing the cloth clear of the legs, so the gown no longer needs the old wide rest flare (0.13 / 0.08)
    lower = L.skirt(P, "gown", slot=1, top=-0.035, hem_z=hem, flare_front=float(os.environ.get("GFF", "0.07")), flare_side=float(os.environ.get("GFS", "0.05")),
            thigh_follow=float(os.environ.get("GF", "0.55")), panels=8, leg_pad=float(os.environ.get("GLP", "0.02")))
    fit_waistband(lower, g, P.pelvis_top - 0.06)
    L.trousers(P, "trousers", hem=0.04, puff=0.012, top_z=P.knee_z)  # only the shins show under the hem
    if vest:
        cloth(P, "vest", vest, 4, noise=0.05)
        # short black sleeves a third of the way down the upper arm (Jenny: cut at the joint they looked too short)
        cap = float(os.environ.get("VCAP", "0.3"))
        vo = L.jacket(P, "vest", slot=4, hem=-0.07, sleeve=-1.0, puff=0.038, flare=0.04, collar=False, name="Vest", cap=cap)
        # the gown under the waistcoat showed through it in patches; its collar above the waistcoat's neckline and
        # its sleeves beyond the armholes stay whole (culled there, they were left ragged)
        L.cull_under(P, g, vo, keep_fn=lambda p: p.z > P.neck_base or L.on_arm(P, p, t0=cap + 0.06, r=0.075))
    hat_and_hair(P, hat, hair)
    L.cull_body(P)
    finish_shoes(P, "cloth")
    P.meta.update(gait="shuffle", idle_b="clasp", hem=hem)
    return P


def v_western(name, skin, age, ident, suit, hat="boater", hair=PARTED, height=0.6, weight=0.5, shoes_c=("#e8e2d4", "#6b4a32")):
    """Western resident in a light linen / tussore lounge suit, stiff collar and tie, boater or panama."""
    P = L.Person(name)
    L.build_human(P, dict(gender=1.0, age=age, muscle=0.5, weight=weight, proportions=0.6, height=height), CAUC, ident,
                  skin=dict(path=SKIN[skin], sat=0.9, brow_tone="#3b2c22"), eyebrows="eyebrow005")
    L.remember_feet(P)
    cloth(P, "suit", suit, 1, noise=0.05)
    cloth(P, "shirt", "#eeebe3", 0, noise=0.02, size=64)
    cloth(P, "tie", "#2d3446", 4, noise=0.03, size=32)
    cloth(P, "lapel", shade(suit, 0.82), 1, noise=0.03, size=32)
    shirt = L.jacket(P, "shirt", slot=0, hem=0.05, sleeve=1.0, puff=0.009, flare=0.0, collar=True, name="Shirt")
    jk = L.jacket(P, "suit", hem=-0.04, sleeve=1.0, puff=0.02, flare=0.03, collar=False, vneck=(0.2, 0.085))
    pants = L.trousers(P, "suit", hem=0.03, puff=0.024, ankle_tight=0.004, waist=-0.02)
    extend_jacket(jk, pants, P.pelvis_top - 0.04, P.pelvis_top - 0.25)
    # The upper trouser seat is entirely beneath the jacket, including during a stride.
    L.delete_verts(pants, lambda v: (pants.matrix_world @ v.co).z < P.pelvis_top - 0.17)
    # tie down the shirt front, lapel edges along the V
    nb = P.neck_base
    tie_path = [(0, None, nb - 0.0), (0, None, nb - 0.06), (0, None, nb - 0.17)]
    mw = shirt.matrix_world
    vs = [mw @ v.co for v in shirt.data.vertices]
    fy = lambda z: min((p.y for p in vs if abs(p.z - z) < 0.012 and abs(p.x) < 0.02), default=-0.1)
    L.surface_ribbon(P, shirt, [(0, fy(z) - 0.005, z) for _, _, z in tie_path], 0.035, "tie", 4, lift=0.004, name="Tie")
    jw = jk.matrix_world
    jv = [jw @ v.co for v in jk.data.vertices]
    for sx in (1, -1):
        pts = []
        for k in range(8):
            z = nb - 0.2 + 0.2 * k / 7
            x = sx * (0.085 * min(1.0, k / 7 + 0.15) + 0.012)
            near = [p for p in jv if abs(p.z - z) < 0.012 and abs(p.x - x) < 0.015 and p.y < 0]
            if near:
                pts.append((x, min(p.y for p in near), z))
        if len(pts) > 2:
            L.surface_ribbon(P, jk, pts, 0.026, "lapel", 1, lift=0.0025, name=f"Lapel{sx}")
    L.cull_under(P, shirt, jk)  # the shirt showed through the suit in white patches; only the V and the collar stay
    hat_and_hair(P, hat, hair, hair_color="#4a3526")
    L.cull_body(P)
    cloth(P, "shoe", shoes_c[0], 0, noise=0.03, size=64)
    cloth(P, "toecap", shoes_c[1], 0, noise=0.03, size=64)
    cloth(P, "sock", "#3a3a3a", 0, noise=0.03, size=64)
    L.shoes(P, "shoe", "toecap", "sock", height=0.05, sock_h=0.05)
    P.meta.update(gait="walk", idle_b="behind")
    return P


def v_woman(name, skin, age, ident, top, bottom, skirt_hem=None, hair="bob", height=0.4, weight=0.45):
    # (cloth_smooth: the jacket is relaxed harder so it hangs from the bust instead of moulding it)
    """Woman in 1925 dress: a fitted side-fastening jacket (袄) with a curved hem and elbow sleeves over a
    mid-calf skirt (the students' 文明新装), or over trousers (袄裤) when skirt_hem is None."""
    P = L.Person(name)
    P.meta["cloth_smooth"] = 16
    P.meta["drape"] = True
    P.meta["chest"] = 0.8  # a jacket over a woman's figure: hardly any bust, but not quite flat
    L.build_human(P, dict(gender=0.0, age=age, muscle=0.4, weight=weight, proportions=0.6, height=height, cupsize=0.35, firmness=0.5), ASIAN, ident,
                  skin=dict(path=SKIN[skin], sat=0.86), eyebrows="eyebrow009")
    L.remember_feet(P)
    cloth(P, "top", top, 1, noise=0.05)
    cloth(P, "binding", shade(top, 0.6), 1, noise=0.03, size=32)
    cloth(P, "bottom", bottom, 2, noise=0.05)
    sleeve = 0.55 if skirt_hem else 0.95
    if skirt_hem:
        j = L.jacket(P, "top", hem=-0.1, sleeve=sleeve, puff=0.014, flare=0.03, hem_curve=0.05)
    else:
        # 袄 over trousers: cut from the body, a jacket that reaches the thighs wraps each leg and dips into the crotch
        # (Jenny: "这个人的裤子不对", the hem read as a leotard). So, as the men's jackets: the body part stops at the
        # hips and a lofted hem hangs straight across both legs to the upper thigh
        j = L.jacket(P, "top", hem=-0.04, sleeve=sleeve, puff=0.02, flare=0.03)
    L.dajin(P, j, "binding", 1)
    if skirt_hem:
        lower = L.skirt(P, "bottom", slot=2, top=0.0, hem_z=skirt_hem, flare_front=0.06, flare_side=0.04, thigh_follow=0.5, panels=8, leg_pad=0.022)
        fit_waistband(lower, j, P.pelvis_top - 0.1)
        cloth(P, "stocking", "#3a3634", 0, noise=0.04, size=64)
        L.trousers(P, "stocking", slot=0, hem=0.02, puff=0.003, ankle_tight=0.0, name="Stockings", top_z=P.knee_z + 0.06)
    else:
        tr = L.trousers(P, "bottom", hem=0.05, puff=0.034, ankle_tight=0.0, waist=-0.02)  # looser straight legs, not leggings (0.05 went lumpy at the knee)
        jacket_hem(P, j, tr, P.pelvis_top - 0.2)
    if hair == "bob":  # solid shells now: MakeHuman's bob02 cards read as strips with gaps in the street
        L.hair_bob(P, "#141110", "hair")
    else:
        L.hair_shell(P, [(0.0, 0.068), (0.6, 0.06), (0.96, 0.03), (1.4, -0.01), (1.92, -0.03), (2.6, -0.08), (math.pi, -0.09)], "#141110", "hair", thick=0.004)
        cloth(P, "bun", "#141110", 0, noise=0.2, size=64, stripes=(3, 0.4))
        (x0, x1), (y0, y1), top_z = L.head_bounds(P)
        L.knob(P, ((x0 + x1) / 2, y1 + 0.02, P.eyeL.z - 0.02), 0.04, "bun", slot=0, name="Bun", scale=(1.1, 0.8, 0.85), segs=14)
    kf = (lambda g, p: g in ("lowerarm_l", "lowerarm_r") and L.arm_t(P, p, g) > sleeve - 0.05) if sleeve < 0.9 else None
    L.cull_body(P, keep_fn=kf)
    finish_shoes(P, "cloth", upper="#1a1a1c", sock="#ece6da")
    P.meta.update(gait="skirt" if skirt_hem else "stroll", idle_b="clasp", hem=skirt_hem)
    return P


# ------------------------------------------------------------------------------------------------ rickshaw
AXLE_Y, AXLE_Z, WHEEL_R, TRACK = 1.58, 0.55, 0.55, 0.52
SEAT_ROOT = (0.0, 1.50, 0.45)        # passenger root (feet on the footboard), MPFB axes
# width: feet in from the MPFB rest stance (ankles ±0.178 m: a 36 cm straddle) to ≈ 12 cm between the ankle lines
# tempo (28 Oct): Pull 2.0 -> 2.4 m/s (stride x1.08, cadence x1.11), PullWalk 1.25 -> 1.5 m/s (x1.09, x1.10)
PULL = dict(v=2.4, T=0.63, stance=0.40, lift=0.11, heel=4.0, toe=-32.0, compress=0.03, y_center=0.07, width=0.115)
PULL_WALK = dict(v=1.5, T=0.84, stance=0.6, lift=0.07, heel=8.0, toe=-28.0, y_center=0.03, width=0.115)


def v_puller(name, skin, age, ident, coat, trousers_c, hat=None, towel=False, tan="#a87a58", body="#2b211b", weight=0.38, stubble=None, coat_noise=0.07, drape_towel=False):
    """Rickshaw puller (and his cart, one mesh): short jacket with rolled sleeves, trousers rolled to the
    calf, straw sandals, towel round the neck; the cart's shafts end in his hands."""
    P = v_jacket(name, skin, age, ident, coat, trousers_c, hair=SHAVED, hat=hat, sleeve=0.55, roll=0.24, bare_feet=True, tan=tan, towel=towel, hem_panels=0,
                 muscle=0.65, weight=weight, height=0.5, stubble=stubble, coat_noise=coat_noise, drape_towel=drape_towel)
    P.meta["kind"] = "puller"
    P.meta["cart_body"] = body
    return P


def cart(P, Z, grips):
    """The rickshaw, built around where his hands close: two shafts through the grip centres, footboard,
    seat box with cushion, raked backrest, folded black hood, mudguards, two 1.1 m spoked wheels."""
    cloth(P, "lacquer", P.meta["cart_body"], 4, noise=0.05, size=64)
    cloth(P, "hood", "#171615", 0, noise=0.08, size=64, stripes=(9, 0.2), slant=0.0)
    cloth(P, "cushion", "#5a2a24", 0, noise=0.06, size=32)
    cloth(P, "spoke", "#3a2a20", 4, noise=0.05, size=32)
    cloth(P, "tire", "#141313", 0, noise=0.04, size=32)
    cloth(P, "iron", "#3c3c3e", 0, noise=0.04, size=32)
    K = L.Kit(P)
    shafts = {}
    for s in "lr":
        g = grips[s]
        rear = Vector((g.x * 1.06, 1.5, 0.60))
        d = (rear - g).normalized()
        shafts[s] = (g.copy(), d)
        tip = g - d * 0.16
        end = g + d * ((2.02 - g.y) / d.y)
        K.tube("lacquer", tip, end, 0.021, bone="cart", segs=8, r2=0.026)
    sx = abs(grips["l"].x) * 1.06
    zat = lambda y: shafts["l"][0].z + shafts["l"][1].z * ((y - shafts["l"][0].y) / shafts["l"][1].y)
    for y in (0.92, 1.95):  # cross bars
        K.tube("lacquer", (-sx, y, zat(y)), (sx, y, zat(y)), 0.016, bone="cart")
    # footboard, hung from the shafts
    K.box("lacquer", (-0.3, 0.92, 0.41), (0.3, 1.3, 0.45), bone="cart")
    for xx in (-0.29, 0.29):
        K.box("lacquer", (xx - 0.015, 0.93, 0.44), (xx + 0.015, 0.97, zat(0.95)), bone="cart")
    # seat box, cushion, sides, backrest
    K.box("lacquer", (-0.36, 1.28, 0.6), (0.36, 1.84, 0.8), bone="cart")
    K.box("lacquer", (-0.33, 1.27, 0.44), (0.33, 1.31, 0.62), bone="cart")      # front panel down to the footboard
    K.box("cushion", (-0.33, 1.3, 0.8), (0.33, 1.8, 0.84), bone="cart")
    for xx in (-0.37, 0.37):
        K.box("lacquer", (xx - 0.02, 1.36, 0.8), (xx + 0.02, 1.82, 1.02), bone="cart")
    from mathutils import Matrix as Mx
    rk = Mx.Rotation(math.radians(-14), 3, "X")
    K.box("cushion", (-0.34, 1.8, 0.84), (0.34, 1.86, 1.38), bone="cart", rot=rk, pivot=(0, 1.83, 0.84))
    K.box("lacquer", (-0.37, 1.86, 0.8), (0.37, 1.9, 1.42), bone="cart", rot=rk, pivot=(0, 1.88, 0.8))
    # folded hood: a quarter shell bulging behind the backrest, with three ribs
    K.shell("hood", (0, 1.9, 1.0), (0.42, 0.34, 0.5), lambda c: c.y > 1.9 and c.z > 0.98, bone="cart")
    for k, f in enumerate((1.0, 0.9, 0.8)):
        K.ring("iron", (0, 1.9, 1.0), (1, 0, 0), 0.0, 0.0, bone="cart") if False else None
    # axle, wheels (own bones), mudguards
    K.tube("iron", (-TRACK - 0.04, AXLE_Y, AXLE_Z), (TRACK + 0.04, AXLE_Y, AXLE_Z), 0.018, bone="cart")
    for side, x in (("l", TRACK), ("r", -TRACK)):
        wb = f"wheel_{side}"
        c = Vector((x, AXLE_Y, AXLE_Z))
        K.ring("tire", c, (1, 0, 0), WHEEL_R - 0.018, 0.02, bone=wb, segs=36, tube=6)
        K.ring("spoke", c, (1, 0, 0), WHEEL_R - 0.045, 0.014, bone=wb, segs=36, tube=4)
        K.tube("spoke", c - Vector((0.05, 0, 0)), c + Vector((0.05, 0, 0)), 0.045, bone=wb, segs=10)
        for k in range(16):
            a = 2 * math.pi * k / 16
            rim = c + Vector((0, math.cos(a), math.sin(a))) * (WHEEL_R - 0.05)
            hub = c + Vector((0.03 * (1 if k % 2 else -1), 0, 0)) + Vector((0, math.cos(a), math.sin(a))) * 0.04
            K.tube("spoke", hub, rim, 0.007, bone=wb, segs=4, cap=False)
        K.ring("lacquer", c, (1, 0, 0), WHEEL_R + 0.06, 0.012, bone="cart", segs=20, tube=4, arc=(math.radians(15), math.radians(165)))
    K.done("Cart", slots={"lacquer": 4, "spoke": 4})
    return shafts


# ------------------------------------------------------------------------------------------------ heroes
def v_xu():
    """Old Xu (composite; npcs.json N1): street vendor of tea eggs and roasted sweet potatoes. Brown cotton
    coat, dark trousers, soft cap, weathered skin. His shoulder-pole load is set down in front of him:
    a small clay stove with the tea-egg pot, and a basket of sweet potatoes, the pole resting across."""
    P = L.Person("xu")
    P.meta["cap_color"] = "#2c2620"
    L.build_human(P, dict(gender=1.0, age=0.8, muscle=0.45, weight=0.4, proportions=0.5, height=0.4), ASIAN,
                  [("head/head-oval", 0.3), ("head/head-fat-decr", 0.3), ("cheek/l-cheek-bones-incr", 0.4), ("cheek/r-cheek-bones-incr", 0.4), ("cheek/l-cheek-volume-decr", 0.4), ("cheek/r-cheek-volume-decr", 0.4),
                   ("mouth/mouth-angles-down", 0.15), ("nose/nose-scale-horiz-incr", 0.2), ("eyes/l-eye-bag-incr", 0.6), ("eyes/r-eye-bag-incr", 0.6), ("mouth/mouth-laugh-lines-in", 0.4)],
                  skin=dict(path=SKIN["old_asian"], tone="#c4936a", sat=0.82, brow_tone="#5a514a"))
    L.remember_feet(P)
    cloth(P, "coat", "#5b4a3a", 1)
    cloth(P, "trousers", "#3b3128", 2)
    cloth(P, "binding", "#3a2f25", 1, noise=0.03, size=32)
    j = L.jacket(P, "coat", hem=-0.04, sleeve=0.92, puff=0.018, flare=0.035, collar=False)
    L.dajin(P, j, "binding", 1)
    tr = L.trousers(P, "trousers", hem=0.06, puff=0.03, waist=-0.02)
    extend_jacket(j, tr, P.pelvis_top - 0.04, P.pelvis_top - 0.24)
    hat_and_hair(P, "cap", SHAVED, hair_color="#6c655e")
    L.cull_body(P)
    finish_shoes(P, "cloth", upper="#1b1816", sock="#cfc6b4")
    # the load, set down in front of him (MPFB: he faces -Y)
    cloth(P, "bamboo", "#a88b52", 0, noise=0.1, size=64, stripes=(6, 0.18), slant=0.0)
    cloth(P, "weave", "#8a6e44", 0, noise=0.15, size=64, stripes=(3, 0.35))
    cloth(P, "clay", "#7a5a44", 0, noise=0.12, size=64)
    cloth(P, "pot", "#2a2624", 0, noise=0.05, size=32)
    cloth(P, "egg", "#6b4a2e", 0, noise=0.2, size=32)
    cloth(P, "potato", "#7a3f2a", 0, noise=0.25, size=32)
    cloth(P, "rope", "#9a8462", 0, noise=0.1, size=32)
    cloth(P, "ember", "#c2542a", 0, noise=0.3, size=32)
    K = L.Kit(P)
    yb = -0.62
    for x in (-0.42, 0.42):  # two low round baskets / a stove, 0.5 m across
        K.tube("weave", (x, yb, 0.0), (x, yb, 0.08), 0.24, segs=16, r2=0.25)
    # left (his left = +X): stove with the tea-egg pot
    K.tube("clay", (0.42, yb, 0.08), (0.42, yb, 0.34), 0.17, segs=14, r2=0.15)
    K.box("ember", (0.36, yb - 0.17, 0.12), (0.48, yb - 0.13, 0.2))
    K.tube("pot", (0.42, yb, 0.34), (0.42, yb, 0.46), 0.15, segs=14, r2=0.16)
    for k in range(7):
        a = 2 * math.pi * k / 7
        K.lump("egg", (0.42 + 0.08 * math.cos(a), yb + 0.08 * math.sin(a), 0.47), (0.024, 0.024, 0.03), segs=6)
    # right: sweet potatoes heaped in the basket
    K.tube("weave", (-0.42, yb, 0.08), (-0.42, yb, 0.26), 0.25, segs=16, r2=0.27)
    import random
    rng = random.Random(4)
    for k in range(11):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0, 0.15)
        K.lump("potato", (-0.42 + rr * math.cos(a), yb + rr * math.sin(a), 0.27 + rng.uniform(0, 0.05)), (0.06, 0.03, 0.03), segs=6)
    # the carrying pole leans on the shop front behind him (0.85 m back); its ropes lie coiled on the loads
    K.box("bamboo", (0.78, 0.74, 0.0), (0.83, 0.78, 1.72), rot=__import__("mathutils").Matrix.Rotation(math.radians(-9), 3, "Y"), pivot=(0.8, 0.76, 0.0))
    K.ring("rope", (-0.42, yb, 0.275), (0, 0, 1), 0.2, 0.008, segs=20, tube=4)
    K.ring("rope", (0.42, yb, 0.095), (0, 0, 1), 0.2, 0.008, segs=20, tube=4)
    K.done("Stall")
    P.meta.update(kind="stall")
    return P


def v_sikh(name="sikh", age=0.6, turban="#9b2b26", turban_size=1.0, cross_belt=False, extra_ident=()):
    """Sikh constable of the Shanghai Municipal Police on summer duty (composite): red dastar, full beard,
    khaki drill tunic with a belt, khaki trousers into puttees, black boots. At ease, on watch.
    "bhag" is Bhag Singh himself, after his portrait: younger, a fuller deep-red dastar, a leather cross-belt."""
    P = L.Person(name)
    # height 0.52 (was 0.8: his eyes at 2.02 m, a head above the Chinese constable's 1.57 beside him at the gate;
    # now about 1.63, the turban above that)
    L.build_human(P, dict(gender=1.0, age=age, muscle=0.62, weight=0.52, proportions=0.6, height=0.52), {"asian": 0.1, "caucasian": 0.75, "african": 0.15},
                  [("nose/nose-scale-vert-incr", 0.35), ("nose/nose-hump-incr", 0.3), ("nose/nose-point-down", 0.25), ("head/head-oval", 0.3), ("eyebrows/eyebrows-trans-down", 0.3), ("cheek/l-cheek-bones-incr", 0.25), ("cheek/r-cheek-bones-incr", 0.25),
                   ("eyes/l-eye-height2-decr", 0.2), ("eyes/r-eye-height2-decr", 0.2), *extra_ident],
                  skin=dict(path=SKIN["middle_cauc"], tone="#9a6a4b", sat=0.9, brow_tone="#191513"), eyebrows="eyebrow005")
    L.remember_feet(P)
    cloth(P, "khaki", "#9a8660", 1, noise=0.07)
    cloth(P, "khakit", "#928056", 2, noise=0.07)
    cloth(P, "puttee", "#857553", 2, noise=0.06, size=64)  # plain, a shade darker than the trousers: the slanted wrap stripes read as a spiral
    cloth(P, "leather", "#2a1f18", 4, noise=0.04, size=32)
    cloth(P, "brass", "#a8884e", 0, noise=0.04, size=32)
    # the tunic runs down over the hips and its skirt starts under it, hardly flared: before, the skirt began below
    # the tunic's hem and wider than it, and read as a separate piece with a step at the join
    j = L.jacket(P, "khaki", hem=-0.075, sleeve=1.0, puff=0.024, flare=0.035, collar=True, ring=True, name="Tunic")
    bz = P.pelvis_top + 0.055
    b, fy = L.belt(P, j, bz, "leather")
    L.knob(P, (0, fy - 0.004, bz), 0.014, "brass", slot=0, name="Buckle", bone="spine_01", scale=(1.2, 0.4, 0.9), segs=8)
    L.buttons(P, j, 5, P.neck_base - 0.04, bz + 0.05, "brass")
    if cross_belt:  # over the right shoulder (the figure's right is −x), across the chest to the left hip, and down the back
        nb, pt = P.neck_base, P.pelvis_top
        front = [(-0.125, -0.06, nb - 0.005), (-0.10, -0.13, nb - 0.07), (-0.02, -0.15, nb - 0.17), (0.07, -0.145, nb - 0.27), (0.13, -0.12, pt + 0.06)]
        back = [(-0.125, -0.06, nb - 0.005), (-0.12, 0.04, nb - 0.02), (-0.06, 0.11, nb - 0.12), (0.05, 0.12, nb - 0.25), (0.13, 0.10, pt + 0.06)]
        cloth(P, "strap", "#6e4126", 4, noise=0.06, size=32)  # brown leather, as in the portrait
        L.surface_ribbon(P, j, front, 0.036, "strap", 4, lift=0.004, name="CrossBelt")
        L.surface_ribbon(P, j, back, 0.036, "strap", 4, lift=0.004, name="CrossBeltBack")
    tz = P.knee_z - 0.06
    tr = L.trousers(P, "khakit", hem=tz - 0.03 - P.ankle_z, puff=0.026, waist=-0.02)
    extend_jacket(j, tr, P.pelvis_top - 0.075, P.pelvis_top - 0.22)
    L.puttees(P, "puttee", P.ankle_z + 0.05, tz, trousers=tr)
    cloth(P, "turban", turban, 3, noise=0.08, size=128, stripes=(10, 0.16), slant=-1.6)
    L.hat_turban(P, "turban", size=turban_size)
    L.beard(P, "#2b241f", "beard")
    L.cull_body(P)
    cloth(P, "shoe", "#141211", 0, noise=0.03, size=64)
    cloth(P, "sole", "#1f1a16", 0, noise=0.03, size=64)
    L.shoes(P, "shoe", "sole", None, boot=0.09, height=0.052)
    P.meta.update(kind="sentry", idles=[("AtEase", "atease", 6), ("Watch", "watch", 7)])
    return P


def _plate(P, centre, u, v, n, w, h, t, tile, bone, name, slot=0):
    """A thin flat plate (w along u, h along v, t along n) on a garment: collar numerals, a sleeve badge."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(centre + u * (a * w / 2) + v * (b * h / 2) + n * (c * t / 2)) for c in (-1, 1) for b in (-1, 1) for a in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f])
    o = L.new_obj(name, bm)
    L.weight_all(o, bone)
    P.add(o, tile, uv="flat", slot=slot)
    return o


def _disc(P, centre, u, v, n, r, t, tile, bone, name, segs=16, slot=0):
    import bmesh
    bm = bmesh.new()
    rings = [[bm.verts.new(centre + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r + n * c) for k in range(segs)] for c in (0.0, t)]
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[1])
    for k in range(segs):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % segs], rings[1][(k + 1) % segs], rings[1][k]))
    o = L.new_obj(name, bm)
    L.weight_all(o, bone)
    P.add(o, tile, uv="flat", slot=slot)
    return o


def collar_numerals(P, garment, tile):
    """Pale metal numerals on both sides of the stand collar, as small plates (the digits do not read at street
    distance): halfway up the collar, 55 deg from the front, on the outermost cloth there (the tunic's collar or
    the collar ring over it)."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    cloths = [o for o in (garment, bpy.data.objects.get(garment.name + "Collar")) if o is not None]
    trees = [(o, BVHTree.FromObject(o, dg)) for o in cloths]
    mw = P.human.matrix_world
    z = P.collar_top - 0.016
    band = [mw @ v.co for v in P.human.data.vertices if P.dom[v.index] == "neck_01" and abs((mw @ v.co).z - z) < 0.008]
    cx = sum(p.x for p in band) / len(band)
    cy = (min(p.y for p in band) + max(p.y for p in band)) / 2
    a = math.radians(55)
    for sgn in (1, -1):
        d = Vector((sgn * math.sin(a), -math.cos(a), 0))
        best = None
        for o, t in trees:
            inv = o.matrix_world.inverted()
            hit = t.ray_cast(inv @ (Vector((cx, cy, z)) + d * 0.3), (inv.to_3x3() @ -d).normalized())
            if hit[0] is not None:
                q = o.matrix_world @ hit[0]
                if best is None or (q - Vector((cx, cy, z))).length > (best - Vector((cx, cy, z))).length:
                    best = q
        if best is None:
            continue
        u = Vector((0, 0, 1)).cross(d).normalized()
        _plate(P, best + d * 0.0018, u, Vector((0, 0, 1)), d, 0.024, 0.012, 0.003, tile, "neck_01", f"Numerals{sgn}")


def sleeve_badge(P, garment, tile):
    """A round badge on the upper left sleeve (its design is not known: a plain disc), on the cloth a third of the
    way down from the shoulder, facing out."""
    from mathutils.bvhtree import BVHTree
    b = next(P.rig.data.bones[n] for n in ("upperarm_l", "upperarm_r") if (P.rig.matrix_world @ P.rig.data.bones[n].head_local).x > 0)
    h, t = P.rig.matrix_world @ b.head_local, P.rig.matrix_world @ b.tail_local
    axis = (t - h).normalized()
    out = axis.cross(Vector((0, 1, 0))).normalized()
    if out.x < 0:
        out = -out
    p = h + (t - h) * 0.32
    bvh = BVHTree.FromObject(garment, bpy.context.evaluated_depsgraph_get())
    inv = garment.matrix_world.inverted()
    hit = bvh.ray_cast(inv @ (p + out * 0.3), (inv.to_3x3() @ -out).normalized())
    if hit[0] is None:
        return None
    c = garment.matrix_world @ hit[0]
    return _disc(P, c + out * 0.001, axis, out.cross(axis).normalized(), out, 0.021, 0.003, tile, b.name, "SleeveBadge")


CONSTABLE_A = [("head/head-square", 0.3), ("chin/chin-width-incr", 0.25), ("chin/chin-prominent-incr", 0.15), ("nose/nose-scale-horiz-incr", 0.15), ("eyebrows/eyebrows-angle-down", 0.2), ("mouth/mouth-scale-horiz-decr", 0.1)]


def v_constable(name="constable", ident=CONSTABLE_A, age=0.52, height=0.55, weight=0.45, skin="young_asian", tone="#bf9474", race=None, brow_tone=None):
    """Chinese constable of the SMP (composite): dark-blue serge tunic with a stand collar and brass buttons,
    belt, dark-blue trousers, black shoes, peaked cap with the Settlement badge. On watch.
    constable_b / constable_c: the same uniform on other men, so the line at the gate is not one face four times."""
    P = L.Person(name)
    P.meta["cap_color"] = "#1f2638"
    sk = dict(path=SKIN[skin], tone=tone, sat=0.84, **({"brow_tone": brow_tone} if brow_tone else {}))
    L.build_human(P, dict(gender=1.0, age=age, muscle=0.58, weight=weight, proportions=0.6, height=height), race or ASIAN, ident, skin=sk)
    L.remember_feet(P)
    cloth(P, "serge", "#1f2638", 1, noise=0.05)
    cloth(P, "serget", "#1c2233", 2, noise=0.05)
    cloth(P, "leather", "#17120f", 4, noise=0.04, size=32)
    cloth(P, "brass", "#a8884e", 0, noise=0.04, size=32)
    j = L.jacket(P, "serge", hem=-0.04, sleeve=1.0, puff=0.017, flare=0.03, collar=True, ring=True, name="Tunic")
    bz = P.pelvis_top + 0.055
    b, fy = L.belt(P, j, bz, "leather")
    L.knob(P, (0, fy - 0.004, bz), 0.013, "brass", slot=0, name="Buckle", bone="spine_01", scale=(1.2, 0.4, 0.9), segs=8)
    L.buttons(P, j, 5, P.neck_base - 0.04, bz + 0.05, "brass")
    # what marks him as police, not a student in the same dark stand-collar tunic (SMP photographs of Chinese
    # constables, Sept 1924 and 1929: hpcbristol.net Hn06-086, Bi-s058): breeches into dark puttees and ankle boots,
    # pale metal numerals on both sides of the collar, a round badge on the upper left sleeve; the rifle he holds
    tz = P.knee_z - 0.06
    tr = L.trousers(P, "serget", hem=tz - 0.03 - P.ankle_z, puff=0.03, waist=-0.02)
    extend_jacket(j, tr, P.pelvis_top - 0.04, P.pelvis_top - 0.22)
    cloth(P, "putteed", "#191d29", 2, noise=0.05, size=64)
    L.puttees(P, "putteed", P.ankle_z + 0.05, tz, trousers=tr)
    cloth(P, "metal", "#c4c0b4", 0, noise=0.03, size=32)
    collar_numerals(P, j, "metal")
    sleeve_badge(P, j, "brass")
    cloth(P, "hatc", "#1f2638", 3, noise=0.05, size=64)
    cloth(P, "visor", "#0f0f10", 3, noise=0.03, size=32)
    L.hat_cap(P, "hatc", "visor", badge_tile="brass", soft=0.016, visor=0.05)
    L.hair_shell(P, CROP, "#141110", "hair")
    L.cull_body(P)
    cloth(P, "shoe", "#101010", 0, noise=0.03, size=64)
    cloth(P, "sole", "#1a1716", 0, noise=0.03, size=64)
    L.shoes(P, "shoe", "sole", None, boot=0.09, height=0.052)
    P.meta.update(kind="sentry", idles=[("Watch", "watch", 7), ("AtEase", "behind", 6)])
    if name in ("constable", "rowe"):  # the sergeant walks Lyle in through the gate
        P.meta["walks_too"] = True
    return P


def shade(h, f):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in c)


def hat_and_hair(P, hat, hair, hair_color="#141110"):
    if hat == "skullcap":
        cloth(P, "hatc", "#17161a", 3, noise=0.05, size=64)
        cloth(P, "knot", "#7a2420", 3, noise=0.03, size=32)
        L.hat_skullcap(P, "hatc", "knot")
    elif hat == "felt":
        cloth(P, "hatc", "#3f3d3a", 3, noise=0.05, size=64)
        cloth(P, "band", "#1c1b1b", 3, noise=0.03, size=32)
        L.hat_fedora(P, "hatc", "band")
    elif hat == "panama":
        cloth(P, "hatc", "#dccfa8", 3, noise=0.1, size=64, stripes=(3, 0.25))
        cloth(P, "band", "#2a2622", 0, noise=0.03, size=32)
        L.hat_fedora(P, "hatc", "band", name="Panama")
    elif hat == "boater":
        cloth(P, "hatc", "#d8c38e", 3, noise=0.12, size=64, stripes=(3, 0.3))
        cloth(P, "band", "#22252e", 0, noise=0.03, size=32)
        L.hat_boater(P, "hatc", "band")
    elif hat == "straw":
        cloth(P, "hatc", "#c2a66c", 3, noise=0.14, size=64, stripes=(4, 0.3), slant=0.0)
        L.hat_conical(P, "hatc")
    elif hat == "wide_straw":  # Zhou Desheng's, as in his portrait: broad, low-crowned, woven, pushed back
        cloth(P, "hatc", "#b39662", 3, noise=0.18, size=64, stripes=(6, 0.35), slant=0.0)
        L.hat_conical(P, "hatc", radius=0.29, apex_h=0.075, crown=0.115, back=0.1, dome=True)
    elif hat == "cap":
        cloth(P, "hatc", P.meta.get("cap_color", "#2c2620"), 3, noise=0.06, size=64)
        cloth(P, "visor", "#1a1714", 3, noise=0.03, size=32)
        L.hat_cap(P, "hatc", "visor", soft=0.02, visor=0.045)
    if hair:
        L.hair_shell(P, hair, hair_color, "hair")


def neck_towel(P):
    """A cotton towel slung round the neck (pullers wiped their faces with it)."""
    cloth(P, "towel", "#cfc6b2", 0, noise=0.1, size=64, stripes=(5, 0.15))
    mw = P.human.matrix_world
    z = P.neck_base + 0.005
    band = [mw @ v.co for v in P.human.data.vertices if abs((mw @ v.co).z - z) < 0.008 and abs((mw @ v.co).x) < 0.09]
    xs, ys = [p.x for p in band], [p.y for p in band]
    cy = (min(ys) + max(ys)) / 2
    rx, ry = (max(xs) - min(xs)) / 2 + 0.022, (max(ys) - min(ys)) / 2 + 0.02
    import bmesh
    bm = bmesh.new()
    segs, tube = 28, 8
    rings = []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        c = Vector((rx * math.cos(a), cy + ry * math.sin(a), z - 0.05 * max(0.0, -math.sin(a)) ** 1.5 - 0.012))
        out = Vector((math.cos(a), math.sin(a), 0)).normalized()
        rings.append([bm.verts.new(c + out * 0.009 * math.cos(2 * math.pi * j / tube) + Vector((0, 0, 0.016 * math.sin(2 * math.pi * j / tube)))) for j in range(tube)])
    for k in range(segs):
        for j in range(tube):
            a, b = rings[k], rings[(k + 1) % segs]
            bm.faces.new((a[j], b[j], b[(j + 1) % tube], a[(j + 1) % tube]))
    # one hanging end over the chest
    o = L.new_obj("Towel", bm)
    L.activate(o)
    bpy.ops.object.shade_smooth()
    L.weight_all(o, "neck_01")
    P.add(o, "towel", uv="cyl", slot=0)


# ------------------------------------------------------------------------------------------------ cast
CAST = {
    # Chinese working men in 短打
    "jacket_a": lambda: v_jacket("jacket_a", "young_asian", 0.47, [("head/head-oval", 0.3), ("cheek/l-cheek-bones-incr", 0.25), ("cheek/r-cheek-bones-incr", 0.25), ("nose/nose-flaring-incr", 0.2), ("chin/chin-width-incr", 0.2), ("mouth/mouth-scale-horiz-incr", 0.1)],
                                 "#3e4c63", "#2f3542", hair=SHAVED, tan="#b78b67"),
    "jacket_b": lambda: v_jacket("jacket_b", "middle_asian", 0.62, [("eyes/l-eye-bag-decr", 0.6), ("eyes/r-eye-bag-decr", 0.6), ("head/head-square", 0.35), ("head/head-fat-incr", 0.2), ("nose/nose-scale-horiz-incr", 0.15), ("eyebrows/eyebrows-angle-down", 0.3), ("chin/chin-prominent-decr", 0.2), ("cheek/l-cheek-volume-incr", 0.2), ("cheek/r-cheek-volume-incr", 0.2)],
                                 "#cfc3a8", "#3b3128", hat="skullcap", hair=SHAVED, weight=0.55, tan="#bd9170", height=0.42,
                                 # the eye bags read far too heavy in the street (Jenny, 6 Dec): flatten them, drop the random
                                 # narrowed eyes and hooded lids that puffed the lower lid, and paint the under-eye lighter
                                 under_eye=0.4, face_exclude=("eye-height1", "eyefold-down")),
    # men in long gowns (长衫): a shop assistant / clerk, a student
    "gown_a": lambda: v_gown("gown_a", "middle_asian", 0.66, [("head/head-oval", 0.4), ("head/head-fat-decr", 0.2), ("nose/nose-hump-incr", 0.25), ("nose/nose-scale-vert-incr", 0.2), ("chin/chin-height-incr", 0.2), ("eyes/l-eye-bag-incr", 0.4), ("eyes/r-eye-bag-incr", 0.4), ("mouth/mouth-angles-down", 0.25)],
                             "#8c8c88", hat="skullcap", hair=SHAVED, vest="#1c1b1d", hem=0.16),
    "gown_b": lambda: v_gown("gown_b", "young_asian", 0.45, [("head/head-round", 0.25), ("cheek/l-cheek-volume-incr", 0.15), ("cheek/r-cheek-volume-incr", 0.15), ("nose/nose-point-width-incr", 0.2), ("eyes/l-eye-height2-decr", 0.2), ("eyes/r-eye-height2-decr", 0.2), ("mouth/mouth-lowerlip-volume-incr", 0.2), ("forehead/forehead-scale-vert-incr", 0.2)],
                             "#3c5a80", hat="felt", hair=PARTED, height=0.56, weight=0.38, hem=0.18),
    # Western residents (light suits, boater / panama)
    "western_a": lambda: v_western("western_a", "young_cauc", 0.5, [("head/head-rectangular", 0.3), ("nose/nose-scale-vert-incr", 0.3), ("nose/nose-hump-incr", 0.2), ("chin/chin-prominent-incr", 0.3), ("cheek/l-cheek-bones-incr", 0.2), ("cheek/r-cheek-bones-incr", 0.2), ("eyebrows/eyebrows-trans-down", 0.2)],
                                   "#e3dcc8", hat="boater"),
    "western_b": lambda: v_western("western_b", "middle_cauc", 0.7, [("head/head-fat-incr", 0.3), ("head/head-oval", 0.2), ("neck/neck-double-incr", 0.3), ("nose/nose-volume-incr", 0.25), ("chin/chin-width-incr", 0.2), ("mouth/mouth-scale-horiz-incr", 0.15), ("eyes/l-eye-bag-incr", 0.5), ("eyes/r-eye-bag-incr", 0.5)],
                                   "#cbb98f", hat="panama", weight=0.62, height=0.55, shoes_c=("#4a3324", "#2f2018")),
    # women: a student in 文明新装, an older woman in jacket and trousers (袄裤)
    "woman_a": lambda: v_woman("woman_a", "young_asian_f", 0.44, [("head/head-oval", 0.3), ("cheek/l-cheek-volume-decr", 0.15), ("cheek/r-cheek-volume-decr", 0.15), ("nose/nose-point-width-decr", 0.2), ("mouth/mouth-lowerlip-volume-incr", 0.2), ("chin/chin-width-decr", 0.15)],
                               "#a9bfd0", "#1d1d22", skirt_hem=0.27),
    "woman_b": lambda: v_woman("woman_b", "middle_asian_f", 0.68, [("head/head-round", 0.3), ("head/head-fat-incr", 0.2), ("cheek/l-cheek-volume-incr", 0.25), ("cheek/r-cheek-volume-incr", 0.25), ("nose/nose-flaring-incr", 0.2), ("mouth/mouth-angles-down", 0.2), ("eyes/l-eye-bag-incr", 0.4), ("eyes/r-eye-bag-incr", 0.4)],
                               "#4b4f5e", "#25242a", skirt_hem=None, hair="bun", weight=0.55, height=0.3),
    # rickshaw pullers (each GLB includes the cart)
    "xu": v_xu,
    "sikh": v_sikh,
    # the two playable lives as other people see them (portraits on #/select): Bhag Singh at the Chekiang Road
    # corner and in the line (Zhou's and Lyle's days), Zhou Desheng pulling Chen Liang up to the corner (Bhag's)
    "bhag": lambda: v_sikh("bhag", age=0.5, turban="#7a2421", turban_size=1.35, cross_belt=True,
                           extra_ident=(("eyebrows/eyebrows-angle-down", 0.25), ("chin/chin-width-incr", 0.15))),
    "zhou": lambda: v_puller("zhou", "middle_asian", 0.56, [("head/head-oval", 0.35), ("cheek/l-cheek-volume-decr", 0.45), ("cheek/r-cheek-volume-decr", 0.45),
                                                          ("cheek/l-cheek-bones-incr", 0.35), ("cheek/r-cheek-bones-incr", 0.35), ("eyes/l-eye-bag-incr", 0.3), ("eyes/r-eye-bag-incr", 0.3),
                                                          ("mouth/mouth-angles-down", 0.3), ("eyebrows/eyebrows-angle-down", 0.25)],
                             "#34486b", "#2c3340", hat="wide_straw", drape_towel=True, tan="#8f6142", body="#2b211b", weight=0.3, stubble=0.85, coat_noise=0.14),
    "constable": v_constable,
    # Sergeant Rowe, a British sergeant of the SMP (composite): until now he wore the Chinese constable's face, which
    # showed close to in the charge room; the same uniform (tinted darker in the game) on a European
    "rowe": lambda: v_constable("rowe", [("head/head-oval", 0.3), ("chin/chin-prominent-incr", 0.3), ("nose/nose-hump-incr", 0.3), ("nose/nose-scale-vert-incr", 0.25), ("eyebrows/eyebrows-trans-down", 0.25), ("mouth/mouth-scale-horiz-decr", 0.1)],
                                age=0.6, height=0.64, weight=0.56, skin="middle_cauc", tone="#d2a88c", race=CAUC, brow_tone="#5a4030"),
    # older and rounder in the face, shorter and heavier
    "constable_b": lambda: v_constable("constable_b", [("head/head-round", 0.35), ("cheek/l-cheek-volume-incr", 0.3), ("cheek/r-cheek-volume-incr", 0.3), ("nose/nose-flaring-incr", 0.3), ("nose/nose-scale-vert-decr", 0.15), ("eyes/l-eye-bag-incr", 0.3), ("eyes/r-eye-bag-incr", 0.3), ("mouth/mouth-lowerlip-volume-incr", 0.2)],
                                       age=0.62, height=0.5, weight=0.56, skin="middle_asian", tone="#b38a6a"),
    # young and lean, a long face and a narrow nose
    "constable_c": lambda: v_constable("constable_c", [("head/head-oval", 0.4), ("chin/chin-height-incr", 0.25), ("cheek/l-cheek-bones-incr", 0.3), ("cheek/r-cheek-bones-incr", 0.3), ("nose/nose-scale-horiz-decr", 0.2), ("nose/nose-hump-incr", 0.15), ("eyebrows/eyebrows-angle-up", 0.2), ("mouth/mouth-scale-horiz-incr", 0.1)],
                                       age=0.46, height=0.6, weight=0.38, skin="young_asian", tone="#c49a78"),
    "puller_a": lambda: v_puller("puller_a", "middle_asian", 0.55, [("head/head-square", 0.25), ("cheek/l-cheek-bones-incr", 0.35), ("cheek/r-cheek-bones-incr", 0.35), ("cheek/l-cheek-volume-decr", 0.3), ("cheek/r-cheek-volume-decr", 0.3), ("nose/nose-flaring-incr", 0.25), ("mouth/mouth-scale-horiz-incr", 0.15)],
                                 "#3e4c63", "#2c3340", hat="straw", body="#2b211b"),
    "puller_b": lambda: v_puller("puller_b", "young_asian", 0.5, [("head/head-oval", 0.3), ("chin/chin-prominent-incr", 0.25), ("nose/nose-scale-horiz-incr", 0.2), ("eyebrows/eyebrows-angle-up", 0.25), ("cheek/l-cheek-volume-decr", 0.2), ("cheek/r-cheek-volume-decr", 0.2)],
                                 "#cfc3a8", "#3e4c63", hat=None, tan="#a57452", body="#8f6a2c"),
}


def skirt_penetration(P, act, N):
    """Max distance (mm) any trouser / stocking / shoe vertex above the hem sits outside the skirt over the
    clip. Inside/outside by a horizontal ray from the skirt axis through the vertex (at the vertex's own
    height): if the ray meets the skirt before reaching the vertex, the vertex is outside."""
    rig = P.rig
    sk = bpy.data.objects[P.meta["skirt"]]
    legs = [o for o, *_ in P.parts if o.name.startswith(("Trousers", "Shoes", "Stockings"))]
    hem = P.meta.get("hem") or 0.2
    rig.animation_data.action = act
    worst, tested = 0.0, 0
    from mathutils.bvhtree import BVHTree
    for fr in range(N):
        bpy.context.scene.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        ske = sk.evaluated_get(dg)
        me = ske.to_mesh()
        verts = [ske.matrix_world @ v.co for v in me.vertices]
        bvh = BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons])
        top = max(v.z for v in verts)
        ring = [v for v in verts if v.z > top - 0.02]
        c = sum(ring, Vector()) / len(ring)
        ske.to_mesh_clear()
        for o in legs:
            oe = o.evaluated_get(dg)
            m2 = oe.to_mesh()
            for v in m2.vertices:
                w = oe.matrix_world @ v.co
                if w.z < hem + 0.01 or w.z > top - 0.03:
                    continue
                tested += 1
                origin = Vector((c.x, c.y, w.z))
                d = w - origin
                if d.length < 1e-4:
                    continue
                hit, nrm, _, dist = bvh.ray_cast(origin, d.normalized(), d.length)
                if hit is not None:  # the skirt wall lies between the axis and the vertex: outside
                    out = d.length - dist
                    if out > worst:
                        worst = out
                        P.meta["gown_worst"] = (o.name, fr, round(w.x, 3), round(w.y, 3), round(w.z, 3))
            oe.to_mesh_clear()
    rig.animation_data.action = None
    P.meta["gown_tested"] = tested
    if tested == 0:
        print(f"GOWN WARNING {P.name}: no leg vertices above the hem were tested")
        return float("nan")
    return worst * 1000


def build_puller(P, name):
    L.add_bones(P, [("cart", (0, AXLE_Y, AXLE_Z), (0, AXLE_Y, AXLE_Z + 0.2), "Root"),
                    ("wheel_l", (TRACK, AXLE_Y, AXLE_Z), (TRACK + 0.1, AXLE_Y, AXLE_Z), "cart"),
                    ("wheel_r", (-TRACK, AXLE_Y, AXLE_Z), (-TRACK - 0.1, AXLE_Y, AXLE_Z), "cart")])
    Z = A.Poser(P)
    # reference pose: standing between the shafts, arms hanging a little forward, fists closed
    A.reset_pose(P.rig)
    A.move_pelvis(P.rig, (0, 0, -0.02))
    A.rotate_bone(P.rig, "pelvis", (1, 0, 0), 2)
    A.upper_body(Z, lean=7.0)
    A.standing_legs(Z)
    wrists = {"l": Vector((0.245, -0.2, 0.92)), "r": Vector((-0.245, -0.2, 0.92))}
    for s in "lr":
        sx = 1 if s == "l" else -1
        Z.arm(s, wrists[s], Vector((sx * 0.35, 1.0, 0.1)))
        A.aim_bone(P.rig, f"hand_{s}", Vector((sx * 0.05, -0.3, -1.0)))
    Z.curl(78)
    grips = {s: A.grip_center(Z, s) for s in "lr"}
    A.reset_pose(P.rig)
    shafts = cart(P, Z, grips)
    clips = []
    act, N, frames, e1 = A.clip_pull(Z, "Pull", shafts, wrists, PULL, lean=13.0)
    clips.append((act, N))
    d1 = A.foot_drift(Z, act, N, PULL["v"])
    c1 = A.hand_contact(Z, act, N, shafts)
    act2, N2, frames2, e2 = A.clip_pull(Z, "PullWalk", shafts, wrists, PULL_WALK, lean=10.0)
    clips.append((act2, N2))
    d2 = A.foot_drift(Z, act2, N2, PULL_WALK["v"])
    c2 = A.hand_contact(Z, act2, N2, shafts)
    act3, N3, e3 = A.clip_pull_idle(Z, "PullIdle", shafts, wrists, width=PULL["width"])
    clips.append((act3, N3))
    c3 = A.hand_contact(Z, act3, N3, shafts)
    print(f"DRIFT {name} pull v={PULL['v']} max={d1[0] * 1000:.1f}mm {d1[1]} | pullwalk v={PULL_WALK['v']} max={d2[0] * 1000:.1f}mm")
    print(f"CONTACT {name} grip-to-shaft max: pull {c1 * 1000:.1f}mm, pullwalk {c2 * 1000:.1f}mm, idle {c3 * 1000:.1f}mm")
    P.meta.update(pull_speed=PULL["v"], pullwalk_speed=PULL_WALK["v"], drift_pull_mm=round(d1[0] * 1000, 1), drift_pullwalk_mm=round(d2[0] * 1000, 1),
                  contact_mm=round(max(c1, c2, c3) * 1000, 1))
    A.push(Z, clips)
    return clips


def build(name):
    P = CAST[name]()
    # the glTF exporter turns frames into seconds at the scene's rate: the factory scene is 24 fps, the clips are
    # keyed at 30, so without this every clip played at 80% speed in the game (planted feet skated forward)
    bpy.context.scene.render.fps = A.FPS
    bpy.context.scene.render.fps_base = 1.0
    kind = P.meta.get("kind", "walker")
    if kind == "puller":
        clips = build_puller(P, name)
        L.finalize(P)
        # glTF axes: (x, y, z)_blender -> (x, z, -y)
        sr = SEAT_ROOT
        extras = {"variant": name, "pull_speed": PULL["v"], "pullwalk_speed": PULL_WALK["v"], "wheel_r": WHEEL_R,
                  "seat": [sr[0], sr[2], -sr[1]], "length": 2.4}
        path, n = L.export(P, OUT, extras)
        render_previews(P, name, clips, idle="PullIdle")
        with open(os.path.join(PREV, f"{name}.json"), "w") as f:
            json.dump({"tris": n, "kb": os.path.getsize(path) // 1024, **{k: P.meta[k] for k in ("drift_pull_mm", "drift_pullwalk_mm", "contact_mm", "pull_speed", "pullwalk_speed")}}, f)
        return
    Z = A.Poser(P)
    clips = []
    drift = None
    if kind in ("stall", "sentry"):
        if kind == "stall":
            clips.append(A.clip_idle(Z, "Idle", 5, "plain", amp=0.9))
            clips.append(A.clip_idle(Z, "IdleB", 6, "clasp", amp=0.7))
            clips.append(A.clip_serve(Z, "Serve"))
        else:
            for nm, style, sec in P.meta["idles"]:
                clips.append(A.clip_idle(Z, nm, sec, style, amp=0.6))
            if P.meta.get("walks_too"):  # a sentry who also walks (the sergeant leading Lyle in through the gate)
                gait = dict(GAIT["walk"])
                gait["v"] = round(gait["v"] * min(1.0, sum(Z.L["l"]) / 0.79) ** 1.6, 3)
                act, N, _ = A.clip_walk(Z, "Walk", **gait)
                clips.append((act, N))
                P.meta["walk_speed"] = gait["v"]
        A.push(Z, clips)
        L.finalize(P)
        path, n = L.export(P, OUT, {"variant": name, "walk_speed": P.meta.get("walk_speed", 0.0)})
        render_previews(P, name, clips, idle=clips[0][0].name)
        with open(os.path.join(PREV, f"{name}.json"), "w") as f:
            json.dump({"tris": n, "kb": os.path.getsize(path) // 1024}, f)
        return
    if kind == "walker":
        gait = dict(GAIT[P.meta.get("gait", "walk")])
        legs = sum(Z.L["l"])
        gait["v"] = round(gait["v"] * min(1.0, legs / 0.79) ** 1.6, 3)  # shorter legs, shorter stride (no crouch)
        print(f"LEGS {name} {legs:.3f} -> v {gait['v']}")
        clips.append(A.clip_idle(Z, "Idle", 4, "plain"))
        clips.append(A.clip_idle(Z, "IdleB", 5, P.meta.get("idle_b", "behind"), amp=0.8))
        spec = None if PROC else MOCAP.get(name)
        # trying settings: MOCAP_OVERRIDE='{"src": "82_11", ...}' (dev only: replaces Walk's arguments as given,
        # after TEMPO has scaled the table, and drops WalkB)
        if spec and os.environ.get("MOCAP_OVERRIDE"):
            spec = {"Walk": {**spec["Walk"], **json.loads(os.environ["MOCAP_OVERRIDE"])}}
        walks = {}
        if spec:
            for cn, kw in spec.items():
                act, N, info = A.clip_mocap(Z, cn, **kw)
                clips.append((act, N))
                d = A.foot_drift(Z, act, N, info["v"])
                pen = None
                if P.meta.get("skirt"):
                    pen = skirt_penetration(P, act, N)
                    print(f"GOWN {name} {cn} max leg outside skirt = {pen:.1f} mm over {P.meta.get('gown_tested')} vertex-frames, worst at {P.meta.get('gown_worst')} hem={P.meta.get('hem')}")
                walks[cn] = dict(v=info["v"], T=info["T"], src=info["src"], contact=info["contact"], drift_mm=round(d[0] * 1000, 1),
                                 pen_mm=None if pen is None or pen != pen else round(pen, 1))
                print(f"DRIFT {name} {cn} ({info['src']}) v={info['v']} T={info['T']} max={d[0] * 1000:.1f}mm per={ {k: round(x * 1000, 1) for k, x in d[1].items()} }")
            gait["v"] = walks["Walk"]["v"]
            drift = (max(w["drift_mm"] for w in walks.values()) / 1000, {})
            P.meta["gown_pen_mm"] = walks["Walk"]["pen_mm"]
        else:
            act, N, frames = A.clip_walk(Z, "Walk", **gait)
            clips.append((act, N))
            drift = A.foot_drift(Z, act, N, gait["v"])
            print(f"DRIFT {name} walk v={gait['v']} T={gait['T']} max={drift[0] * 1000:.1f}mm per={ {k: round(v * 1000, 1) for k, v in drift[1].items()} }")
            if P.meta.get("skirt"):
                pen = skirt_penetration(P, act, N)
                P.meta["gown_pen_mm"] = None if pen != pen else round(pen, 1)
                print(f"GOWN {name} max leg outside skirt = {pen:.1f} mm over {P.meta.get('gown_tested')} vertex-frames, worst at {P.meta.get('gown_worst')} hem={P.meta.get('hem')}")
        clips.append(A.clip_sit(Z, "Sit"))
        P.meta["walk_speed"] = gait["v"]
        P.meta["walks"] = walks
    A.push(Z, clips)
    L.finalize(P)
    extras = {"walk_speed": P.meta.get("walk_speed", 0.0), "variant": name}
    if P.meta.get("walks"):
        # per walk clip: speed (timeScale = speed / v) and per-frame planted flags for the game's foot lock
        extras["walks"] = json.dumps({k: {"v": w["v"], "contact": w["contact"]} for k, w in P.meta["walks"].items()})
    path, n = L.export(P, OUT, extras)
    render_previews(P, name, clips)
    with open(os.path.join(PREV, f"{name}.json"), "w") as f:
        json.dump({"tris": n, "kb": os.path.getsize(path) // 1024, "drift_mm": None if drift is None else round(drift[0] * 1000, 1),
                   "walk_speed": P.meta.get("walk_speed"), "gown_pen_mm": P.meta.get("gown_pen_mm"), "drift_per_mm": None if drift is None else {k: round(v * 1000, 1) for k, v in drift[1].items()},
                   "walks": {k: {kk: vv for kk, vv in w.items() if kk != "contact"} for k, w in (P.meta.get("walks") or {}).items()}}, f)


# ------------------------------------------------------------------------------------------------ previews
def stage():
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.resolution_x, scn.render.resolution_y = 600, 800
    scn.render.film_transparent = False
    scn.view_settings.view_transform = "AgX"
    try:
        scn.eevee.taa_render_samples = 24
    except Exception:
        pass
    w = bpy.data.worlds.new("W")
    scn.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.68, 0.6, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    for nm, kind, energy, rot, loc in (("Sun", "SUN", 2.6, (55, 0, 35), (0, 0, 0)), ("Fill", "AREA", 80, (70, 0, -40), (-1.5, -1.8, 1.7)), ("Rim", "AREA", 145, (50, 0, 145), (1.2, 1.4, 2.7))):
        Lt = bpy.data.objects.new(nm, bpy.data.lights.new(nm, kind))
        Lt.data.energy = energy
        Lt.rotation_euler = tuple(math.radians(a) for a in rot)
        Lt.location = loc
        if kind == "AREA":
            Lt.data.size = 2
        scn.collection.objects.link(Lt)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    gp = bpy.context.object
    m = bpy.data.materials.new("Ground")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.38, 0.33, 1)
    gp.data.materials.append(m)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scn.collection.objects.link(cam)
    scn.camera = cam
    return cam


def shot(cam, target, dist, lens, yaw, name, res=(600, 800), height=None):
    scn = bpy.context.scene
    scn.render.resolution_x, scn.render.resolution_y = res
    t = Vector(target)
    cam.location = t + Vector((math.sin(math.radians(yaw)) * dist, -math.cos(math.radians(yaw)) * dist, 0.03 if height is None else height))
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.use_dof = dist <= 1.5
    cam.data.dof.focus_distance = (t - cam.location).length
    cam.data.dof.aperture_fstop = 5.6
    cam.data.lens = lens
    scn.render.filepath = os.path.join(PREV, name)
    bpy.ops.render.render(write_still=True)


def set_clip(P, clip, frame):
    rig = P.rig
    rig.animation_data.action = bpy.data.actions[clip]
    bpy.context.scene.frame_set(frame)


def render_previews(P, name, clips, idle="Idle"):
    cam = stage()
    eye = P.eyeL.z
    set_clip(P, idle, 0)
    shot(cam, (0, 0, eye - 0.06), 1.5, 50, 20, f"{name}-1p5m.png")
    shot(cam, (0, 0, eye - 0.75), 6.0, 50, 25, f"{name}-6m.png", height=-0.05)
    if name.startswith("western_"):
        set_clip(P, "Walk", 6)
        shot(cam, (0, 0, eye - 0.48), 2.25, 58, 170, f"{name}-back-walk.png")
    if SHEETS:
        for clip, n in [(a.name, n) for a, n in clips]:
            if clip in ("Walk", "Pull", "PullWalk"):
                wide = clip.startswith("Pull")
                for i in range(8):
                    set_clip(P, clip, round(i * n / 8))
                    shot(cam, (0, 0.9 if wide else 0, 0.85), 5.5 if wide else 4.0, 50, 90, f"{name}-{clip}-{i}.png", res=(560, 640) if wide else (400, 640))
            elif clip in ("Sit", "IdleB", "AtEase", "Serve", "PullIdle"):
                set_clip(P, clip, 0)
                shot(cam, (0, 0, 0.85), 4.0, 50, 35, f"{name}-{clip}.png", res=(400, 640))
    P.rig.animation_data.action = None


for nm in WHICH:
    build(nm)
