"""Who is being built: one dictionary of parameters read by face, look, tailored, cap, rig and finish.

With no NATIVE_PERSONA in the environment this is Chen Liang exactly as before (every default is the
value the scripts used when they were written for him). A crowd member is a JSON file of overrides:
  NATIVE_PERSONA=blender/native/crowd/laborer_a.json blender -b --python ...
The body itself is shared (it is hidden under the clothes); people differ in face, skin, hair, outfit,
overall scale and stance.
"""
import json
import os

import numpy as np

DEFAULT = dict(
    id='chen', seed=0, sex='m', age=19,
    # ---- face (multipliers are 1.0 and offsets 0.0 for Chen)
    face_w=1.0,          # width of the whole face
    cheek_w=1.0,         # extra width at the cheekbones
    jaw_w=1.0,           # extra width at the jaw
    lower_fwd=0.0,       # lower face forward (m): more prognathic
    chin_fwd=0.0,        # chin forward (m)
    chin=1.0,            # chin prominence
    nose_proj=1.0,       # nose projection
    nose_w=1.0,          # nose and alae width
    nose_root=0.0,       # extra bridge height at the root (m): a western nose
    lip_w=1.0, lip_full=1.0,
    eye_w=1.0, eye_open=1.0, eye_sp=0.0,
    lid_crease=0.0,      # upper-lid crease depth (m); 0 = the single lid
    brow=1.0,            # brow-ridge prominence
    malar=1.0,
    age_lines=0.0,       # 0..1: nasolabial folds, jowls, under-eye bags, forehead lines in the skin
    asym=1.0,            # scale of the left/right differences (randomised by seed for others)
    # ---- skin, eyes
    skin=(0.34, 0.215, 0.15), flush=1.0, stubble=1.0, iris='darkbrown',
    # ---- hair: style one of student, crop, shaved, parted_west, bob, bun
    hair='student', hair_melanin=1.0, hair_red=0.02, hair_grey=0.0, brow_melanin=0.97,
    # ---- outfit: student, duanhe, gown, western, ao_skirt, ao_trousers
    outfit='student', cloth=(0.019, 0.021, 0.030), cloth2=None, accent=None, buttons='brass',
    hat='cap',           # cap | none
    shoes='cloth',       # cloth | leather
    # ---- body and stance
    scale=1.0,           # overall height
    stand='L',           # the weight-bearing leg
)


def load():
    p = dict(DEFAULT)
    path = os.environ.get('NATIVE_PERSONA')
    if path:
        with open(path) as f:
            p.update(json.load(f))
    return p


P = load()
RNG = np.random.default_rng(P['seed'])


def jitter(scale):
    """A seeded small random value for asymmetries; zero for Chen (seed 0 keeps his hand-set asymmetry)."""
    if P['seed'] == 0:
        return 0.0
    return float(RNG.normal(0, scale)) * P['asym']
