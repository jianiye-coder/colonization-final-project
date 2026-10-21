# Optimization pass v1: plan

Status: draft by the coordinator, to be reviewed. Follows the web-3d-project playbook (budgets, pitfalls, verification).

## Baseline (2026-10-21, headless Chromium 1280×720, `__ws.drawCalls(30)`)

| View | Draw calls | Triangles | Geometries |
|---|---|---|---|
| Morning, player at (4, 2) | **515** | 12.3k | 270 |
| Afternoon crowd, player at (−20, 4) | **614** | 23.2k | 348 |

Budget: ≤ ~270 at the busiest street view.

Screens: `docs/screens/b0-morning.png`, `docs/screens/b0-afternoon.png`.

## Problems, mapped to the playbook

| # | Symptom | Cause | Playbook ref |
|---|---|---|---|
| P1 | People read as LEGO; the crowd looks like bowling pins | Box and cylinder primitives with flatShading | "Character looks like LEGO" |
| P2 | 515–614 draw calls | About 10 meshes per figure × 26 figures; 40 lamp meshes; 16-mesh tram; separate sign planes; every caster is drawn again in the shadow pass | Budgets |
| P3 | The tram hides the player completely | No collision with, or fade of, the tram | "UI/geometry covering the subject" |
| P4 | Heavy, opaque dark HUD bar; world labels float over dialogs | Styling; drei `Html` is not hidden while a panel is open | Taste; "3D overlays sit above modals" |
| P5 | Flat, unlit look ("CG", not "printed illustration"), and NaN risk once bloom is added | No post-processing; `flatShading` everywhere | Post stack; "Whole screen turns black" |
| P6 | Fonts come from Google | Not self-hosted | Stack: @fontsource |
| P7 | Shadows shimmer while walking | The shadow frustum follows the player without snapping to texels | "Shadows look doubled" |
| P8 | No fallback if WebGL fails | No error boundary and no `?webgl=0` | "`?shot=` blanked production" |

## Phase 1: make it feel like a miniature, not a toy (this round)

1. **Figures (P1, P2).** Replace the box people with a procedural *miniature figurine*. A lathe-turned gown or coat silhouette (period changshan / overcoat / police tunic), capsule limbs, a smooth-shaded head and the existing hat set, all merged into **one BufferGeometry with vertex colours** per outfit. Legs stay as two separate meshes so the walk cycle can swing them, so each figure costs 3 draw calls instead of about 10. Smooth shading only, no flatShading.
2. **Crowd and walkers (P2).** Draw the afternoon crowd as an `InstancedMesh` of the same merged figure, with per-instance colour and a small idle sway: 2–3 draw calls for 90 people instead of 180. Pavement walkers become instanced as well.
3. **Static world (P2).** Merge the lamps (posts + globes) into 2 instanced meshes, and the rails into 1 mesh. Signs remain separate (they have unique textures).
4. **Tram (P3).** Merge the tram into 2–3 meshes. Stop the tram when the player is on its track within 3 units ahead of it, and ring the bell. This is cheaper than fading, and it is diegetic.
5. **HUD (P4).** Make the top bar a translucent paper strip (backdrop blur, ink text) instead of an opaque black slab. Hide world labels (`Html`) while any panel is open.
6. **Remove `flatShading` (P5 prep).** Faceting comes from geometry instead (pre-faceted via `toNonIndexed()` + `computeVertexNormals()`) where it matters.

Acceptance (screenshot- and number-checkable):
- `drawCalls` ≤ 270 for both baseline views.
- Side-by-side screenshots: before and after at the same two poses, plus a close-up contact sheet of the 3 player figures and 3 NPCs.
- Tram never covers the player in a 20 s simulated walk along the track (assert that the tram stops ahead of the player).
- No world label is visible while a dialog, scenario or archive is open.
- `tsc` clean, build clean, no console errors.

## Phase 2: the printed-illustration look

- Post: `@react-three/postprocessing` with N8AO (half-res), neutral ToneMapping, Vignette and a faint Noise (paper grain). Bloom stays off unless it earns its place.
- `PerformanceMonitor` quality tiers (DPR, AO on/off, shadow map size). Pin high quality when `navigator.webdriver`; support `?quality=`.
- Self-hosted fonts via @fontsource, so the canvas sign textures render in the real typefaces.
- Snap the shadow frustum to texels (P7).
- Error boundary and `?webgl=0` falling back to the archive (Sources) view (P8). Add `?shot=louza|xu|hong` deep links (validated).

## Phase 3: landmarks (optional)

- Blender-scripted GLBs for Louza Station and the Sincere tower (meshopt-compressed, < 150 kB each), replacing the box buildings at the two story-critical places.
- Ambient sound (street, tram bell), off by default.

## Not touching

Story content (`src/content/*.json`), routes and the store shape.

## Open questions (with defaults)

- Figure style: **default = smooth "miniature figurine"** (procedural). The alternative is flat paper cut-outs (billboards, strongly archival, cheapest), or Blender MPFB2 humans (heaviest, uncanny risk). Show Jenny the Phase 1 result and offer the cut-out variant if it still feels toy-like.
- Palette: keep the archival sepia (the topic is serious). No pastel.
