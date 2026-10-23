"""Fit a camera to the 30 May 1925 photograph from marked control points (system python3 + numpy).

  python3 blender/photo_fit.py docs/screens/v2/louza-v2/blender

Reads control_world.json (world XYZ of features in the Blender build, written by street_louza.py) and the
pixel positions marked by hand on refs/nanking-rd-1925-05-30.jpg (PHOTO below, 1920 x 1360). Solves camera
position, bearing, pitch, roll and horizontal FOV by Levenberg-Marquardt on the "structure" points, then
reports the residual of every point and, for the movable street furniture, where it would have to stand
to sit on its photo position. Writes photo_fit.json (camera) and photo_fit_report.json.
"""
import json
import math
import os
import sys

import numpy as np

DIR = sys.argv[1] if len(sys.argv) > 1 else "docs/screens/v2/louza-v2/blender"
W, H = 1920, 1360
# hand-marked on the photograph (pixels, origin top-left); ± ~6 px except where noted
PHOTO = {
    "corner_cornice": (700, 548),   # top of the string course where the splayed wing meets the street face
    "corner_cap": (690, 50),        # top of the tiled cap over the corner pier (±15 px, soft)
    "pier_e_cap": (515, 605),       # top of the east gate pier's cap (±10 px)
    "letters_start": (712, 540),    # foot of the "D"
    "letters_end": (1515, 668),     # foot of the last letter of "Co."
    "lamp_n1": (1017, 118),         # bulb of the gooseneck lamp on the pole in front of Dong Chong
    "pole_n2_foot": (1497, 958),    # pole at the end of the letter run, at the pavement
    "pole_n3_foot": (1738, 952),    # next pole east
    "dc_win1_tl": (722, 288),       # outer top-left of Dong Chong's first upper window
    "splay_winR_tr": (562, 243),    # outer top-right of the wing's right-hand window
    "splay_winL_tl": (172, 262),    # outer top-left of the wing's left-hand window
    # checks: marked after the fit and not used in it (±10 px). They mainly test heights: the windows' x
    # positions were placed from other photo points (DC_WINS)
    "dc_win1_sill_bl": (716, 468),  # bottom-left of the first upper window's sill
    "dc_win2_sill_bl": (962, 503),  # bottom-left of the second upper window's sill
}
CHECKS = ["lamp_n1", "dc_win1_sill_bl", "dc_win2_sill_bl"]   # lamp_n1: its pole's x was placed from another photo point
STRUCTURE = ["corner_cornice", "corner_cap", "pier_e_cap", "letters_start", "dc_win1_tl", "splay_winR_tr", "splay_winL_tl"]
# street furniture whose position along the street is what we want to find: x is free in the fit, y and z
# are known (pole feet on the north pavement line of poles, letter feet on the façade at the cornice)
FREE_X = ["pole_n2_foot", "pole_n3_foot", "letters_end"]
PRIOR_Z, PRIOR_Z_SD = 1.26, 0.12
# the street's vanishing point: where the cornice line and the eave line of Dong Chong meet (±80 px);
# it pins the camera's bearing relative to the street, which the clustered corner points cannot
VP_STREET, VP_SD = (2890.0, 864.0), 80.0
# lens: a soft prior at 65° (a 4x5 press camera with a ~100 mm lens). With the vanishing point in, the fit
# settles at ~68° either way: loosening the priors (FOV sd 60°, height sd 5 m) gives 68.6°, 1.29 m, same error
PRIOR_HFOV, PRIOR_HFOV_SD = 65.0, 6.0   # camera height from the people (waist-level press camera), see notes


def basis(b, p, r):
    F = np.array([math.sin(b) * math.cos(p), math.cos(b) * math.cos(p), math.sin(p)])
    R = np.array([math.cos(b), -math.sin(b), 0.0])
    U = np.cross(R, F)
    R, U = R * math.cos(r) + U * math.sin(r), U * math.cos(r) - R * math.sin(r)
    return F, R, U


def project(q, X):
    x, y, z, b, p, r, hf = q
    F, R, U = basis(b, p, r)
    f = (W / 2) / math.tan(hf / 2)
    d = np.asarray(X) - np.array([x, y, z])
    return np.array([W / 2 + f * d @ R / (d @ F), H / 2 - f * d @ U / (d @ F)])


def ray(q, uv):
    x, y, z, b, p, r, hf = q
    F, R, U = basis(b, p, r)
    f = (W / 2) / math.tan(hf / 2)
    d = F + R * (uv[0] - W / 2) / f - U * (uv[1] - H / 2) / f
    return np.array([x, y, z]), d / np.linalg.norm(d)


def resid(q, names, world):
    out = [project(q[:7], world[n]) - np.array(PHOTO[n]) for n in names]
    for i, n in enumerate(FREE_X):
        X = world[n].copy()
        X[0] = q[7 + i]
        out.append(project(q[:7], X) - np.array(PHOTO[n]))
    x, y, z = q[:3]
    vp = project(q[:7], np.array([x, y, z]) + np.array([1e7, 0.0, 0.0]))
    out.append((vp - np.array(VP_STREET)) / VP_SD * 6.0)
    out.append(np.array([(q[2] - PRIOR_Z) / PRIOR_Z_SD * 6.0, math.degrees(q[5]) * 6.0, (math.degrees(q[6]) - PRIOR_HFOV) / PRIOR_HFOV_SD * 6.0]))   # soft priors: height, no roll
    return np.concatenate(out)


def fit(q, names, world, iters=200):
    lam = 1e-2
    for _ in range(iters):
        r0 = resid(q, names, world)
        J = np.zeros((len(r0), len(q)))
        for i in range(len(q)):
            dq = np.zeros(len(q))
            dq[i] = 1e-5
            J[:, i] = (resid(q + dq, names, world) - r0) / 1e-5
        A = J.T @ J
        step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -J.T @ r0)
        if np.sum(resid(q + step, names, world) ** 2) < np.sum(r0 ** 2):
            q, lam = q + step, lam * 0.4
        else:
            lam *= 4
    return q


def main():
    world = {k: np.array(v) for k, v in json.load(open(os.path.join(DIR, "control_world.json"))).items()}
    names = [n for n in STRUCTURE if n in world]
    q0 = np.array([-20.3, -6.0, 1.26, math.radians(38), math.radians(7.3), 0.0, math.radians(57.5)] + [world[n][0] for n in FREE_X])
    q = fit(q0, names, world)
    free = {n: round(float(q[7 + i]), 2) for i, n in enumerate(FREE_X)}
    q = q[:7]
    rep = {"camera": {"pos": [round(v, 3) for v in q[:3]], "bearing": round(math.degrees(q[3]), 2), "pitch": round(math.degrees(q[4]), 2),
                      "roll": round(math.degrees(q[5]), 2), "hfov": round(math.degrees(q[6]), 2)}, "points": {}}
    for n in PHOTO:
        if n not in world:
            continue
        uv = project(q, world[n])
        dx, dy = uv - np.array(PHOTO[n])
        rep["points"][n] = {"photo": PHOTO[n], "model": [round(uv[0], 1), round(uv[1], 1)], "dx": round(dx, 1), "dy": round(dy, 1),
                            "err_px": round(math.hypot(dx, dy), 1), "used_in_fit": n in names,
                            "role": "fit" if n in names else "x-solved" if n in FREE_X else "check" if n in CHECKS else "other"}
    # where movable furniture would have to stand to land on its photo position (x solved in the fit;
    # the lamp: where its ray crosses the lamp height)
    hints = {n: {"x_fit": free[n], "x_model": round(float(world[n][0]), 2)} for n in FREE_X}
    o, d = ray(q, PHOTO["lamp_n1"])
    t = (world["lamp_n1"][2] - o[2]) / d[2]
    hints["lamp_n1"] = {"xyz_at_lamp_height": [round(float(v), 2) for v in (o + t * d)], "model": [round(float(v), 2) for v in world["lamp_n1"]]}
    rep["hints"] = hints
    errs = [p["err_px"] for p in rep["points"].values()]
    rep["summary"] = {"mean_err_px": round(float(np.mean(errs)), 1), "max_err_px": round(float(np.max(errs)), 1),
                      "fit_rms_px": round(float(np.sqrt(np.mean(np.concatenate([project(q, world[n]) - np.array(PHOTO[n]) for n in names]) ** 2))), 1), "image": [W, H]}
    json.dump({"pos": rep["camera"]["pos"], "bearing": rep["camera"]["bearing"], "pitch": rep["camera"]["pitch"],
               "roll": rep["camera"]["roll"], "hfov": rep["camera"]["hfov"]}, open(os.path.join(DIR, "photo_fit.json"), "w"), indent=1)
    json.dump(rep, open(os.path.join(DIR, "photo_fit_report.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))


main()
