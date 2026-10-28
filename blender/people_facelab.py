"""Face lab: build crowd heads without clips or export and render close portraits (front and 3/4).

  /opt/homebrew/bin/blender --background --factory-startup --python blender/people_facelab.py -- jacket_a,xu tag [out_dir]

Writes <out_dir>/<tag>-<variant>-front.png and -34.png (default out_dir: assets-src/people_tmp/facelab).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:]
names = args[0].split(",")
tag = args[1] if len(args) > 1 else "a"
sys.path.insert(0, HERE)
sys.argv = ["x", "--", names[0]]
import bpy  # noqa: E402

src = open(os.path.join(HERE, "people_build.py")).read()
src = src[:src.rindex("for nm in WHICH:")]  # everything but the build loop
exec(compile(src, "people_build", "exec"))
OUTD = args[2] if len(args) > 2 else os.path.join(L.ROOT, "assets-src", "people_tmp", "facelab")
os.makedirs(OUTD, exist_ok=True)
PREV = OUTD  # noqa: F811 (shot() writes into PREV)
for nm in names:
    P = CAST[nm]()
    L.finalize(P)
    cam = stage()
    eye = P.eyeL.z
    shot(cam, (0, 0, eye - 0.03), 0.75, 85, 8, f"{tag}-{nm}-front.png", res=(520, 640))
    shot(cam, (0, 0, eye - 0.25), 1.2, 85, 38, f"{tag}-{nm}-34.png", res=(520, 640))
    print("FACELAB", nm, len(P.identity))
