# Optimization pass v1: Phase 1 notes

This round implements the reviewer's *Corrected Phase 1* (`docs/opt-v1-review.md`).

All measurements were taken in headless Chromium at 1280×720 using the dev harness (`window.__ws`), with fixed poses:
- M = morning, (4, 2)
- A = afternoon, (−20, 4)
- G = afternoon at the gate, (−28, 4.5)

Each pose resets the seeded world first.

## Results

| # | Item | Evidence | Result |
|---|---|---|---|
| 1 | Reproducible measurements | 3 runs per pose: M 114/113/113, A 119/119/118, G 101/100/100 (no post) | **PASS** (±1) |
| 2a | 1 call per building body (banded UV) | `callsBy` at A: buildings 10 main + 13 shadow, down from 144 | **PASS** |
| 2b | Shadow pass ≤ 50% at A | shadow ≈ 63/119 = 53% | **FAIL (close)**: most of it is the walkers' shadows (24) |
| 2c | Signs, banners, lamps don't cast shadows; tight shadow frustum with texel snap and normalBias | code: `Game.tsx` Lights, `World.tsx` | done |
| 2d | Flicker diff ≤ ½ baseline | not measured: walkers and the tram move in every frame, and there is no static-region mask yet | **NOT MEASURED** |
| 3 | Figurine spec: head 0.28 / 1.75 = 1:6.25; shoulder:hip 0.48:0.36 = 1.33; depth 0.70; no `BoxGeometry` (grep = 0) | `game/people.ts`; `figures-3x.png`, `figures-1x-gameplay.png` | **PASS** |
| 3 | ≤ 3 calls per hero figure (upper + 2 legs; gown wearers have no legs) | `Figure.tsx` | **PASS** (not skinned; arms don't swing) |
| 4 | Crowd staging | `__ws.crowd()` → count 90, minSpacing 0.552, facing 100%, frontRow 1.27, light garments 31% | **PASS** |
| 4 | No lamp or tram inside the crowd | lamps at x −32.7 and −23.4 (north) removed; afternoon tram halted at x = −6 | **PASS** |
| 5 | Tram: 60 s, 3 scripts (on track / crossing / north of tram) | overlap frames 0/0/0; samples > 20% occluded 0/0/0 | **PASS** |
| 5 | Spawn off the track | spawn (4, 6.2) | **PASS** |
| 6 | HUD ≤ 52 px, contrast ≥ 4.5:1 | 50 px; contrast ≥ 11.8:1 over the darkest façade (computed, 0.88 paper alpha) | **PASS** |
| 6 | Louza sign inside the safe rect at A and G; Sincere sign at M | `frameCheck`: pass at A, G and M | **PASS** |
| 6 | South block ≤ 12% of frame height at M | about 4% (`M-morning-nofx.png`) | **PASS** |
| 6 | 0 labels visible with a panel open | computed `visibility` = hidden × 3 | **PASS** |
| 7 | Minimal post: N8AO half-res + ACES ToneMapping + Vignette; `?debug=nofx` | `A-afternoon-post.png`, `G-gate-post.png` | done (no black frames seen; no NaN-specific test) |
| 8 | Calls ≤ 240 without post, ≤ 270 with post | without: 113 / 119 / 100. With: 115 / 119 / 100 | **PASS** |
| 8 | `tsc` and `vite build` clean; 0 console errors on a fresh load | errors since load: 0, with and without post | **PASS** |

Baseline for comparison: 515 (M) and 614 (A) calls (`b0-*.png`).

## Also done (from should-fix)

- Rickshaw: pram hood, spoked wheels, footboard, tilted seat, and shafts that end at the leaning puller's hands. 2 of the 4 traffic rickshaws carry a seated passenger in a bowler.
- Lamps: lifted to bronze-green, the south row halved, no shadows.
- World labels: rendered through a stable portal, which fixed 28 "unmount a root" errors. They show a dot beyond 10 units and are hidden under any panel through a root class. In the afternoon Rowe stands at the end of the police line, so he no longer sits on the gate.
- The "Go straight to Louza" button stops pulsing within 15 units of the station.
- The player is pushed out of crowd members and of the tram's bounding box.
- One shared geometry and material per part across all figures.

## Open, for Jenny

- **Banner text:** real 1925 slogans (rendered in English, with an archive caption), or leave them blank? Default: blank.
- **Figure style check:** look at `figures-3x.png` and `A-afternoon-post.png`. If it still reads as toys, the alternative is flat paper cut-outs.
- **Real-GPU feel:** run `npm run dev` and walk around. `?debug=nofx` turns off the post-processing for comparison.

## Deferred to Phase 2

Walker instancing (it would fix 2b), a sign atlas, bell audio, PerformanceMonitor tiers, self-hosted fonts (load before baking canvas signs), an error boundary with `?webgl=0`, `?shot=`, and a skinned hero figure with arm swing.
