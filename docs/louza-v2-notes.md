# Louza stretch v2: photo-matched polish (section A, game x −32…28)

> Superseded in part by [louza-v3-notes.md](louza-v3-notes.md) (2026-12-03): both photos, honest roles, and the corrections they agree on.

Goal: make the Blender street outside Louza Police Station read like the two photographs taken there on
30 May 1925 (`docs/research/refs/nanking-rd-1925-05-30.jpg`, `bnf-nanking-rd-troubles-1925.jpg`), after
Jenny's "太假，完全没有历史感" on v1. Evidence: `docs/screens/v2/louza-v2/` (that folder is gitignored like the
rest of `docs/screens/`, so it stays local).

## Method: fit the photographer's camera, then build to it

1. Eleven features were hand-marked on the photo (±6 px; the corner cap ±15 px). See `PHOTO` in `blender/photo_fit.py`.
2. `street_louza.py` writes the same features' world positions (`control_world.json`).
3. `photo_fit.py` solves the camera (position, bearing, pitch, roll, horizontal FOV) by Levenberg–Marquardt
   on the 7 building points. Three furniture points (two pole feet, the end of the letter run) enter with
   their position along the street left free. That free x is how the poles and the frontage length were
   placed. There are three soft priors:
   - the street's vanishing point (where Dong Chong's cornice and eave lines meet, ±80 px);
   - camera height 1.26 ± 0.12 m, from the people in the photo (a waist-level press camera);
   - horizontal FOV 65 ± 6°. The points constrain FOV only weakly: fit RMS is 16.8 px at 81°, 20.7 at 65° and 23.4 at 55°.
4. Things the fit then moved, compared with v1:
   - Dong Chong became a corner building, with a wing splayed 38° to the street.
   - Its frontage is 16.6 m. Its shop bays are unequal (pilasters at 0, 2.3, 5.2, 10.4 and 16.2 m).
   - Its ground storey is 4.6 m, and the eave is at 8.1 m.
   - The east gate pier moved 1.25 m east.
   - The north poles moved to −29.5, −20.5, −11.4, −2.0, 5.4, 14 and 22.5. The lamp on the pole in front of Dong Chong is now at 7.35 m.
   - The tree is now at (−17.6, −12.6 game).
   - The window, sign and raised-character positions were back-projected from the photo onto the façade.
5. The fitted camera is game `goto(-18.79, 4.17, -39.52)`, pitch 7.85°, eye 1.26 m, horizontal FOV 68.0°.
   With the priors loosened (FOV sd 60°, height sd 5 m) the fit gives 68.6° and 1.29 m with the same error,
   so the priors do not drive it.
   - The in-game frame (vertical FOV 58°) is centre-cropped to that FOV and scaled to the photo's 1920 × 1360.
   - The control points are projected through the live three.js camera (`ingame-afternoon/photo-pose-proj.json`),
     so the in-game offsets are measured from the rendered frame. They agree with the analytic fit to about 1 px.
   - The photo comparison uses `?sun=afternoon`: the shooting was at about 15:40, and both photos were taken
     soon after, with the sun in the west-south-west. The walk itself is a morning scene, and the
     `-morning` files show that.

### Control-point offsets, game − photo, in photo pixels (1920 wide)

Roles:
- **fit**: used to solve the camera.
- **x-solved**: the position along the street was solved in the fit (that is how the poles and the frontage length were placed); its height is model geometry.
- **check**: not used in the fit. The two sills were marked after the fit (±10 px). They mainly test heights, because the windows' x positions came from other photo points. The lamp's pole was placed from a different photo point.

| role | point | photo | game | dx | dy | err |
|---|---|---|---|---|---|---|
| fit | corner_cornice | 700, 548 | 696, 538 | −3.8 | −9.5 | 10.2 |
| fit | corner_cap (±15) | 690, 50 | 654, 39 | −35.6 | −11.4 | 37.3 |
| fit | pier_e_cap | 515, 605 | 524, 620 | 8.6 | 14.5 | 16.9 |
| fit | letters_start | 712, 540 | 704, 536 | −7.8 | −4.1 | 8.9 |
| x-solved | letters_end | 1515, 668 | 1528, 676 | 12.8 | 8.2 | 15.2 |
| check | lamp_n1 | 1017, 118 | 1029, 126 | 12.2 | 8.5 | 14.9 |
| x-solved | pole_n2_foot | 1497, 958 | 1506, 968 | 9.5 | 10.5 | 14.2 |
| x-solved | pole_n3_foot | 1738, 952 | 1755, 949 | 16.7 | −2.7 | 16.9 |
| fit | dc_win1_tl | 722, 288 | 727, 265 | 4.9 | −22.9 | 23.4 |
| fit | splay_winR_tr | 562, 243 | 569, 265 | 6.8 | 21.6 | 22.7 |
| fit | splay_winL_tl | 172, 262 | 193, 260 | 21.4 | −1.6 | 21.5 |
| check | dc_win1_sill_bl | 716, 468 | 718, 459 | 2.5 | −9.2 | 9.6 |
| check | dc_win2_sill_bl | 962, 503 | 963, 510 | 1.1 | 7.3 | 7.3 |

Summary:
- All 13 points: mean 16.8 px (0.9 % of the width), median 15.2, max 37.3.
- Checks: mean 10.6 px, max 14.9.
- After a post-hoc best scale-and-shift (scale 0.992): mean 15.2 px.

Caveats:
- Most of the geometry was placed through this same camera on these same photo points: the splay angle and
  length, the pier, the bays, the windows and the poles. Apart from the three checks (which mostly test heights), the residuals show that
  one plausible camera puts every feature within about 1–2 % of the frame at once. That is a fit, not an
  independent test.
- Four fit points cluster near the corner.
- v1 had no fitted pose. Its comparison used an eyeballed angle, and features such as the splayed corner did not exist.

## What changed

**Textures** (`blender/street_textures.py`)
- Stucco: sooty, mid-dark render with soft paler lime-wash patches and rain streaks.
- Brick: darker, with soot mottling.
- Road: smooth and pale, joints barely visible, as in the photo.
- New `leaf_c.png` card (London plane).
- New atlas entries, each with a zh and an en version in the same layout (`public/images/signs_en.png` updated):
  - `dc_vert` 同昌車行 and `dc_vert2` 腳踏車 / BICYCLES: raised characters on Dong Chong's wall;
  - `notice` 工部局警務處告示 / S.M.P. NOTICES;
  - `emblem`: a hanging box sign.

**Street** (`blender/street_louza.py`)
- Dong Chong corner building:
  - the splayed wing: sooty stucco, two dark windows, a notice board, a side door with an enamel plate,
    a pale corner pilaster, and a tall corner pier under a tiled cap with upturned corners;
  - pilastered shop bays with fret valances under a deep cornice;
  - raised "DONG CHONG CYCLE & MOTOR Co." starting at the corner;
  - six tall white sash windows, small scalloped awnings, hanging emblem signs and the round 車 sign;
  - a deep tiled eave on timber brackets, carried on over three shops at the same height;
  - roof pavilions under flared tiled hoods.
- Tree: a branching trunk of tapered limbs leaning over the gate, with 336 alpha leaf cards. They cast dappled shadow.
- Background: two period commercial blocks.
  - Block A is 30 m tall with 6 storeys. Block B is 21 m with 4.
  - Both have string courses, pilaster strips, framed window pairs, iron balconies, a heavy cornice, and a parapet with piers and urns.
  - Both are slightly darkened by the grime pass, and the haze lightens them with distance (pale and towering, as in the photo).
- Overhead:
  - poles are now 11 m with three crossarms, giving 12 wires a side per span;
  - tram span wires and contact wires;
  - about 48 service drops;
  - wires 12 mm thick, so they read at a distance.
- Grime: the large street-facing wall faces are cut on a 0.65 m world grid. World-space soot blotches at two
  scales, rain streaks, a pavement dirt band and darker zones are baked into vertex colour (it multiplies the texture).
- Gate: rendered piers with granite bands (grey in the photo). The west railing has spear-heads. The west gate leaf is wide open and the east one ajar.
- Poles are pale weathered timber (`polewood_c.png`), the tree is on its own Bark material, and the rail heads read pale.

**Light** (`src/walk/Atmosphere.tsx`, new)
- A warm sun that follows the game phase: morning from the south-east, about 50° up; afternoon low in the west-south-west, as in the photos. `?sun=morning|afternoon` overrides it.
- A 4096 shadow map in a 52 × 40 m frustum that follows the camera, snapped to whole texels.
- Hemisphere fill and IBL lightformers (hazy sky, a warm glow in the sun's quarter, road bounce, darker street-side horizons).
- `fogExp2` haze.
- `AtmosphereGrade`: saturation −0.22, contrast +0.14.

**Tram** (`blender/tram.py`, `blender/tram_textures.py`, `src/walk/TramCar.tsx`, `public/models/tram.glb`, 46 kB)
- A Brush four-wheel single-deck car: a saloon with six windows a side, open platforms behind curved dashes,
  headlamps, a clerestory with lights, and a trolley pole up to the 5.8 m contact wire.
- Roof board 南洋兄弟煙草公司 and route board 1 靜安寺 — 外灘; both carry English versions for `?signs=en`.
  The advertiser is reconstruction. The livery (dark green and cream) is uncertain.
- It has the same movement and stop logic as `Tram` in `Life.tsx`. It has no occlusion fade, because in first person the camera is the player.

**Game glue** (`src/walk/LouzaSection.tsx`): the `POLES` collision list now matches the Blender poles. Glass,
interiors, goods, insulators, bulbs and lanterns no longer cast shadows. The English atlas loads only for `?signs=en`.

## Review

An independent reviewer subagent read the diff and found no blockers. Fixed after the review:
- window glass z-fighting the wall face;
- overlapping eaves and duplicate party walls at shop joints;
- tram state not reset on revisit (`resetTram()` on mount);
- horizontal Chinese now reads right to left (fascias, plates, the notice board, tram boards), and 至 replaces the dash;
- photo-fit roles relabelled honestly, with held-out checks added;
- the sun now follows the phase (afternoon light for the photo match);
- nits: memoised light-view matrices, shadow depth 80 m, English textures loaded only for `?signs=en`,
  tram life-guard hangers and trolley height, tints, daytime bulbs, gate rails, pale weathered poles,
  pale rails, rendered (not red) gate piers, a taller and paler background block, a lower tree crown.

## Numbers (headless Chrome for Testing, Metal, 1920 × 1200)

| | v1 (committed GLB, old lights, `<Tram>`) | v2 (this, wired as below) |
|---|---|---|
| GLB (meshopt) | 1.91 MB, 68k tris | 2.49 MB, 98k tris, 24 materials (one draw call each) |
| draw calls / triangles, street only (`people=0`), busiest of 3 views | 108 / 208k | 104 / 257k |
| draw calls / triangles with the people session's crowd | 128–130 / 666–742k | 114–127 / 343–437k |
| tram GLB | (box placeholder) | 47 kB, 2.2k tris |

The crowd's share varies from run to run (it streams in and moves). The v2 street costs about 50k
triangles more than v1, mostly the 4096 shadow pass and the wires.

## Wiring for WalkPage.tsx (not applied: that file belongs to the people session)

Two new imports. In the Canvas, the `<color>`, `<fog>`, `<Lights>` and `<Environment>` block becomes
`<Atmosphere />`, and `<Tram />` becomes `<TramCar />`. `<AtmosphereGrade />` goes after `<ToneMapping>`.
The exact diff is at `side-session-notes/…/wiring.diff`, with the full wired file as `WalkPage.wired.tsx`.
All the v2 screenshots were taken with exactly that wiring (the morning ones at default settings, the photo match with `&sun=afternoon`). A temporary copy was swapped in through
playwright request interception; the real file was left untouched.

## What remains

- The photo's walls are still blotchier and more stained at the 0.2–1 m scale than ours. A façade-specific
  painted grime atlas, rather than tiling plus vertex noise, would close most of the remaining gap.
- The corner cap is 37 px off (the cap's shape and height are a guess).
- The upper windows sit about 22 px off vertically, in opposite directions on Dong Chong and the wing,
  which suggests the wing's storey heights differ a little from Dong Chong's.
- The photo shows awnings and hanging boards on the next shops east, crowding the pavement edge. Ours are sparser.
- The fret valances and shop interiors read black. The photo shows goods and figures in the openings.
- The south side (in shade all morning) is still the v1 shophouse kit, only re-textured.
- There is no trailer car yet (the research says motor cars towed a centre-entrance trailer) and no stop shelter.
- `docs/screens/` is gitignored, so this evidence is local. Re-run with:
  - `python3 blender/street_textures.py`;
  - `blender … street_louza.py -- public/models docs/screens/v2/louza-v2/blender`;
  - `python3 blender/photo_fit.py docs/screens/v2/louza-v2/blender`;
  - the playwright shots script (in the session scratchpad; it swaps in the wired `WalkPage`);
  - `python3 blender/photo_compare.py <shot> <proj.json> docs/screens/v2/louza-v2`.
