"""Run INSIDE Unreal Engine 5.6+ (Tools > Execute Python Script…), not in Blender.

Exports every MetaHuman in the open project for the Nanking Road crowd pipeline:
  assets-src/metahuman/<Name>/face.fbx      the face skeletal mesh with all LODs (we keep one low LOD)
  assets-src/metahuman/<Name>/body.fbx      the body skeletal mesh (only used for the neck join and skin tone)
  assets-src/metahuman/<Name>/extra_*.fbx   eyes, teeth, eyelashes, hair / brow / beard *cards* meshes if present
  assets-src/metahuman/<Name>/tex/*.tga     every texture under the character's folder
  assets-src/metahuman/common/tex/*.tga     shared MetaHuman textures (eyes, teeth) under /Game/MetaHumans/Common
  assets-src/metahuman/manifest.json        what was exported, with asset paths

blender/people_metahead.py then turns each face into a head for the existing MPFB bodies.
"""
import json
import os
import unreal

PROJECT = os.path.expanduser("~/Desktop/Projects/whose-shanghai")
OUT = os.path.join(PROJECT, "assets-src", "metahuman")
ROOT = "/Game/MetaHumans"
os.makedirs(OUT, exist_ok=True)

reg = unreal.AssetRegistryHelpers.get_asset_registry()


def assets_under(path):
    return [a for a in reg.get_assets_by_path(path, recursive=True)]


def cls(a):
    try:
        return str(a.asset_class_path.asset_name)
    except AttributeError:
        return str(a.asset_class)


def export(obj, filename, fbx=True):
    task = unreal.AssetExportTask()
    task.object = obj
    task.filename = filename
    task.automated = True
    task.prompt = False
    task.replace_identical = True
    if fbx:
        opt = unreal.FbxExportOption()
        opt.level_of_detail = True          # all LODs; Blender keeps one
        opt.export_morph_targets = True
        opt.collision = False
        opt.vertex_color = True
        opt.fbx_export_compatibility = unreal.FbxExportCompatibility.FBX_2013
        task.options = opt
    ok = unreal.Exporter.run_asset_export_task(task)
    unreal.log(f"[crowd] {'ok ' if ok else 'FAIL'} {obj.get_path_name()} -> {filename}")
    return ok


manifest = {"characters": {}, "common": []}
folders = sorted({str(a.package_path) for a in assets_under(ROOT)})
names = sorted({p.split("/")[3] for p in folders if p.count("/") >= 3 and p.split("/")[3] != "Common"})
for name in names:
    base = f"{ROOT}/{name}"
    out = os.path.join(OUT, name)
    os.makedirs(os.path.join(out, "tex"), exist_ok=True)
    rec = {"meshes": [], "textures": []}
    for a in assets_under(base):
        c, an = cls(a), str(a.asset_name)
        if c == "SkeletalMesh" or (c == "StaticMesh" and any(k in an.lower() for k in ("card", "helmet", "hair", "brow", "beard", "mustache", "lash"))):
            low = an.lower()
            tag = "face" if "face" in low else "body" if "body" in low and "face" not in low else "extra_" + an
            fn = os.path.join(out, f"{tag}.fbx")
            if export(a.get_asset(), fn):
                rec["meshes"].append({"asset": str(a.package_name), "file": os.path.relpath(fn, OUT), "class": c})
        elif c == "Texture2D":
            fn = os.path.join(out, "tex", f"{an}.tga")
            if export(a.get_asset(), fn, fbx=False):
                rec["textures"].append({"asset": str(a.package_name), "file": os.path.relpath(fn, OUT)})
    manifest["characters"][name] = rec

common = f"{ROOT}/Common"
os.makedirs(os.path.join(OUT, "common", "tex"), exist_ok=True)
for a in assets_under(common):
    if cls(a) == "Texture2D":
        an = str(a.asset_name).lower()
        if any(k in an for k in ("eye", "sclera", "iris", "teeth", "cornea", "lash", "brow")):
            fn = os.path.join(OUT, "common", "tex", f"{a.asset_name}.tga")
            if export(a.get_asset(), fn, fbx=False):
                manifest["common"].append({"asset": str(a.package_name), "file": os.path.relpath(fn, OUT)})

with open(os.path.join(OUT, "manifest.json"), "w") as f:
    json.dump(manifest, f, indent=1)
unreal.log(f"[crowd] exported {len(manifest['characters'])} MetaHumans to {OUT}")
