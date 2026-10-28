"""Gait lab: look at a crowd GLB's walk the way a gait lab would, before and after a change.

1) In Blender (renders + joint-angle curves straight from an exported GLB, so "before" and "after" are measured
   the same way):
     blender --background --factory-startup --python blender/people_gaitlab.py -- <model.glb> <Clip> <outdir> [tag] [--frames 8]
   writes <outdir>/<tag>-<model>-<Clip>-{side,q34,front}-<i>.png and <tag>-<model>-<Clip>.json (per-frame metrics).
2) In plain Python (PIL + matplotlib):
     python3 blender/people_gaitlab.py sheet <outdir> <tag> <model> <Clip> <out.png> [title]   (one 3-row cycle strip)
     python3 blender/people_gaitlab.py chart <out.png> <json>...                                (knee / pelvis / arm curves)
The camera follows the root, which moves at the clip's own speed over a checker floor, so planted feet should
stay on the same checker square.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def blender_main(argv):
    import bpy
    from mathutils import Vector
    import numpy as np
    import people_mocap as M

    glb, clip, out = argv[0], argv[1], argv[2]
    tag = argv[3] if len(argv) > 3 and not argv[3].startswith("--") else "x"
    nfr = int(argv[argv.index("--frames") + 1]) if "--frames" in argv else 8
    speed = float(argv[argv.index("--speed") + 1]) if "--speed" in argv else None
    os.makedirs(out, exist_ok=True)
    model = os.path.splitext(os.path.basename(glb))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # import at 30 fps, so a frame here is 1/30 s of the game's clock (a clip exported at the wrong rate shows up
    # as the wrong frame count and as foot slide, instead of hiding behind a matching import rate)
    bpy.context.scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=glb)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.endswith("_lod1"):
            o.hide_render = True
    # clip speed from the GLB extras (the importer keeps them as custom properties)
    if speed is None:
        speed = 0.0
        for o in bpy.data.objects:
            for k in (f"{clip.lower()}_speed", "walk_speed" if clip.startswith("Walk") else "", "pull_speed" if clip == "Pull" else "",
                      "pullwalk_speed" if clip == "PullWalk" else ""):
                if k and k in o.keys():
                    speed = float(o[k])
                    break
            if speed:
                break
        # per-clip speeds (people_build.py extras "walks": {clip: {v, contact}})
        for o in bpy.data.objects:
            if "walks" in o.keys():
                try:
                    walks = json.loads(o["walks"])
                except Exception:
                    walks = {}
                if clip in walks:
                    speed = float(walks[clip]["v"])
    act = bpy.data.actions.get(clip) or next(a for a in bpy.data.actions if a.name.startswith(clip))
    rig.animation_data_create()
    rig.animation_data.action = act
    # Blender 5 layered actions need a slot
    try:
        if act.slots:
            rig.animation_data.action_slot = act.slots[0]
    except AttributeError:
        pass
    f0, f1 = act.frame_range
    N = int(round(f1 - f0))
    scn = bpy.context.scene
    scn.render.fps = 30

    # --- metrics (every frame)
    pb = rig.pose.bones
    W = rig.matrix_world

    def hp(n):
        return np.array(W @ pb[n].head)

    def tp(n):
        return np.array(W @ pb[n].tail)

    keys = dict(hipL="thigh_l", hipR="thigh_r", kneeL="calf_l", kneeR="calf_r", ankL="foot_l", ankR="foot_r", toeL="ball_l", toeR="ball_r",
                shL="upperarm_l", shR="upperarm_r", elbL="lowerarm_l", elbR="lowerarm_r", wrL="hand_l", wrR="hand_r", neck="neck_01", head="head")
    J = {k: [] for k in list(keys) + ["headTop", "pelvisC"]}
    feet = {"l": [], "r": []}
    for fr in range(N):
        scn.frame_set(int(f0) + fr)
        for k, n in keys.items():
            J[k].append(hp(n))
        J["headTop"].append(tp("head"))
        J["pelvisC"].append((hp("thigh_l") + hp("thigh_r")) / 2)
        t = fr / 30
        for s in "lr":
            # ankle and ball joints, in world with the root moving at v (glTF has no bone tails: the importer's
            # ball tail is a guess, so it isn't used)
            pts = [hp(f"foot_{s}"), hp(f"ball_{s}")]
            feet[s].append([p - np.array([0, speed * t, 0]) for p in pts])
    J = {k: np.array(v) for k, v in J.items()}
    m = M.metrics_from_points(J, (0, -1, 0))
    res = {"model": model, "clip": clip, "tag": tag, "frames": N, "speed": speed,
           "curves": {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in m.items()}, "summary": M.summary(m)}
    # foot slide: horizontal travel (world) of the ankle / ball / toe tip while it is within 4 mm of its lowest,
    # over two cycles so stances across the loop point stay whole
    slide = {}
    for s in "lr":
        arr = np.array(feet[s])  # (N, 2 pts, 3), world for the first cycle
        worst = 0.0
        for k in range(arr.shape[1]):
            c = arr[:, k, 2] < arr[:, k, 2].min() + 0.004
            seg = []
            for fu in range(2 * N):
                fr = fu % N
                if c[fr]:
                    seg.append(arr[fr, k, :2] - np.array([0, speed * (fu // N) * N / 30]))
                else:
                    if len(seg) > 1:
                        a = np.array(seg)
                        worst = max(worst, float(np.max(np.linalg.norm(a[:, None] - a[None], axis=-1))))
                    seg = []
        slide[s] = round(worst * 1000, 1)
    res["contact_slide_mm"] = slide
    with open(os.path.join(out, f"{tag}-{model}-{clip}.json"), "w") as f:
        json.dump(res, f)
    print("GAITLAB", json.dumps({"model": model, "clip": clip, "speed": speed, "N": N, **res["summary"], "slide": slide}))

    # --- renders
    scn.render.engine = "BLENDER_EEVEE"
    scn.view_settings.view_transform = "AgX"
    try:
        scn.eevee.taa_render_samples = 16
    except Exception:
        pass
    w = bpy.data.worlds.new("W")
    scn.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.68, 0.6, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA") or (o.type == "MESH" and o.name in ("Cube", "Icosphere")):
            bpy.data.objects.remove(o)
    for nm, kind, energy, rot, loc in (("Sun", "SUN", 2.6, (55, 0, 35), (0, 0, 0)), ("Fill", "AREA", 80, (70, 0, -40), (-1.5, -1.8, 1.7))):
        Lt = bpy.data.objects.new(nm, bpy.data.lights.new(nm, kind))
        Lt.data.energy = energy
        Lt.rotation_euler = tuple(math.radians(a) for a in rot)
        Lt.location = loc
        scn.collection.objects.link(Lt)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    gp = bpy.context.object
    mat = bpy.data.materials.new("Checker")
    mat.use_nodes = True
    nt = mat.node_tree
    ck = nt.nodes.new("ShaderNodeTexChecker")
    ck.inputs["Scale"].default_value = 60  # 1 m squares... 60 m plane / 60 = 1 m; use 0.25 m squares below
    ck.inputs["Scale"].default_value = 240
    ck.inputs["Color1"].default_value = (0.46, 0.42, 0.36, 1)
    ck.inputs["Color2"].default_value = (0.36, 0.33, 0.29, 1)
    nt.links.new(ck.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    gp.data.materials.append(mat)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scn.collection.objects.link(cam)
    scn.camera = cam
    cam.data.lens = 50
    scn.render.resolution_x, scn.render.resolution_y = 380, 600
    views = {"side": (90, 4.2, 0.9), "q34": (35, 4.2, 1.0), "front": (0, 4.2, 1.0)}
    for i in range(nfr):
        fr = round(i * N / nfr)
        scn.frame_set(int(f0) + fr)
        y = -speed * fr / 30
        rig.location = (0, y, 0)
        for vn, (yaw, dist, h) in views.items():
            t = Vector((0, y, 0.88))
            cam.location = t + Vector((math.sin(math.radians(yaw)) * dist, -math.cos(math.radians(yaw)) * dist, h - 0.88 + 0.05))
            cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
            scn.render.filepath = os.path.join(out, f"{tag}-{model}-{clip}-{vn}-{i}.png")
            bpy.ops.render.render(write_still=True)


def sheet(outdir, tag, model, clip, dst, title=""):
    from PIL import Image, ImageDraw, ImageFont
    rows = []
    for vn in ("side", "q34", "front"):
        ims = []
        i = 0
        while os.path.exists(os.path.join(outdir, f"{tag}-{model}-{clip}-{vn}-{i}.png")):
            ims.append(Image.open(os.path.join(outdir, f"{tag}-{model}-{clip}-{vn}-{i}.png")).convert("RGB"))
            i += 1
        if ims:
            rows.append(ims)
    w, h = rows[0][0].size
    head = 44
    S = Image.new("RGB", (w * len(rows[0]), h * len(rows) + head), (238, 233, 226))
    for r, ims in enumerate(rows):
        for c, im in enumerate(ims):
            S.paste(im, (c * w, head + r * h))
    d = ImageDraw.Draw(S)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Songti.ttc", 22)
    except Exception:
        font = ImageFont.load_default()
    js = os.path.join(outdir, f"{tag}-{model}-{clip}.json")
    extra = ""
    if os.path.exists(js):
        R = json.load(open(js))
        s = R["summary"]
        extra = (f"   v {R['speed']:.2f} m/s · knee {s['knee_L_min']:.0f}–{s['knee_L_max']:.0f}° · pelvis yaw {s['pelvis_yaw_max'] - s['pelvis_yaw_min']:.0f}° · "
                 f"thorax yaw {s['thorax_yaw_max'] - s['thorax_yaw_min']:.0f}° · arm {s['shoulder_L_max'] - s['shoulder_L_min']:.0f}° · step width {s['step_width'] * 100:.0f} cm")
    d.text((10, 10), f"{title or model + ' ' + clip} [{tag}]{extra}", fill=(30, 28, 26), font=font)
    S.save(dst)


NORMS = {  # healthy adult walking, typical ranges (Perry & Burnfield, Gait Analysis; Winter, Biomechanics of Human Movement)
    "knee": "knee: ~5° at heel strike, 15–20° loading, ~5° late stance, 60–65° peak in swing",
    "pelvis_yaw": "pelvis rotation: ±4–5° (8–10° total)",
    "pelvis_obliq": "pelvic obliquity: ±4° (≈8° total)",
    "thorax_yaw": "thorax counter-rotates against the pelvis",
    "shoulder": "arm swing at the shoulder: ≈30–40° total, opposite the same-side leg",
    "head_pitch": "head pitch held within a few degrees",
}


def chart(dst, files):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    panels = [("knee_L", "knee flexion L (°)"), ("hip_L", "thigh angle L (° fwd)"), ("pelvis_yaw", "pelvis rotation (°)"), ("pelvis_obliq", "pelvic obliquity (°)"),
              ("thorax_yaw", "thorax rotation (°)"), ("shoulder_L", "arm swing L (° fwd)"), ("elbow_L", "elbow flexion L (°)"), ("head_pitch", "head pitch (°)"),
              ("head_z", "head height (cm, minus mean)")]
    fig, axes = plt.subplots(3, 3, figsize=(15, 10))
    for fn in files:
        R = json.load(open(fn))
        lab = f"{R['tag']} {R['model']} {R['clip']}"
        for ax, (k, t) in zip(axes.flat, panels):
            y = np.array(R["curves"][k])
            if k == "head_z":
                y = (y - y.mean()) * 100
            x = np.linspace(0, 100, len(y), endpoint=False)
            ax.plot(x, y, lw=2, label=lab, ls="--" if R["tag"] == "before" else "-")
            ax.set_title(t, fontsize=10)
            ax.set_xlabel("% of gait cycle (left heel strike = 0)", fontsize=8)
    axes.flat[0].legend(fontsize=7)
    fig.text(0.01, 0.005, " · ".join(NORMS.values()), fontsize=7)
    plt.tight_layout(rect=(0, 0.02, 1, 1))
    plt.savefig(dst, dpi=80)


if __name__ == "__main__":
    if "--" in sys.argv:
        blender_main(sys.argv[sys.argv.index("--") + 1:])
    elif len(sys.argv) > 1 and sys.argv[1] == "sheet":
        sheet(*sys.argv[2:])
    elif len(sys.argv) > 1 and sys.argv[1] == "chart":
        chart(sys.argv[2], sys.argv[3:])
