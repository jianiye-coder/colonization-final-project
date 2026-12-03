"""Picture-book drawings of the crowd: Blender Freestyle ink lines over cel-flat colour, on paper.
A look test for the "illustrated people" direction (1920s 连环画 / woodcut picture-story books): if it holds,
the same render becomes 8-direction sprite sheets for the street.

  /opt/homebrew/bin/blender --background --factory-startup --python blender/people_inkdraw.py -- <glb dir> <out.png> name,name,...
"""
import math
import os
import sys
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = args[0], args[1]
NAMES = args[2].split(",")
MANHUA = "--manhua" in args  # 民国漫画: brush line, pale washes, fewer inner lines
COMIC = "--comic" in args    # Jenny's reference: clean thin line art, full flat colour, one shadow tone
FACEMARK = MANHUA or COMIC
PAPER = (0.93, 0.89, 0.80, 1)
INK = (0.12, 0.09, 0.075)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = "BLENDER_EEVEE"
scn.render.resolution_x, scn.render.resolution_y = 560 * len(NAMES), 900
scn.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("W")
scn.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = PAPER
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0


def cel(mat):
    """Base colour (with the atlas alpha) through a 3-tone ramp: lit, half, shade; a warm paper fill in shade."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    col_in = bsdf.inputs["Base Color"]
    src = col_in.links[0].from_socket if col_in.links else None
    alpha = bsdf.inputs["Alpha"].links[0].from_socket if bsdf.inputs["Alpha"].links else None
    for n in list(nt.nodes):
        if n.type == "OUTPUT_MATERIAL":
            out = n
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements
    if MANHUA:  # one soft shade, the rest is the wash
        e[0].position, e[0].color = 0.0, (0.84, 0.82, 0.80, 1)
        e[1].position, e[1].color = 0.22, (1.0, 1.0, 1.0, 1)
    elif COMIC:  # one clean shadow tone
        e[0].position, e[0].color = 0.0, (0.76, 0.73, 0.72, 1)
        e[1].position, e[1].color = 0.3, (1.0, 1.0, 1.0, 1)
    else:
        e[0].position, e[0].color = 0.0, (0.62, 0.58, 0.55, 1)
        e[1].position, e[1].color = 0.18, (0.82, 0.80, 0.76, 1)
        e.new(0.42).color = (1.0, 1.0, 1.0, 1)
    nt.links.new(diff.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    if src:
        nt.links.new(src, mix.inputs["A"])
    else:
        mix.inputs["A"].default_value = col_in.default_value
    nt.links.new(ramp.outputs["Color"], mix.inputs["B"])
    emit = nt.nodes.new("ShaderNodeEmission")
    if MANHUA:  # a pale watercolour wash: toward the paper, a little less saturated
        wash = nt.nodes.new("ShaderNodeMix")
        wash.data_type = "RGBA"
        wash.inputs["Factor"].default_value = 0.38
        nt.links.new(mix.outputs["Result"], wash.inputs["A"])
        wash.inputs["B"].default_value = PAPER
        nt.links.new(wash.outputs["Result"], emit.inputs["Color"])
    else:
        nt.links.new(mix.outputs["Result"], emit.inputs["Color"])
    if alpha:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(alpha, mx.inputs["Fac"])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(emit.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(emit.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "DITHERED"


x = 0.0
tops = []
for name in NAMES:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, f"{name}.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == "MESH" and o.name.endswith("_lod1"):
            bpy.data.objects.remove(o)
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    arm = next((o for o in new if o.type == "ARMATURE"), None)
    if arm and arm.animation_data:
        acts = [a for a in bpy.data.actions if a.name.startswith(("Idle", "PullIdle", "AtEase", "Watch"))]
        if acts:
            arm.animation_data.action = acts[0]
    for r in roots:
        r.rotation_mode = "XYZ"
        r.location.x += x
        r.rotation_euler.z += math.radians(32)  # three-quarter view
    for o in new:
        if o.type == "MESH" and FACEMARK:
            # mark the face (head-bone geometry in front of the ears): it gets only its outer contour
            hg = o.vertex_groups.get("head")
            if hg:
                hv = {v.index for v in o.data.vertices if any(x.group == hg.index and x.weight > 0.5 for x in v.groups)}
                marks = [all(i in hv for i in poly.vertices) for poly in o.data.polygons]
                at = o.data.attributes.get("freestyle_face") or o.data.attributes.new("freestyle_face", "BOOLEAN", "FACE")
                at.data.foreach_set("value", marks)
    for o in new:
        if o.type == "MESH":
            for m in o.data.materials:
                if m and m.use_nodes and not m.get("celled"):
                    cel(m)
                    m["celled"] = True
    x += 1.35 if not name.startswith("puller") else 3.0
    tops.append(x)

scn.frame_set(10)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
scn.collection.objects.link(sun)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scn.collection.objects.link(cam)
scn.camera = cam
cam.data.type = "ORTHO"
span = x - 0.6
cam.data.ortho_scale = max(span + 0.6, 2.3)
HH = int(os.environ.get("INK_H", "900"))
scn.render.resolution_y = HH
scn.render.resolution_x = int(HH * (span + 0.6) / 2.3)
scn.render.line_thickness = 1.6 * HH / 900
cx = (x - 1.35) / 2
cam.location = (cx, -12, 0.95)
cam.rotation_euler = (math.radians(90), 0, 0)

# Freestyle: brush ink lines with weight, silhouettes heavier than inner lines
scn.render.use_freestyle = True
scn.render.line_thickness_mode = "ABSOLUTE"
scn.render.line_thickness = 1.6
vl = scn.view_layers[0]
fs = vl.freestyle_settings
fs.crease_angle = math.radians(105 if MANHUA else 140 if COMIC else 128)
ls = fs.linesets[0] if fs.linesets else fs.linesets.new("ink")
ls.select_by_visibility = True
ls.select_silhouette = ls.select_border = ls.select_crease = ls.select_contour = ls.select_external_contour = True
if FACEMARK:
    ls.select_by_face_marks = True
    ls.face_mark_negation = "EXCLUSIVE"      # bodies: the full brush line
    ls.face_mark_condition = "ONE"
    head = fs.linesets.new("head")         # faces: just the outline, thin
    head.select_by_visibility = True
    head.select_by_face_marks = True
    head.face_mark_negation = "INCLUSIVE"
    head.face_mark_condition = "BOTH"
    head.select_crease = head.select_border = False
    head.select_silhouette = head.select_contour = head.select_external_contour = True
    hst = bpy.data.linestyles.new("head")
    hst.color, hst.thickness = ((0.07, 0.055, 0.05), 1.2) if COMIC else ((0.18, 0.14, 0.12), 1.8)
    head.linestyle = hst
st = ls.linestyle or bpy.data.linestyles.new("ink")
ls.linestyle = st
st.color = (0.16, 0.13, 0.11) if MANHUA else (0.07, 0.055, 0.05) if COMIC else INK
st.thickness = 2.6 if MANHUA else 1.5 if COMIC else 2.2
st.caps = "ROUND"
st.chaining = "PLAIN"
try:
    tm = st.thickness_modifiers.new("along", "ALONG_STROKE")
    tm.mapping = "CURVE"
    tm.value_min, tm.value_max = 0.4, 1.6
    cm = st.thickness_modifiers.new("calli", "CALLIGRAPHY")
    cm.thickness_min, cm.thickness_max = (0.3, 3.4) if MANHUA else (0.8, 1.7) if COMIC else (0.6, 2.6)
    st.geometry_modifiers.new("wobble", "PERLIN_NOISE_1D").amplitude = 1.4 if MANHUA else 0.25 if COMIC else 0.8
    if MANHUA:  # brush pressure: the line swells and thins along its length
        nm = st.thickness_modifiers.new("press", "NOISE")
        nm.amplitude, nm.period = 1.2, 18.0
except Exception as e:
    print("modifier", e)
scn.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("INKDRAW", OUT)
