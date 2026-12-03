"""
Stage 2: skin, eyes, brows, lashes and hair, all with Blender's own nodes and Hair Curves.
  blender -b --factory-startup --python blender/native/look.py -- IN.blend OUT.blend
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anatomy as A  # noqa: E402
import face as F  # noqa: E402
from persona import P as PZ  # noqa: E402
from lib import activate, collection, log  # noqa: E402
from sdf import ellipsoid, rot  # noqa: E402

rng = np.random.default_rng(1925)


# ------------------------------------------------------------------ region masks (stored as colour attributes)
def gauss(P, c, sig):
    return np.exp(-np.sum((P - np.asarray(c)) ** 2, axis=1) / (2 * sig * sig))


def smooth01(x, e0, e1):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def write_masks(ob):
    me = ob.data
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', P)
    P = P.reshape(-1, 3)
    red = np.zeros(len(P))
    for s in (1, -1):
        red += 0.55 * gauss(P, (s * 0.043, -0.076, 1.583), 0.016)                     # cheeks
        red += 0.5 * smooth01(-F.ear(P, s), -0.004, 0.0)                              # ears
        tag = 'L' if s > 0 else 'R'
        red += 0.35 * gauss(P, A.J[f'elbow_{tag}'] + (0, 0.03, 0), 0.02)              # elbows
        red += 0.3 * gauss(P, A.J[f'knee_{tag}'] + (0, -0.04, 0), 0.03)               # knees
        wr, el = A.J[f'wrist_{tag}'], A.J[f'elbow_{tag}']
        a = (wr - el) / np.linalg.norm(wr - el)
        red += 0.35 * gauss(P, wr + a * 0.1, 0.03)                                    # knuckles and fingers
        red += 0.25 * gauss(P, A.J[f'ball_{tag}'], 0.04)                              # toes
    red += 0.6 * gauss(P, (0, -0.1, 1.583), 0.008)                                    # nose tip
    red += 0.25 * gauss(P, (0, -0.095, 1.592), 0.02)                                  # around the nose
    x, z = P[:, 0], P[:, 2]
    ax = np.abs(x); w = 0.0236
    mz = 0.5 * (F.ASYM[1]['mouth'] + F.ASYM[-1]['mouth'])
    zc = 1.5540 + mz + 0.0005 * (ax / w) ** 2
    zb = 1.5582 + mz + 0.0005 * np.exp(-((ax - 0.0046) / 0.0028) ** 2) - 0.0045 * F.ss(ax, 0.006, w) ** 1.3
    zl = 1.5462 + mz + (zc - (1.5462 + mz)) * F.ss(ax, 0.004, w) ** 1.6
    lip = F.ss(z, zl - 0.0005, zl + 0.0005) * F.ss(z, zb + 0.0005, zb - 0.0005)
    lip *= (1 - F.ss(ax, w - 0.001, w + 0.0005)) * (P[:, 1] < -0.075)
    dark = np.zeros(len(P))
    for s in (1, -1):
        E = F.eye_center(s)
        dark += 0.6 * gauss(P, E + (s * -0.004, -0.008, -0.006), 0.009)              # under the eye
        dark += 0.35 * gauss(P, E + (0, -0.008, 0.008), 0.008)                         # upper lid
    # scalp under the hair: darker skin, so thin places in the black hair read as shadowed roots, not
    # a bright pink patch (same hairline as scalp_hair)
    ang = np.arctan2(x, -P[:, 1])
    hl = np.interp(np.abs(ang), [0, .55, .95, 1.25, 1.55, 2.0, np.pi], [1.685, 1.689, 1.670, 1.620, 1.640, 1.585, 1.565])
    scalp = smooth01(z - hl, 0.0, 0.006) * (np.hypot(x, P[:, 1] - 0.01) < 0.11) * (z > 1.45)
    stubble = (0.5 * gauss(P, (0, -0.1, 1.562), 0.012) + 0.45 * gauss(P, (0, -0.09, 1.515), 0.02)) * (1 - lip) * PZ['stubble']
    oily = 0.7 * gauss(P, (0, -0.09, 1.655), 0.03) + 0.8 * gauss(P, (0, -0.1, 1.59), 0.015)
    attr = me.color_attributes.get('tint') or me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT')
    col = np.stack([np.clip(red, 0, 1), np.clip(lip, 0, 1), np.clip(dark + 0.4 * stubble, 0, 1), np.clip(oily, 0, 1)], 1)
    attr.data.foreach_set('color', col.ravel())
    # skin-detail regions (procedural texture is modulated by these, in the material)
    y = P[:, 1]
    facing = (y < -0.04) * (z > 1.48) * (z < 1.70)
    fore = (1 + 2.5 * PZ['age_lines']) * smooth01(z, 1.638, 1.648) * (1 - smooth01(z, 1.676, 1.686)) * (1 - smooth01(ax, 0.040, 0.055)) * facing
    under = np.zeros(len(P))
    for s in (1, -1):
        E = F.eye_center(s)
        under += gauss(P, E + (s * 0.002, -0.006, -0.010), 0.008)                     # below the lower lid
        under += 0.7 * gauss(P, E + (s * 0.017, 0.002, 0.000), 0.006)                 # outer corner
    beard = (gauss(P, (0, -0.100, 1.566), 0.010) * 0.9                               # upper lip
             + gauss(P, (0, -0.092, 1.517), 0.016)                                    # chin
             + 0.6 * smooth01(1.548 - z, 0.0, 0.01) * smooth01(z, 1.485, 1.50) * (1 - smooth01(ax, 0.046, 0.058))
             * (1 - smooth01(y, -0.012, 0.004)))                                      # jaw and under the chin
    nolip = 1 - smooth01(lip, 0.05, 0.4)
    beard *= nolip * (1 - smooth01(z, 1.568, 1.578)) * PZ['stubble']
    pores = 0.35 + 0.65 * np.clip(0.7 * gauss(P, (0, -0.103, 1.585), 0.012) + 0.8 * sum(gauss(P, (s * 0.038, -0.082, 1.580), 0.016) for s in (1, -1))
                                  + 0.3 * gauss(P, (0, -0.092, 1.652), 0.02), 0, 1)
    pores *= nolip
    det = me.color_attributes.get('detail') or me.color_attributes.new('detail', 'FLOAT_COLOR', 'POINT')
    det.data.foreach_set('color', np.stack([np.clip(fore, 0, 1), np.clip(under, 0, 1), np.clip(beard, 0, 1), np.clip(pores, 0, 1)], 1).ravel())
    sc = me.color_attributes.get('scalp') or me.color_attributes.new('scalp', 'FLOAT_COLOR', 'POINT')
    sc.data.foreach_set('color', np.repeat(np.clip(scalp, 0, 1)[:, None], 4, 1).ravel())
    log('masks written')


# ------------------------------------------------------------------ skin
def node(nt, kind, loc, **inputs):
    n = nt.nodes.new(kind)
    n.location = loc
    for k, v in inputs.items():
        if k in n.inputs:
            n.inputs[k].default_value = v
    return n


def node_sep_r(nt, L, color_socket):
    n_ = nt.nodes.new('ShaderNodeSeparateColor'); L.new(color_socket, n_.inputs['Color']); return n_.outputs['Red']


def skin_material():
    m = bpy.data.materials.new('Skin')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.location = (900, 0)
    tc = node(nt, 'ShaderNodeTexCoord', (-1400, 0))
    attr = node(nt, 'ShaderNodeAttribute', (-1400, -500))
    attr.attribute_name = 'tint'
    sep = node(nt, 'ShaderNodeSeparateColor', (-1200, -500))
    L.new(attr.outputs['Color'], sep.inputs['Color'])
    # tone: a warm light-medium base, broken up at three scales so it never reads as one flat colour
    base = node(nt, 'ShaderNodeRGB', (-700, 300))
    base.outputs[0].default_value = (*PZ['skin'], 1)
    n_big = node(nt, 'ShaderNodeTexNoise', (-1100, 400), Scale=9.0, Detail=3.0, Roughness=0.5)
    n_mid = node(nt, 'ShaderNodeTexNoise', (-1100, 150), Scale=140.0, Detail=6.0, Roughness=0.6)
    for n_ in (n_big, n_mid):
        L.new(tc.outputs['Object'], n_.inputs['Vector'])
    v1 = node(nt, 'ShaderNodeMapRange', (-850, 400), **{'From Min': 0.3, 'From Max': 0.7, 'To Min': 0.9, 'To Max': 1.08})
    L.new(n_big.outputs['Fac'], v1.inputs['Value'])
    v2 = node(nt, 'ShaderNodeMapRange', (-850, 150), **{'From Min': 0.35, 'From Max': 0.65, 'To Min': 0.95, 'To Max': 1.04})
    L.new(n_mid.outputs['Fac'], v2.inputs['Value'])
    vv = node(nt, 'ShaderNodeMath', (-650, 300)); vv.operation = 'MULTIPLY'
    L.new(v1.outputs[0], vv.inputs[0]); L.new(v2.outputs[0], vv.inputs[1])
    tone = node(nt, 'ShaderNodeMix', (-450, 300)); tone.data_type = 'RGBA'; tone.blend_type = 'MULTIPLY'
    tone.inputs['Factor'].default_value = 1.0
    L.new(base.outputs[0], tone.inputs['A'])
    comb = node(nt, 'ShaderNodeCombineColor', (-650, 150))
    for i in range(3):
        L.new(vv.outputs[0], comb.inputs[i])
    L.new(comb.outputs[0], tone.inputs['B'])
    # regions: flush (cheeks, nose, ears, knuckles), lips, darker lids and a faint shadow of stubble
    flush = node(nt, 'ShaderNodeMix', (-250, 300)); flush.data_type = 'RGBA'
    flush.inputs['B'].default_value = (0.38, 0.17, 0.135, 1)
    fm = node(nt, 'ShaderNodeMath', (-450, 100), Value=0.42); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = 0.42 * PZ['flush']
    L.new(sep.outputs['Red'], fm.inputs[0]); L.new(fm.outputs[0], flush.inputs['Factor'])
    L.new(tone.outputs['Result'], flush.inputs['A'])
    lipm = node(nt, 'ShaderNodeMix', (-50, 300)); lipm.data_type = 'RGBA'
    lipm.inputs['B'].default_value = (0.30, 0.17, 0.14, 1)
    L.new(sep.outputs['Green'], lipm.inputs['Factor']); L.new(flush.outputs['Result'], lipm.inputs['A'])
    darkm = node(nt, 'ShaderNodeMix', (150, 300)); darkm.data_type = 'RGBA'; darkm.blend_type = 'MULTIPLY'
    darkm.inputs['B'].default_value = (0.78, 0.72, 0.74, 1)
    L.new(sep.outputs['Blue'], darkm.inputs['Factor']); L.new(lipm.outputs['Result'], darkm.inputs['A'])
    # scalp under the hair: much darker (root shadow), so thin places read dark, not as a pink patch
    sca = node(nt, 'ShaderNodeAttribute', (-200, 450)); sca.attribute_name = 'scalp'
    scm = node(nt, 'ShaderNodeMix', (300, 300)); scm.data_type = 'RGBA'; scm.blend_type = 'MULTIPLY'
    scm.inputs['B'].default_value = (0.30, 0.26, 0.25, 1) if PZ['hair'] not in ('shaved', 'crop') else (0.17, 0.16, 0.16, 1)
    L.new(sca.outputs['Fac'], scm.inputs['Factor']); L.new(darkm.outputs['Result'], scm.inputs['A'])
    # subsurface: real-scale skin (a few millimetres of red scatter)
    b.inputs['Subsurface Weight'].default_value = 0.32
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.42, 0.24)
    b.inputs['Subsurface Scale'].default_value = 0.0032
    b.subsurface_method = 'RANDOM_WALK_SKIN'
    if 'Subsurface IOR' in b.inputs:
        b.inputs['Subsurface IOR'].default_value = 1.4
    b.inputs['Specular IOR Level'].default_value = 0.35
    # roughness: drier in general, a little oilier on the T-zone, smoother on the lips
    rmix = node(nt, 'ShaderNodeMapRange', (300, -300), **{'To Min': 0.56, 'To Max': 0.46})
    L.new(attr.outputs['Alpha'], rmix.inputs['Value'])
    rl = node(nt, 'ShaderNodeMix', (500, -300)); rl.data_type = 'FLOAT'
    rl.inputs['B'].default_value = 0.48
    L.new(sep.outputs['Green'], rl.inputs['Factor']); L.new(rmix.outputs['Result'], rl.inputs['A'])
    rn = node(nt, 'ShaderNodeMath', (700, -300)); rn.operation = 'MULTIPLY_ADD'
    L.new(n_mid.outputs['Fac'], rn.inputs[0]); rn.inputs[1].default_value = 0.12; L.new(rl.outputs['Result'], rn.inputs[2])
    rs = node(nt, 'ShaderNodeMath', (800, -300)); rs.operation = 'SUBTRACT'; rs.inputs[1].default_value = 0.06
    L.new(rn.outputs[0], rs.inputs[0]); L.new(rs.outputs[0], b.inputs['Roughness'])
    # ---- skin detail, all procedural and in object space (metres) ----
    da = node(nt, 'ShaderNodeAttribute', (-1400, -1300)); da.attribute_name = 'detail'
    dsep = node(nt, 'ShaderNodeSeparateColor', (-1200, -1300)); L.new(da.outputs['Color'], dsep.inputs['Color'])
    def math(op, a, b_=None, loc=(0, 0), clamp=False):
        n_ = node(nt, 'ShaderNodeMath', loc); n_.operation = op; n_.use_clamp = clamp
        for i, v in enumerate((a, b_)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n_.inputs[i].default_value = v
            else:
                L.new(v, n_.inputs[i])
        return n_.outputs[0]
    def mrange(v, f0, f1, t0, t1, loc=(0, 0)):
        n_ = node(nt, 'ShaderNodeMapRange', loc, **{'From Min': f0, 'From Max': f1, 'To Min': t0, 'To Max': t1})
        L.new(v, n_.inputs['Value']); return n_.outputs['Result']
    def vor(scale, loc, feature='F1', rnd=1.0):
        n_ = node(nt, 'ShaderNodeTexVoronoi', loc, Scale=scale, Randomness=rnd); n_.feature = feature
        L.new(tc.outputs['Object'], n_.inputs['Vector']); return n_
    # pores: pits about 0.6 mm apart, deeper and larger on the nose and cheeks, none on the lips
    v_pore = vor(1500.0, (-200, -700))
    pit = mrange(v_pore.outputs['Distance'], 0.0, 0.34, 1.0, 0.0, (0, -700))           # 1 at the pore centre
    pit = math('POWER', pit, 1.6, (100, -700))
    pit = math('MULTIPLY', pit, da.outputs['Alpha'], (200, -700))
    # fine skin cells between the pores
    v_cell = vor(4200.0, (-200, -900))
    cell = mrange(v_cell.outputs['Distance'], 0.0, 0.5, 0.0, 1.0, (0, -900))
    # faint forehead lines (a young man: barely there) and fine lines under the eyes and at the outer corners
    wv = node(nt, 'ShaderNodeTexWave', (-200, -1100)); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 40.0; wv.inputs['Distortion'].default_value = 2.0
    wv.inputs['Detail'].default_value = 2.0; wv.inputs['Detail Scale'].default_value = 3.0
    L.new(tc.outputs['Object'], wv.inputs['Vector'])
    fl = mrange(wv.outputs['Fac'], 0.80, 1.0, 0.0, 1.0, (0, -1100))
    fl = math('MULTIPLY', fl, dsep.outputs['Red'], (100, -1100))
    n_fl = node(nt, 'ShaderNodeTexNoise', (-200, -1180), Scale=35.0, Detail=2.0)       # lines come and go along their length
    L.new(tc.outputs['Object'], n_fl.inputs['Vector'])
    fl = math('MULTIPLY', fl, mrange(n_fl.outputs['Fac'], 0.42, 0.62, 0.0, 1.0, (0, -1180)), (150, -1150))
    mpu = node(nt, 'ShaderNodeMapping', (-400, -1250)); mpu.inputs['Scale'].default_value = (0.25, 1.0, 1.0)
    L.new(tc.outputs['Object'], mpu.inputs['Vector'])
    nu = node(nt, 'ShaderNodeTexNoise', (-200, -1250), Scale=900.0, Detail=4.0, Roughness=0.6)
    L.new(mpu.outputs['Vector'], nu.inputs['Vector'])
    ul = mrange(nu.outputs['Fac'], 0.55, 0.75, 0.0, 1.0, (0, -1250))
    ul = math('MULTIPLY', ul, dsep.outputs['Green'], (100, -1250))
    # height: pores and lines are pits (negative), cells a faint tile
    s1 = math('MULTIPLY', pit, -1.0, (300, -1400))
    s2 = math('MULTIPLY_ADD', cell, 0.18, (450, -1400)); L.new(s1, s2.node.inputs[2])
    s3 = math('MULTIPLY_ADD', fl, -0.14, (600, -1400)); L.new(s2, s3.node.inputs[2])
    s4 = math('MULTIPLY_ADD', ul, -0.35, (750, -1400)); L.new(s3, s4.node.inputs[2])
    bump = node(nt, 'ShaderNodeBump', (900, -1200), Strength=0.55, Distance=0.00022)
    L.new(s4, bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    # colour: mottling at the millimetre scale, follicles and a faint shadow where the beard grows,
    # a few small moles
    n_mot = node(nt, 'ShaderNodeTexNoise', (-200, 700), Scale=380.0, Detail=3.0, Roughness=0.55)
    L.new(tc.outputs['Object'], n_mot.inputs['Vector'])
    mot = mrange(n_mot.outputs['Fac'], 0.35, 0.65, 0.94, 1.05, (0, 700))
    motc = node(nt, 'ShaderNodeCombineColor', (150, 700))
    L.new(mot, motc.inputs[0]); L.new(math('MULTIPLY', mot, 0.99, (100, 820)), motc.inputs[1]); L.new(math('MULTIPLY', mot, 0.985, (100, 880)), motc.inputs[2])
    c1 = node(nt, 'ShaderNodeMix', (400, 450)); c1.data_type = 'RGBA'; c1.blend_type = 'MULTIPLY'; c1.inputs['Factor'].default_value = 1.0
    L.new(scm.outputs['Result'], c1.inputs['A']); L.new(motc.outputs[0], c1.inputs['B'])
    v_fol = vor(2300.0, (-200, 1000))
    fol = mrange(v_fol.outputs['Distance'], 0.0, 0.16, 1.0, 0.0, (0, 1000))
    beard = math('MULTIPLY_ADD', fol, 0.35, (150, 1000)); beard.node.inputs[2].default_value = 0.15   # base shadow + dots
    beard = math('MULTIPLY', beard, dsep.outputs['Blue'], (300, 1000))
    c2 = node(nt, 'ShaderNodeMix', (550, 450)); c2.data_type = 'RGBA'; c2.blend_type = 'MULTIPLY'
    c2.inputs['B'].default_value = (0.55, 0.53, 0.56, 1)                                 # a cool shadow under the skin
    L.new(beard, c2.inputs['Factor']); L.new(c1.outputs['Result'], c2.inputs['A'])
    v_mole = vor(55.0, (-200, 1250))
    mole_d = mrange(v_mole.outputs['Distance'], 0.0, 0.045, 1.0, 0.0, (0, 1250))
    rare = mrange(node_sep_r(nt, L, v_mole.outputs['Color']), 0.90, 0.93, 0.0, 1.0, (0, 1350))
    mole = math('MULTIPLY', mole_d, rare, (150, 1250))
    mole = math('MULTIPLY', mole, 1.5, (250, 1250), clamp=True)
    away = math('MULTIPLY_ADD', dsep.outputs['Green'], -4.0, (300, 1300), clamp=True); away.node.inputs[2].default_value = 1.0
    mole = math('MULTIPLY', mole, away, (350, 1250))
    c3 = node(nt, 'ShaderNodeMix', (700, 450)); c3.data_type = 'RGBA'
    c3.inputs['B'].default_value = (0.11, 0.065, 0.048, 1)
    L.new(mole, c3.inputs['Factor']); L.new(c2.outputs['Result'], c3.inputs['A'])
    L.new(c3.outputs['Result'], b.inputs['Base Color'])
    # roughness a little higher in the pores
    rr = math('MULTIPLY_ADD', pit, 0.06, (900, -300)); L.new(rs.outputs[0], rr.node.inputs[2])
    # under the hair the scalp is matte and dim: no skin sheen showing through the strands
    rsc = node(nt, 'ShaderNodeMix', (1000, -300)); rsc.data_type = 'FLOAT'
    L.new(sca.outputs['Fac'], rsc.inputs['Factor']); L.new(rr, rsc.inputs['A'])
    rsc.inputs['B'].default_value = 0.8
    L.new(rsc.outputs['Result'], b.inputs['Roughness'])
    ssc = node(nt, 'ShaderNodeMix', (1000, -450)); ssc.data_type = 'FLOAT'
    L.new(sca.outputs['Fac'], ssc.inputs['Factor']); ssc.inputs['A'].default_value = 0.35; ssc.inputs['B'].default_value = 0.08
    L.new(ssc.outputs['Result'], b.inputs['Specular IOR Level'])
    return m


# ------------------------------------------------------------------ eyes
def eye_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    tc = node(nt, 'ShaderNodeTexCoord', (-1400, 0))
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-1200, 0))
    L.new(tc.outputs['Object'], sep.inputs['Vector'])
    # front = -Y; rho = distance from the optical axis, in eye radii
    xz = node(nt, 'ShaderNodeCombineXYZ', (-1000, 100))
    L.new(sep.outputs['X'], xz.inputs['X']); L.new(sep.outputs['Z'], xz.inputs['Y'])
    rho = node(nt, 'ShaderNodeVectorMath', (-800, 100)); rho.operation = 'LENGTH'
    L.new(xz.outputs[0], rho.inputs[0])
    rr = node(nt, 'ShaderNodeMath', (-600, 100)); rr.operation = 'DIVIDE'; rr.inputs[1].default_value = F.EYE_R
    L.new(rho.outputs['Value'], rr.inputs[0])
    front = node(nt, 'ShaderNodeMath', (-800, -150)); front.operation = 'LESS_THAN'; front.inputs[1].default_value = 0.0
    L.new(sep.outputs['Y'], front.inputs[0])
    # iris fibres: noise on (rho, angle) so streaks run outward from the pupil
    ang = node(nt, 'ShaderNodeMath', (-800, 350)); ang.operation = 'ARCTAN2'
    L.new(sep.outputs['Z'], ang.inputs[0]); L.new(sep.outputs['X'], ang.inputs[1])
    pol = node(nt, 'ShaderNodeCombineXYZ', (-600, 350))
    L.new(rr.outputs[0], pol.inputs['X']); L.new(ang.outputs[0], pol.inputs['Y'])
    fib = node(nt, 'ShaderNodeTexNoise', (-400, 350), Scale=3.0, Detail=10.0, Roughness=0.65)
    mp = node(nt, 'ShaderNodeMapping', (-500, 500)); mp.inputs['Scale'].default_value = (2.0, 22.0, 1.0)
    L.new(pol.outputs[0], mp.inputs['Vector']); L.new(mp.outputs['Vector'], fib.inputs['Vector'])
    iris = node(nt, 'ShaderNodeValToRGB', (-200, 350))
    cr = iris.color_ramp
    IRIS = {'darkbrown': ((0.035, 0.019, 0.009), (0.15, 0.08, 0.035)), 'blue': ((0.04, 0.075, 0.12), (0.19, 0.30, 0.40)),
            'grey': ((0.07, 0.08, 0.09), (0.28, 0.31, 0.33)), 'hazel': ((0.05, 0.035, 0.012), (0.22, 0.17, 0.07))}
    c0, c1 = IRIS[PZ['iris']]
    cr.elements[0].position = 0.3; cr.elements[0].color = (*c0, 1)
    cr.elements[1].position = 0.75; cr.elements[1].color = (*c1, 1)
    L.new(fib.outputs['Fac'], iris.inputs['Fac'])
    # rings by radius: pupil, iris, darker limbal ring, sclera
    ring = node(nt, 'ShaderNodeValToRGB', (-200, 50))
    cr = ring.color_ramp
    cr.interpolation = 'EASE'
    cr.elements[0].position = 0.0; cr.elements[0].color = (0, 0, 0, 1)          # pupil
    cr.elements[1].position = 0.155; cr.elements[1].color = (0, 0, 0, 1)
    for pos, col in ((0.175, (1, 1, 1, 1)), (0.43, (1, 1, 1, 1)), (0.47, (0.2, 0.2, 0.2, 1)), (0.5, (2, 2, 2, 1))):
        e = cr.elements.new(pos); e.color = col
    L.new(rr.outputs[0], ring.inputs['Fac'])
    # sclera: off-white, pinker and veined toward the corners
    vein = node(nt, 'ShaderNodeTexNoise', (-400, -350), Scale=40.0, Detail=12.0, Roughness=0.7)
    L.new(tc.outputs['Object'], vein.inputs['Vector'])
    scl = node(nt, 'ShaderNodeMix', (0, -300)); scl.data_type = 'RGBA'
    scl.inputs['A'].default_value = (0.55, 0.51, 0.46, 1)
    scl.inputs['B'].default_value = (0.70, 0.45, 0.42, 1)
    vm = node(nt, 'ShaderNodeMath', (-200, -300)); vm.operation = 'MULTIPLY'
    vr = node(nt, 'ShaderNodeMapRange', (-300, -450), **{'From Min': 0.5, 'From Max': 1.0, 'To Min': 0.0, 'To Max': 0.6})
    L.new(rr.outputs[0], vr.inputs['Value'])
    vs = node(nt, 'ShaderNodeMapRange', (-300, -600), **{'From Min': 0.55, 'From Max': 0.7, 'To Min': 0.0, 'To Max': 1.0})
    L.new(vein.outputs['Fac'], vs.inputs['Value'])
    L.new(vr.outputs[0], vm.inputs[0]); L.new(vs.outputs[0], vm.inputs[1]); L.new(vm.outputs[0], scl.inputs['Factor'])
    # combine: ring value 1 -> iris colour, 2 -> sclera, 0 -> pupil
    is_scl = node(nt, 'ShaderNodeMath', (100, 100)); is_scl.operation = 'GREATER_THAN'; is_scl.inputs[1].default_value = 1.5
    sep_r = node(nt, 'ShaderNodeSeparateColor', (0, 50))
    L.new(ring.outputs['Color'], sep_r.inputs['Color'])
    L.new(sep_r.outputs['Red'], is_scl.inputs[0])
    ir = node(nt, 'ShaderNodeMix', (250, 300)); ir.data_type = 'RGBA'; ir.blend_type = 'MULTIPLY'; ir.inputs['Factor'].default_value = 1
    L.new(iris.outputs['Color'], ir.inputs['A']); L.new(ring.outputs['Color'], ir.inputs['B'])
    fin = node(nt, 'ShaderNodeMix', (450, 200)); fin.data_type = 'RGBA'
    L.new(is_scl.outputs[0], fin.inputs['Factor']); L.new(ir.outputs['Result'], fin.inputs['A']); L.new(scl.outputs['Result'], fin.inputs['B'])
    back = node(nt, 'ShaderNodeMix', (650, 200)); back.data_type = 'RGBA'
    back.inputs['A'].default_value = (0.75, 0.70, 0.66, 1)
    L.new(front.outputs[0], back.inputs['Factor']); L.new(fin.outputs['Result'], back.inputs['B'])
    L.new(back.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.35
    b.inputs['Subsurface Weight'].default_value = 0.15
    b.inputs['Subsurface Scale'].default_value = 0.001
    return m


def cornea_material():
    m = bpy.data.materials.new('Cornea')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.0
    b.inputs['IOR'].default_value = 1.376
    b.inputs['Base Color'].default_value = (1, 1, 1, 1)
    return m


def make_eyes(coll):
    cm = cornea_material()
    out = []
    for s in (1, -1):
        tag = 'L' if s > 0 else 'R'
        c = F.eye_center(s)
        me = bpy.data.meshes.new(f'Eye_{tag}')
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=F.EYE_R, location=(0, 0, 0))
        e = bpy.context.active_object
        e.name = f'Eye_{tag}'
        e.rotation_euler = (np.pi / 2, 0, 0)  # poles on the optical axis, so the iris rings are round
        bpy.ops.object.transform_apply(rotation=True)
        e.location = c
        bpy.ops.object.shade_smooth()
        e.data.materials.append(eye_material(f'Eye_{tag}'))
        link_to(e, coll)
        # cornea: a clear bulge over the iris (a smaller sphere set forward), plus a thin wet film over the eye
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.0079, location=c + np.array([0, -0.0051, 0]))
        co = bpy.context.active_object
        co.name = f'Cornea_{tag}'
        bpy.ops.object.shade_smooth()
        co.data.materials.append(cm)
        link_to(co, coll)
        out += [e, co]
    return out


def link_to(ob, coll):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)


# ------------------------------------------------------------------ hair curves
def surface_bvh(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    return BVHTree.FromObject(ob, dg)


def snap(bvh, pts):
    out, nrm = [], []
    for p in pts:
        loc, n, _, _ = bvh.find_nearest(Vector(p))
        out.append(np.array(loc))
        nrm.append(np.array(n))
    return np.array(out), np.array(nrm)


def build_curves(name, strands, radius_root, radius_tip, coll, material):
    """strands: list of (k, 3) arrays. Creates a native Curves (hair) object."""
    cv = bpy.data.hair_curves.new(name)
    sizes = [len(s) for s in strands]
    cv.add_curves(sizes)
    pos = np.concatenate(strands).astype(np.float32)
    cv.position_data.foreach_set('vector', pos.ravel())
    rad = np.concatenate([np.linspace(radius_root, radius_tip, k) for k in sizes]).astype(np.float32)
    ra = cv.attributes.get('radius') or cv.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', rad)
    if name == 'Hair' and PZ['hair_grey']:
        # salt and pepper: a share of the strands are white (the shader reads this per strand)
        g = cv.attributes.new('grey', 'FLOAT', 'CURVE')
        g.data.foreach_set('value', (rng.random(len(strands)) < PZ['hair_grey']).astype(np.float32))
    ob = bpy.data.objects.new(name, cv)
    coll.objects.link(ob)
    cv.materials.append(material)
    log(f'{name}: {len(strands)} strands')
    return ob


def hair_material(name, melanin=0.92, rough=0.32):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.remove(N['Principled BSDF'])
    h = N.new('ShaderNodeBsdfHairPrincipled')
    h.parametrization = 'MELANIN'
    h.inputs['Melanin'].default_value = melanin
    h.inputs["Melanin Redness"].default_value = PZ['hair_red']          # black hair: little red in transmission
    h.inputs['Roughness'].default_value = rough
    h.inputs['Radial Roughness'].default_value = 0.35
    h.inputs['Random Color'].default_value = 0.12
    if PZ['hair_grey'] and name.startswith('Hair'):
        ga = N.new('ShaderNodeAttribute'); ga.attribute_name = 'grey'
        mx = N.new('ShaderNodeMapRange'); mx.inputs['To Min'].default_value = melanin; mx.inputs['To Max'].default_value = 0.08
        L.new(ga.outputs['Fac'], mx.inputs['Value']); L.new(mx.outputs['Result'], h.inputs['Melanin'])
        h.inputs["Melanin Redness"].default_value = min(PZ['hair_red'], 0.05)
    h.inputs['Random Roughness'].default_value = 0.2
    L.new(h.outputs[0], N['Material Output'].inputs['Surface'])
    return m


def tangent_walk(bvh, root, n0, direction, length, k, lift, droop=0.0, jitter=0.0):
    """A strand lying along the skin: steps along the surface tangent in `direction`, lifted off the surface by
    `lift(t)` (fraction of length), with a little gravity and noise."""
    pts = [root + n0 * 0.00015]
    p = root.copy()
    d = direction - n0 * np.dot(direction, n0)
    d /= np.linalg.norm(d) + 1e-9
    step = length / (k - 1)
    for i in range(1, k):
        t = i / (k - 1)
        p = p + d * step
        loc, n, _, _ = bvh.find_nearest(Vector(p))
        if loc is not None:
            n = np.array(n)
            p = np.array(loc) + n * (lift(t) * length + 0.0002)
            d = d - n * np.dot(d, n)
            d /= np.linalg.norm(d) + 1e-9
        d = d + np.array([0, 0, -droop * t]) + rng.normal(0, jitter, 3)
        d /= np.linalg.norm(d)
        pts.append(p.copy())
    return np.array(pts)


def brows(bvh, coll, mat):
    strands = []
    for s in (1, -1):
        a = F.ASYM[s]
        fem = PZ['sex'] == 'f'
        for _ in range(450 if fem else 700):
            t = rng.random() ** 0.9                                   # 0 medial -> 1 lateral
            x = s * (0.0115 + 0.039 * t)
            zc = 1.6270 + a['brow'] + 0.0030 * np.exp(-((abs(x) - 0.030) / 0.022) ** 2) - 0.0015 * t
            if fem:
                zc += 0.0025 * np.sin(np.pi * min(t / 0.75, 1.0)) ** 1.5  # an arch
            half = (0.0014 * (1 - t) + 0.0012) * (0.7 if fem else 1.0)
            z = zc + rng.uniform(-half, half)
            y = -0.1
            loc, n, _, _ = bvh.ray_cast(Vector((x, y, z)), Vector((0, 1, 0)))
            if loc is None:
                continue
            root, n = np.array(loc), np.array(n)
            # medial hairs stand up and out; the rest lie outward, the lower ones a little down
            up = 0.35 * (1 - t) ** 2
            dirv = np.array([s * (1 - 0.5 * up), 0, up - 0.25 * t + 0.4 * (z - zc) / half * 0.3])
            length = rng.uniform(0.0035, 0.0060) * (1.0 - 0.25 * t)
            strands.append(tangent_walk(bvh, root, n, dirv, length, 5, lambda q: 0.06 + 0.12 * q, jitter=0.08))
    return build_curves('Brows', strands, 0.000038, 0.000008, coll, mat)


def lashes(coll, mat):
    strands = []
    for s in (1, -1):
        E = F.eye_center(s)
        for upper, count, ln in ((True, 64, 0.0038), (False, 26, 0.0020)):
            for i in range(count):
                u = (i + rng.random()) / count * 1.9 - 0.95                # across the lid, -1 medial .. 1 lateral
                u *= 0.86
                ap = F.APERTURE
                base = max(1 - u * u, 0)
                medial = F.ss(-u, 0.45, 0.98)
                z = ap['tilt'] * u + (ap['up'] * base ** 0.7 * (1 - 0.5 * medial) if upper else -ap['lo'] * base)
                x = E[0] + s * u * ap['w']
                zz = E[2] + z
                pp = np.array([[x, -0.1, zz]])
                _, yf, _ = F.loft(pp)
                yy = F.face_target(np.array([x]), np.array([zz]), yf)[0]
                root = np.array([x, yy - 0.0001, zz])
                x = u * ap['w']
                out = np.array([s * x * 0.4, -1.0, (1.0 if upper else -0.7)])  # forward, then curling up (or down)
                L_ = ln * (0.55 + 0.45 * base) * rng.uniform(0.8, 1.1)
                pts = [root]
                d = out / np.linalg.norm(out)
                for k in range(1, 5):
                    curl = np.array([0, 0.35 * k, (0.5 if upper else -0.35) * k])
                    dk = d + curl * 0.25
                    dk /= np.linalg.norm(dk)
                    pts.append(pts[-1] + dk * L_ / 4)
                strands.append(np.array(pts))
    return build_curves('Lashes', strands, 0.000025, 0.000004, coll, mat)


HAIR_SKIP = None          # optional predicate(root) -> True where no hair is grown (e.g. under a cap)


def other_hair(style, roots, nrms, bvh, coll, mat):
    """The crowd's other cuts: crop and shaved (labourers, clerks), a 1920s bob and a low bun (women)."""
    out = []
    C = np.array([0.0, 0.006])                                            # the head's vertical axis (x, y)
    if style in ('crop', 'shaved'):
        top_l, side_l = ((0.016, 0.026), (0.008, 0.014)) if style == 'crop' else ((0.0035, 0.006), (0.003, 0.005))
        for root, nr in zip(roots, nrms):
            x, y, z = root
            top = z > 1.684 or nr[2] > 0.55
            d = np.array([-0.08 * np.tanh(x / 0.03), 0.8, -0.5]) if top else np.array([0.12 * np.tanh(x / 0.02), 0.25, -1.0])
            L_ = rng.uniform(*(top_l if top else side_l))
            out.append(tangent_walk(bvh, root, nr, d, L_, 6, lambda q: 0.01 + 0.03 * np.sin(np.pi * q), jitter=0.12))
        for root, nr in zip(roots[: len(roots) // 2], nrms[: len(roots) // 2]):     # a dense short underlayer
            out.append(tangent_walk(bvh, root, nr, np.array([rng.uniform(-.5, .5), .6, -.4]), rng.uniform(.003, .006), 4,
                                    lambda q: .01, jitter=.1))
        return build_curves('Hair', out, 0.000040, 0.000010, coll, mat)
    if style == 'bob':
        for root, nr in zip(roots, nrms):
            x, y, z = root
            if y < -0.03 and z > 1.66 and abs(x) < 0.048:                     # a fringe over the forehead
                L_ = max(0.012, (z - 1.646) * 1.05) * rng.uniform(0.95, 1.05)
                out.append(tangent_walk(bvh, root, nr, np.array([0.1 * np.tanh(x / 0.02), -0.2, -1.0]), L_, 8,
                                        lambda q: 0.03 + 0.05 * q, jitter=0.05))
                continue
            # down over the crown and sides on the skull, then falling free to the jaw, curving in at the ends
            first = tangent_walk(bvh, root, nr, np.array([0.35 * np.sign(x or 1), 0.15, -1.0]), max(0.01, (z - 1.632) * 1.1), 8,
                                 lambda q: 0.02 + 0.05 * q, jitter=0.04)
            p = first[-1].copy(); pts = list(first)
            v = p[:2] - C; r = np.linalg.norm(v) + 1e-9; u = v / r
            r_out = max(r + 0.006, 0.094 if abs(np.arctan2(p[0], -(p[1] - C[1]))) > 0.9 else r + 0.006)
            z_end = (1.548 if p[1] < -0.02 else 1.536) + rng.uniform(-0.004, 0.004)
            n_drop = 7
            for k in range(1, n_drop + 1):
                t = k / n_drop
                rr = r + (r_out - r) * min(1, t * 2.5) - 0.006 * t ** 3            # out over the ear, in at the tip
                zz = p[2] + (z_end - p[2]) * t
                xy = C + u * rr
                pts.append(np.array([xy[0], xy[1], zz]))
            out.append(np.array(pts))
        return build_curves('Hair', out, 0.000034, 0.000010, coll, mat)
    if style == 'bun':
        B = np.array([0.0, 0.090, 1.592])
        for root, nr in zip(roots, nrms):
            d = B - root
            out.append(tangent_walk(bvh, root, nr, d / (np.linalg.norm(d) + 1e-9), np.linalg.norm(d) * 0.95, 10,
                                    lambda q: 0.01 + 0.03 * q, jitter=0.03))
        # the bun: strands coiled round a knot at the back of the head
        nb = np.array([0.0, 1.0, 0.25]); nb /= np.linalg.norm(nb)
        e1 = np.array([1.0, 0.0, 0.0]); e2 = np.cross(nb, e1)
        for i in range(26000):
            r0 = 0.030 * np.sqrt(rng.uniform(0.02, 1.0)); ph0 = rng.uniform(0, 2 * np.pi); sweep = rng.uniform(2.5, 5.0)
            hgt = rng.uniform(-0.012, 0.012) * (1 - (r0 / 0.032) ** 2) ** 0.5
            ph = ph0 + np.linspace(0, sweep, 14)
            pts = [B + nb * (0.018 + hgt) + r0 * (np.cos(a) * e1 + np.sin(a) * e2) for a in ph]
            out.append(np.array(pts))
        return build_curves('Hair', out, 0.000055, 0.000030, coll, mat)
    raise ValueError(style)


def scalp_hair(body_ob, bvh, coll, mat, n=55000):
    """1920s student cut: short back and sides, longer on top, parted on his left and combed across and back."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = body_ob.evaluated_get(dg).to_mesh()
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    body_ob.evaluated_get(dg).to_mesh_clear()
    # scalp mask: above a hairline that runs across the forehead, round the temples, over the ears, to the nape
    x, y, z = V.T
    ang = np.arctan2(x, -y)                                     # 0 front, +-pi back
    hairline = np.interp(np.abs(ang), [0, .55, .95, 1.25, 1.55, 2.0, np.pi],
                         [1.685, 1.689, 1.670, 1.620, 1.640, 1.585, 1.565])
    hairline += 0.0008 * np.sin(17 * ang + 0.7) + 0.0005 * np.sin(41 * ang - 0.9)
    if PZ['sex'] == 'f':
        hairline -= 0.012 * np.clip((np.abs(ang) - 1.6) / 1.0, 0, 1)
    head = (V[:, 2] > 1.45) & (np.hypot(x, y - 0.01) < 0.11)
    ear_gap = np.zeros(len(V), bool)
    for s in (1, -1):
        ear_gap |= F.ear(V, s) < 0.006
    cand = np.where(head & (z > hairline) & ~ear_gap)[0]
    pick = rng.choice(cand, size=min(n, len(cand) * 8), replace=True)
    P = V[pick] + rng.normal(0, 0.0015, (len(pick), 3))
    roots, nrms = snap(bvh, P)
    if HAIR_SKIP is not None:
        keep = np.array([not HAIR_SKIP(r) for r in roots], bool)
        roots, nrms = roots[keep], nrms[keep]
    part_x = 0.028 if PZ['hair'] != 'parted_west' else -0.026         # a westerner parts on his right
    if PZ['hair'] in ('crop', 'shaved', 'bob', 'bun'):
        return other_hair(PZ['hair'], roots, nrms, bvh, coll, mat)
    strands = []
    for root, nr in zip(roots, nrms):
        x, y, z = root
        a = np.arctan2(x, -y)
        # the small side of the part (his left, above the temple) is long hair combed down toward the ear,
        # not the short side hair; otherwise nothing covers it and the skin shows through
        top = z > 1.684 or nr[2] > 0.55 or (x > part_x and z > 1.650 and y < 0.03)
        if top:
            # away from the part: the larger side (his right) goes across and back, the small side down to his left
            side = np.sign(x - part_x) or 1
            dirv = np.array([0.55 * side, 0.75, -0.15]) if side < 0 else np.array([0.8, 0.25, -0.35])
            # the part runs only from the front hairline back to the crown; behind the crown everything is
            # combed back and down, so the part does not open a line of scalp down the back of the head
            back = float(np.clip((y + 0.005) / 0.04, 0, 1)); back = back * back * (3 - 2 * back)
            dirv = (1 - back) * dirv + back * np.array([-0.10 * np.tanh(x / 0.03), 1.0, -0.55])
            length = rng.uniform(0.042, 0.062) * (1.0 if z > 1.69 else 0.8)
            lift = lambda q: 0.015 + 0.08 * np.sin(np.pi * q)      # volume off the scalp on top
        else:
            # sides fall down and a little back; round the back of the head the strands lean in toward the
            # midline (never apart), so the hair from above covers the nape instead of opening a line of scalp
            rear = float(np.clip((abs(a) - 1.9) / 0.6, 0, 1))
            lat = (1 - rear) * 0.15 * np.tanh(x / 0.02) - rear * 0.10 * np.tanh(x / 0.03)
            dirv = np.array([lat, 0.35 if abs(a) > 1.6 else 0.15, -1.0])
            length = rng.uniform(0.012, 0.02) if z < 1.63 else rng.uniform(0.02, 0.034)
            lift = lambda q: 0.01 + 0.025 * np.sin(np.pi * q)
        strands.append(tangent_walk(bvh, root, nr, dirv, length, 10, lift, droop=0.08, jitter=0.025))
    # clumping: pull tips toward a few neighbours' mean, so strands read as hair, not fur
    tips = np.array([s_[-1] for s_ in strands])
    from mathutils.kdtree import KDTree
    kd = KDTree(len(tips))
    for i, t in enumerate(tips):
        kd.insert(Vector(t), i)
    kd.balance()
    out = []
    for s_ in strands:
        near = kd.find_n(Vector(s_[-1]), 8)
        c = np.mean([np.array(v[0]) for v in near], axis=0)
        w = np.linspace(0, 0.55, len(s_))[:, None]
        out.append(s_ * (1 - w) + (s_ + (c - s_[-1])) * w)
    # A short, close-to-scalp underlayer fills the part/crown under the long
    # combed guides. These are individual native strands, not an opaque cap.
    for root, nr in zip(roots, nrms):
        direction = np.array([rng.uniform(-0.5,0.5), 0.6, -0.3])
        out.append(tangent_walk(bvh, root, nr, direction, rng.uniform(.008,.014), 5,
                                lambda q: .006 + .010*np.sin(np.pi*q), jitter=.10))
    return build_curves('Hair', out, 0.000038, 0.000008, coll, mat)


def main():
    global body, root
    argv = sys.argv[sys.argv.index('--') + 1:]
    IN, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    bpy.ops.wm.open_mainfile(filepath=IN)
    body = bpy.data.objects.get('Body') or bpy.data.objects.get('ChenLiang_HeadClay')
    if body is None:
        raise RuntimeError('Expected Body or ChenLiang_HeadClay')
    root = bpy.data.collections.get('ChenLiang') or bpy.data.collections.get('ChenLiang_Clay')
    for name in ('Eye_L', 'Eye_R', 'Cornea_L', 'Cornea_R', 'Brows', 'Lashes', 'Hair'):
        ob = bpy.data.objects.get(name)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)
    write_masks(body)
    body.data.materials.clear()
    body.data.materials.append(skin_material())
    c_eyes = collection('Eyes', root)
    make_eyes(c_eyes)
    c_hair = collection('Hair', root)
    bvh = surface_bvh(body)
    hm = hair_material('Hair', 1.0, 0.28)
    bm = hair_material('Brows', 0.97, 0.34)
    brows(bvh, c_hair, bm)
    lashes(c_hair, bm)
    scalp_hair(body, bvh, c_hair, hm)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    log('saved', OUT)


if __name__ == '__main__':
    main()
