# Louza stretch v3: matching both 1925 photographs (2026-12-03)

Follows [louza-v2-notes.md](louza-v2-notes.md). Jenny asked for 场景完全还原 (restore the scene completely).
Evidence: `docs/screens/v2/louza-v3/` (gitignored, local):
- `before-after.png`;
- `ingame-sheet.png`;
- `final/cmp/photo-vs-game.png` and the `-grey` version;
- `final/cmp/photo-vs-game-bnf.png`.

## Two photographs, and what is actually a test

v2 placed the geometry by fitting the Commons photo (`refs/nanking-rd-1925-05-30.jpg`). v3 also marks the same
features on the BnF photo (`refs/bnf-nanking-rd-troubles-1925.jpg`, taken a few seconds apart from almost the
same spot) and solves its camera by resection (`photo_fit.py --photo bnf`). It uses the same soft priors on
height, roll and FOV as the Commons camera.

Before v3, both photos showed the same systematic errors:
- Dong Chong's window heads were about 0.25 m too high, and the sills about 0.12 m too high;
- the wing's windows were about 0.2 m too low;
- the corner cap stood west of the photos';
- the letter run was about 0.15 m too long;
- the lamp stood about 0.25 m too far over the road.

**v3 corrected the geometry on those residuals from both photos, including the old "check" points (the sills,
the lamp).** So none of those points tests the model any more, and the BnF photo is no longer independent either.
The reports now label every point by role:
- **fit**: it solves a camera;
- **tuned**: geometry was adjusted on it;
- **fresh**: marked on both photos after the v3 geometry was frozen, and never tuned on.

The fresh points are the bottom-left corners of the wing's two windows. Those windows' tops were fit points and
their height was tuned, so the fresh points test window size and sill height. They do not test the whole model,
and their x came from v2.

| in-game, photo pixels (1920 wide) | v2 (before v3) | v3 |
|---|---|---|
| Commons: all points, mean / median / max | 16.8 / 15.2 / 37.3 | 14.2 / 11.9 / 34.6 |
| BnF: all points, mean / median / max | 16.7 / 11.7 / 65.4 | 13.0 / 9.7 / 31.1 |
| **fresh checks (in-game, the headline): Commons / BnF** | — | **22.6 / 26.4** |
| Commons: edge-map correlation, upper 55 % of frame | 0.196 | 0.220 |
| BnF: edge-map correlation | 0.186 | 0.193 |
| Commons / BnF: blurred-tone correlation | 0.649 / 0.383 | 0.640 / 0.393 |

Analytic fit RMS: Commons 8.4 px, BnF 9.1 px.

The headline numbers are the in-game ones (`photo_compare.py`): points projected through the live three.js camera
in the rendered frame. The analytic report (`photo_fit_report*.json`) uses the fitted camera directly, roll
included; the game camera has no roll. So the two can differ by several pixels per point, for example the
Commons fresh points, at 22.0 and 14.5 px analytic against 21.8 and 23.4 px in-game.

What the fresh checks show:
- Both photos agree that the bottoms of the wing's windows sit about 0.2 m lower than in the model.
- That is, the wing's windows are taller in reality. It is left uncorrected on purpose, so it stays a test result.
- The next pass should fix it, after marking new fresh points.

On the whole-image measures (upper 55 % of the frame):
- Edge correlation asks whether lines fall in the same places; tone correlation whether the light and dark masses do.
- Both moved only a little. The photo is a high-contrast print, and the game is a colour render.
- The BnF tone score is low in both versions because of that photo's dark frame edge.

## What else changed, and why (each compared against the photos)

- **Stucco**: new tileable FFT-noise texture. The old `noise()` helper averaged half-period shifts, so it repeated at half the tile.
  - Lime wash survives in torn, vertically running patches on a gritty, smoke-dark render, with fine pale speckle in the dark.
  - The wash is held to 70 % strength, because at full strength it read as camouflage up close at eye level.
  - The vertex grime at metre scale was toned down: its soft blobs read as tree shadow.
- **Fret valances** are pale weathered carving, and 0.15 m taller (the photos show them light).
- **Canvas shop blinds** with scalloped valances over Dong Chong's two wide bays. They are pale in both photos; their exact cut is reconstruction.
- **Canvas** is weathered grey rather than white.
- **Deeper eave** (1.5 m): the photos show the whole top of the upper storey in shadow.
- **Roof pavilions** under broad, flatter flared hoods. Tiles are darker (near-black in the photos).
- **Window awnings** are bigger, with side cheeks, and one more window has one.
- **Eave shops**: a long board hung on a bracket from the upper wall, and lanterns. Both are reconstruction, period-typical.
- **Tree**: the canopy now leans toward the street, so more of it hangs in front of the wing, as in the photos.
  - Some branch shadow still falls on the wing.
  - The canopy's exact spread is a compromise between appearing in the photo frame and not crossing the wing.
- **Background blocks**: block B is 27 m, there is a new block C to x 58, and they are no longer darkened. The haze pales them, and the photo's background runs to the frame edge.
- **Rails**: the GLB's own rail heads were removed.
  - Another session's `src/walk/TramTracks.tsx` now draws dark grooved tracks over the whole street; the old heads sat under it and could only z-fight.
  - The photos show only a faint line on a near-white road, so those tracks are darker than the photos. That is for whoever owns `TramTracks.tsx` to decide.
- **Light for the photo match**: `?sun=photo` (dev only, in `Atmosphere.tsx`).
  - It is an empirical lighting fit, about 215° and 58° up, to what the photos show: a deep eave shadow and an unshaded wing.
  - It is not a time of day. That direction is not on the sun's path over Shanghai on 30 May (215° comes at about 12:20 and 78°; 58° comes at about 14:05 and 261°).
  - Gameplay is unaffected: it keeps morning and afternoon by stage.
- **`scripts/louza_shots.mjs`** (new, in the repo this time): photo-match frames, eye-level views and draw-call counts.
  - It projects the control points through the live camera for `photo_compare.py`.
  - It needs a `playwright-core` (path in `PLAYWRIGHT_CORE`) and Chrome for Testing.

## Cost

- `louza_section.glb`: 3.03 MB (meshopt), 112k triangles, 24 materials.
- Street only (`people=0`): 98 draw calls / 284k triangles. With the crowd: 129 / 472k.

## Re-run

```
python3 blender/street_textures.py && cp assets-src/street/signs_en.png public/images/
blender -b --factory-startup --python blender/street_louza.py -- public/models docs/screens/v2/louza-v2/blender
gltf-transform meshopt public/models/louza_section.glb …   # compress just this file
python3 blender/photo_fit.py docs/screens/v2/louza-v2/blender --resect
python3 blender/photo_fit.py docs/screens/v2/louza-v2/blender --photo bnf
PLAYWRIGHT_CORE=…/playwright-core/index.mjs node scripts/louza_shots.mjs docs/screens/v2/louza-v3/final 5173
python3 blender/photo_compare.py <dir>/photo-pose.png <dir>/photo-pose-proj.json <dir>/cmp
python3 blender/photo_compare.py <dir>/bnf-pose.png <dir>/bnf-pose-proj.json <dir>/cmp -bnf --photo bnf
```

## Still not like the photos

- **The people.** The photos show a line of Sikh constables and officers outside the gate. That belongs to the story and crowd code (Story.tsx, Population), not the street.
- **The south-side shophouses**: still the v1 kit. They are not in either photo.
- **The wing's window heights**: about 0.2 m off, per the fresh checks.
- **The corner cap's shape**, which is a guess.
- **Shop interiors and fine signage:**
  - the openings read black;
  - the photo's many small hanging boxes and boards past Dong Chong are only partly there;
  - the white signboard frame on the far right is missing.
- **The photo's tonal range**: it is a high-contrast print, with burnt-out road and deep blacks. The game grade is gentler on purpose, to stay readable to play.
