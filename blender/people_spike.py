"""Feasibility spike for design v2 §4: one MPFB2 human (Chen Liang, 19, student) with MakeHuman CC0
skin, high-poly eyes, brows, lashes and hair, simple glTF-safe PBR materials, the game_engine rig.

Run:
  /opt/homebrew/bin/blender --background --factory-startup --python blender/people_spike.py -- public/models docs/screens/v2

Outputs: chen_liang_spike.glb, spike-face.png (1.2 m portrait), spike-body.png, and a stats line.
All MakeHuman assets used are CC0 (assets-src/mh, from makehuman_system_assets_cc0.zip).
"""
import addon_utils
import bpy
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "public/models")
PREV = os.path.abspath(argv[1] if len(argv) > 1 else "docs/screens/v2")
HERE = os.path.dirname(os.path.abspath(__file__))
MH = os.path.join(os.path.dirname(HERE), "assets-src", "mh")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)


def mpfb():
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    return HumanService, TargetService


def image(path):
    return bpy.data.images.load(path, check_existing=True)


def pbr(name, tex=None, color=(0.8, 0.8, 0.8, 1), rough=0.6, alpha=False, normal=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image(tex)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if alpha:
            nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
            m.blend_method = "CLIP" if hasattr(m, "blend_method") else None
            try:
                m.surface_render_method = "DITHERED"
            except Exception:
                pass
    else:
        b.inputs["Base Color"].default_value = color
    if normal:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = image(normal)
        n.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def assign(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)


def keep_group(o, group, thr=0.5):
    import bmesh
    gi = o.vertex_groups[group].index
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dl = bm.verts.layers.deform.active
    kill = [v for v in bm.verts if v[dl].get(gi, 0.0) < thr]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


def tris(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    o.evaluated_get(dg).to_mesh_clear()
    return n


def build():
    HS, TS = mpfb()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    d = TS.get_default_macro_info_dict()
    # a 19-year-old East Asian man, slight build; a composite, not any real person
    d.update(gender=1.0, age=0.44, muscle=0.5, weight=0.42, proportions=0.6, height=0.62)
    d["race"] = {"asian": 1.0, "caucasian": 0.0, "african": 0.0}
    human = HS.create_human(macro_detail_dict=d, feet_on_ground=True, scale=0.1)
    rig = HS.add_builtin_rig(human, "game_engine")
    eyes = HS.add_mhclo_asset(os.path.join(MH, "eyes/high-poly/high-poly.mhclo"), human, asset_type="Eyes", subdiv_levels=0, material_type="NONE")
    brows = HS.add_mhclo_asset(os.path.join(MH, "eyebrows/eyebrow006/eyebrow006.mhclo"), human, asset_type="Eyebrows", subdiv_levels=0, material_type="NONE")
    lashes = HS.add_mhclo_asset(os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.mhclo"), human, asset_type="Eyelashes", subdiv_levels=0, material_type="NONE")
    HAIR = os.environ.get("HAIR", "short02")
    hair = HS.add_mhclo_asset(os.path.join(MH, f"hair/{HAIR}/{HAIR}.mhclo"), human, asset_type="Hair", subdiv_levels=0, material_type="NONE")
    TS.bake_targets(human)
    if human.data.shape_keys:
        bpy.context.view_layer.objects.active = human
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for m in list(human.modifiers):
        if m.type in ("MASK", "SUBSURF"):
            human.modifiers.remove(m)
    keep_group(human, "body")  # drop MPFB helper geometry (hair/skirt/tights helpers, joint cubes)
    for o in (eyes, brows, lashes, hair):
        for m in list(o.modifiers):
            if m.type == "SUBSURF":
                o.modifiers.remove(m)

    skin = pbr("Skin", os.path.join(MH, "skins/young_asian_male/young_lightskinned_male_diffuse3.png"), rough=0.55)
    assign(human, skin)
    assign(eyes, pbr("Eyes", os.path.join(MH, "eyes/materials/brown_eye.png"), rough=0.08, alpha=True))
    assign(brows, pbr("Brows", os.path.join(MH, "eyebrows/eyebrow006/eyebrow006.png"), rough=0.8, alpha=True))
    assign(lashes, pbr("Lashes", os.path.join(MH, "eyelashes/eyelashes02/eyelashes02.png"), rough=0.8, alpha=True))
    assign(hair, pbr("Hair", os.path.join(os.path.dirname(MH), "mh_proc", f"{HAIR}_black.png"), rough=0.45, alpha=True))
    return rig, human, eyes, brows, lashes, hair


def stage():
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.resolution_x, scn.render.resolution_y = 900, 1100
    scn.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("W")
    scn.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.78, 0.72, 0.62, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.data.color = (1.0, 0.94, 0.84)
    sun.rotation_euler = (math.radians(55), 0, math.radians(35))
    scn.collection.objects.link(sun)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))
    fill.data.energy = 120
    fill.data.size = 2
    fill.location = (-1.5, -1.8, 1.7)
    fill.rotation_euler = (math.radians(70), 0, math.radians(-40))
    scn.collection.objects.link(fill)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scn.collection.objects.link(cam)
    scn.camera = cam
    return cam


def look(cam, target, dist, lens, height=None):
    t = Vector(target)
    cam.location = t + Vector((0.25 * dist, -dist, 0.05 if height is None else height))
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def main():
    rig, human, *rest = build()
    cam = stage()
    head_z = max(v.co.z for v in human.data.vertices) * human.scale.z
    look(cam, (0, 0, head_z - 0.11), 1.2, 85)
    bpy.context.scene.render.filepath = os.path.join(PREV, f"spike-face-{os.environ.get('HAIR', 'short02')}.png")
    bpy.ops.render.render(write_still=True)
    look(cam, (0, 0, head_z * 0.52), 4.0, 50, height=0.0)
    bpy.context.scene.render.filepath = os.path.join(PREV, "spike-body.png")
    bpy.ops.render.render(write_still=True)

    meshes = [human, *rest]
    total = sum(tris(o) for o in meshes)
    bpy.ops.object.select_all(action="DESELECT")
    for o in [rig, *meshes]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    path = os.path.join(OUT, "chen_liang_spike.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_image_format="WEBP", export_apply=False)
    print(f"SPIKE tris={total} meshes={len(meshes)} glb_kb={os.path.getsize(path) // 1024} height={head_z:.3f}")


main()
