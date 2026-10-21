# Optimization pass v1: design review

Reviewer: independent design/eng review of `docs/opt-v1-plan.md`, 2026-10-21. I read the plan, both baseline screenshots, `src/game/*`, `src/ui/Hud.tsx`, the HUD part of `src/styles.css`, and the web-3d-project playbook. I also measured draw calls on the running dev server (port 5183, 1280×720) by wrapping `gl.renderBufferDirect` and attributing every call to a scene part and a pass (main or shadow). I changed no source files.

## Verdict

Right instincts, wrong diagnosis: as written, Phase 1 misses its own 270-call target in the afternoon (about 290 projected). It never touches the one problem Jenny named first, which is that the scene feels like a museum and not a conflict. Fix the budget math, stage the confrontation, and fix framing in this round.

---

## Measured baseline (per frame, main + shadow pass)

Afternoon, player at (−20, 4). Total 578 (the harness reported 592, 607 and 614 on three runs, so the number is not reproducible; see Must-fix 2).

| Part | Main | Shadow | Total | Note |
|---|---|---|---|---|
| Walkers (12) + rickshaw walkers (4) | 32 | 126 | **158** | most of it is off-screen walkers in the shadow pass |
| Building bodies (6-material boxes) | 54 | 90 | **144** | **not in the plan.** A box with a material array is drawn once per group, so each building costs 6 calls in each pass |
| Police line (6 `Figure`s) + 7 banners | 59 | 45 | 104 | the "crowd" cost is really this |
| Cornices, awnings, signs, towers | 13 | 26 | 39 | signs cast shadows onto the wall they hang on |
| Lamps | 17 | 19 | 36 | |
| NPCs (3) + stall | 8 | 26 | 34 | |
| Player (puller + cart) | 15 | 14 | 29 | |
| Tram | 16 | 3 | 19 | |
| Ground, rails, kiosk | 11 | 2 | 13 | |
| **Crowd of 90 (already instanced)** | 2 | 2 | **4** | |
| **Sum** | 225 | 353 | 578 | **the shadow pass is 61%** |

Morning, player at (4, 2): 488 in total (194 main, 294 shadow). Buildings 184, walkers 172.

Two consequences:
- **The crowd is already an `InstancedMesh`.** Plan item 2 ("2–3 draw calls for 90 people instead of 180") saves nothing. The 90 people cost 4 calls today.
- **Projection of the plan as written, afternoon:** buildings and parts 183 (untouched), police line as 3-call figures 36, banners 14, instanced walkers about 8, NPCs about 20, player 9, tram 5, lamps 3, ground 6, crowd about 6, kiosk 2. That is **about 290, which fails ≤ 270.** The morning view passes (about 235) only because there is no police line.

---

## Must-fix

**1. Re-base the draw-call plan on the real offenders (buildings, and the shadow pass).**
Why: the 6-group boxes cost 144 calls, the shadow pass is 61% of everything, and the plan's crowd item is a no-op. Without these fixes the afternoon acceptance fails.
Change:
- (a) Draw each building body in **1 call**: one material, with the non-front faces UV-mapped to a plain wall-colour strip baked into the façade canvas. A fallback is 2 groups (front, then the rest). Drop the bottom face. This alone takes 144 calls down to about 24.
- (b) **Tighten the shadow camera** to the view footprint. Today it is ±34 × ±30 with far 90, which is much larger than the roughly 40 × 25 of ground on screen. Start at about ±24 × ±18, then extend toward the up-sun side so long afternoon shadows still land on screen. Measure the result.
- (c) `castShadow={false}` on signs, banners, lamp globes, tram windows and the trolley pole.
- (d) Render the police line through the same instanced system as the crowd (it is static), not as 6 `Figure`s.

With (a) to (d) the afternoon lands at about 170–200 with no walker instancing at all.

**2. Make the measurement reproducible and itemised.**
Why: walkers, crowd and banners use `Math.random()` and the tram position depends on elapsed time, so the same pose gave 592, 607 and 614. A before/after delta smaller than ±20 means nothing.
Change: add a seeded PRNG (mulberry32) for every random layout. Add a dev-only `__ws.reset(seed)` that also resets the tram's x and the clock. Add `__ws.callsBy()`, which wraps `gl.renderBufferDirect` and returns per-part, per-pass counts like the table above. Acceptance takes the median of 3 runs.

**3. Instanced colour times vertex colour will tint faces and hats.**
Why: with `vertexColors: true` plus `instanceColor`, three multiplies the two. A merged "one geometry per outfit" figure with a per-instance coat colour therefore paints the face, hands and hat in coat colour.
Change: split the instanced crowd by colour slot, not by outfit: one `InstancedMesh` each for gown, short jacket (trousers baked in as a 0.45 grey multiplier), skin (head and hands), and one per hat kind. Vertex colours carry only **greyscale** detail (collar, cuffs, belt, hem shadow at 0.6–0.9); `instanceColor` supplies the hue. That is about 6–8 instanced meshes, or 12–16 calls, for 90 people plus the police line.
Also set colours before the first render. If `instanceColor` appears after the program compiles, set `material.needsUpdate = true`.

**4. Give the figurine a silhouette spec, or it will read as a chess pawn instead of LEGO.**
Why: at the game camera (about 33 units away, fov 34, about 49° down), a 1.9-unit person is about **44 CSS px tall and 18 px wide**, with a head about 14 px across. Only silhouette and value read at that size.
- A lathe body is rotationally symmetric. From 49° above, its top view is a circle, which is a pawn.
- Today the head is a 0.4 sphere on a 1.9 body (1 : 4.8, chibi/toy proportions). The figure has no neck, square shoulders, equal-width box legs with no feet, and a ±0.6 rad leg swing that reads as scissors.

Change: write these numbers into the plan and check them.
- Total height 1.70–1.80 without hat. Head height 0.27–0.29 (a sphere scaled about 0.20 × 0.24 × 0.21), so head-to-body is **1 : 6–6.5**.
- **Visible neck:** a gap of 0.05–0.07 at diameter 0.10.
- Sloped shoulders, about 0.48 wide, with the outer edge about 0.05 lower. Hips about 0.36, so **shoulder-to-hip ≥ 1.25**.
- **Flatten the body front-to-back to 0.65–0.75** so it is an ellipse from above.
- Arms are capsules about 0.09 across and 0.62 long, angled 5–8° off the body with a visible gap, ending in **skin-coloured hands**. Those two light dots at hip height are the strongest "person" cue at 44 px.
- Feet are small dark ellipsoids about 0.10 × 0.06 × 0.20 pointing forward, so heading reads.
- Leg swing ±0.35 rad.

Per identity:
- **C1 merchant:** knee-length coat with a slight flare, bowler.
- **C2 puller:** hip-length jacket, trousers rolled to mid-calf (bare calves), wide straw cone. **Lean forward 12–18° with arms forward to the shaft ends** while pulling.
- **C3 constable:** belted tunic (a dark belt line), puttees (a lighter band on the lower leg), red turban with a peaked front, beard as a darker lower head.
- **Gown wearers** (Mr. Chen, students): **no leg meshes.** Legs swinging inside an ankle-length changshan will clip. Sway the hem, or skip it.

Smooth shading only, with at least 12 radial segments. Faceting at this size reads as "low-poly game", which is part of the toy feel.

The plan's contact sheet is a close-up. Judge at **gameplay distance** too: 1:1 crops at 1280×720 and DPR 2, plus a 3× close-up. Jenny sees the 44 px version.

**5. Stage the confrontation. This is Jenny's actual problem ("story-driven, conflict-filled, not a museum").**
Why: the afternoon screenshot is the dramatic peak, and it is the weakest image in the game:
- 90 identical pins sit in a random half-disc. Nobody faces anything.
- About 4 units of empty pavement separate the crowd from the police line.
- A lamp post stands inside the crowd.
- Sergeant Rowe's label sits on top of the gate.
- The banners are blank.
- The tram runs on z = 1.7 straight through the crowd's area (x −35 to −17, crowd z up to about 2.9).

Phase 1 already rewrites the crowd, so staging it costs almost nothing extra.
Change:
- Lay the crowd out with a Poisson disc (minimum spacing 0.55), densest at the gate and thinning outward. **The front row stands 1.2–1.8 units from the police line.**
- At least 80% of people face within ±45° of the gate, with per-instance yaw, lean and height jitter.
- About 10% have raised-arm poses (a separate instanced arm mesh).
- Banners go to the front.
- About 30% of the crowd wear light gowns (#d8d0bc, #b9c0c4). The students' white and grey changshan breaks the "wall of brown pins" and lifts the scene out of grey/dark, which Jenny dislikes.
- The police line faces the crowd.
- Remove any lamp within the crowd zone.
- In the afternoon, **the tram is halted east of the crowd** (historically, trams on Nanking Road were stopped by it).
- Banner text is a copy/fact question for Jenny (real 1925 slogans versus blank). Don't invent; leave them blank this round and ask.

**6. Framing: the Louza Police Station sign is off-screen at the story moment.**
Why: at (−20, 4) the top of the frame meets the north façade at about y = 8.7, and the 68 px HUD bar hides everything above about y = 6.2. The station sign spans y 7.3–8.5, so the player walking to the scenario never sees what the building is. In the morning the Sincere sign (y 12.6) is entirely out of frame.

Meanwhile the south cut-sections fill the bottom 10–20% of the frame with the **biggest type on screen**: "THE WING…" at roughly 1-unit cap height, cropped, louder than the protest. A translucent HUD alone doesn't fix this.

Change:
- Set `LOOK_AHEAD` to about 7–7.5. That raises the top of frame to about y 10 at the façade and pushes most of the south block out of the bottom.
- Make the HUD top bar a single line, **≤ 52 px**.
- Optionally drop the station sign to about y 5.8, over the door.
- Shrink the cut-section plaque to cap height ≤ 0.4, set on the street-side edge, and darken or hatch the section roof so it stops being the brightest flat area on screen.
- Add a `frameCheck()`: the projected sign rect must sit inside the safe rect (viewport minus the DOM-measured HUD rects).

**7. The tram rule doesn't prove "never covers the player".**
Why:
- "On its track within 3 units ahead" is measured from the centre, but the tram is 8 long, so the front bumper is already 4 units ahead of x.
- An instant stop at 3.2 u/s pops.
- It doesn't cover a player walking into its side, or **standing just north of it**. At a 49° view a 2.8-tall tram hides about 2.5 units of ground behind its north face.
- **The player spawns at (4, 2), on the tram's own track.** The morning screenshot shows the player's ring under the tram.
- "Ring the bell" needs audio, which doesn't exist (Phase 3, off by default).

Change:
- Use a swept-box test from the front bumper: |Δz| < 1.05 + 0.4 player radius, and Δx from 0 to 3.5. Ease to a stop over ≥ 0.6 s, and resume 1 s after the box is clear.
- Push the player out of the tram's AABB, the same way NPC collision works.
- Fade the cream upper body and roof (opacity about 0.35, `depthWrite: false`) while the camera-to-player segment intersects the tram's AABB.
- Spawn the player on the south pavement, about (4, 6.2). Keep (4, 2) as the measurement pose.
- Give the bell a visual cue now (for example, the trolley pole sparks or a small "clang" toast) and real sound in Phase 3.
- Acceptance is a raycast occlusion test, not "the tram stopped". See the corrected Phase 1.

---

## Should-fix

- **Move shadow texel-snapping (P7) into Phase 1.** Tightening the frustum (Must-fix 1b) makes shimmer easier to see, smooth figures show it more, and Jenny explicitly dislikes flicker. It is about 10 lines. Add `shadow-normalBias` of 0.02–0.03 (about one texel), because smooth low-poly lathe surfaces get terminator acne at bias −0.0004 alone.
- **Move a minimal post stack (N8AO half-res, ToneMapping, Vignette) to the end of Phase 1.**
  - Contact darkening is the single biggest "diorama miniature" cue. Jenny's "does it still look like LEGO?" verdict will be confounded by today's flat lighting, and the plan makes that verdict the decision gate for the figure style.
  - Removing `flatShading` (the NaN precondition) happens in this round anyway.
  - Caveat: R3F applies ACES tone mapping on the renderer by default. Once `EffectComposer` renders to targets, that is bypassed, so the `ToneMapping` effect must reproduce it or the whole sepia palette shifts. "Neutral" tone mapping is a palette change that needs before/after screenshots.
  - Keep `PerformanceMonitor` tiers in Phase 2, so headless runs don't flip-flop between quality tiers. Support `?debug=nofx`.
- **Move pavement-walker instancing to Phase 2.** It isn't needed for the budget once Must-fix 1 lands, and it is where the animation risk lives:
  - Per-instance leg matrices must be composed on the CPU each frame (root × hip × Rx(swing) × offset, with `DynamicDrawUsage` and no allocations).
  - Walkers wrap from ±50, so the `InstancedMesh` bounding sphere goes stale and the whole batch culls or pops. Recompute it every frame or set `frustumCulled = false`.

  Keep walkers as hero-style `Figure`s at 3 calls each for now.
- **Hero figures as one rigid-skinned `SkinnedMesh`** (merge the parts, skinIndex per part, 5 bones: torso, legs, arms). That is 1 call per figure per pass, and the arms can swing opposite the legs. Arm swing is a big "alive" cue that the merged-body plan loses. Use the 3-mesh fallback if time is short.
- **Share one geometry and one material per part across all figures** at module level. Today each `Figure` creates about 8 new geometries, hence 270–348 live geometries.
- **The rickshaw doesn't read.** Today it is a dark slab plus two wire rings, and the shafts end inside the puller's torso.
  - Make the hood a half-cylinder pram shell, the most iconic shape. Add a footboard and a hub plus 2 crossed spokes per wheel.
  - Tilt the cart back about 8°, with the shafts rising to the puller's hands at hip height.
  - Seat a passenger (a merchant in a bowler) in 2 of the 4 traffic rickshaws. The class relation is the game's theme, and an occupied rickshaw reads instantly. Merge the cart into 1 mesh.
- **Lamps dominate the foreground.** The near-camera posts are the strongest black diagonals in both frames.
  - Lift their value (for example a mid bronze-green at about 35% value, not #2a2622).
  - Halve the south-side count, since it is nearest the camera and most foreshortened.
  - Turn off `castShadow` on the posts, whose long afternoon stripes add more noise.
  - Keep the merge.
- **World labels:**
  - Hide them by toggling a class on `.app--street` (for example `.has-panel .wlabel { visibility: hidden }`). Don't unmount `Html`.
  - Show the name only within about 10 units or on hover, and a dot otherwise.
  - Offset or hide Rowe's label in the afternoon so it never covers the gate.
  - Note: the labels sit at z-index ≤ 5, under `.hud` (10). Confirm with a screenshot what "floats over dialogs" actually means here before building a fix for the wrong thing.
- **HUD strip:**
  - `backdrop-filter` over a WebGL canvas re-blurs every frame. It is fine for a 52 px strip, but test it in Safari, and fall back to 0.9-alpha paper with no blur.
  - Ink text over busy façades needs ≥ 4.5 : 1 contrast. Measure it.
  - The pulsing rust "Go straight to Louza Station" button should stop pulsing once the player is within 15 units.
- **Push the player out of crowd instances** (90 distance checks), so walking into the crowd doesn't clip through bodies before the scenario triggers.
- Merge cornices and awnings into one vertex-coloured static mesh (−20 calls). The sign atlas can wait for Phase 2.
- Item 6 (pre-faceting with `toNonIndexed()`) is unnecessary for boxes, whose normals are already per-face. Just delete the `flatShading` props, and give the 6-segment cylinders (lamps, tower) 10–12 segments so smooth normals don't look blobby.
- Phase 2 fonts: canvas textures must be drawn after `document.fonts.load(...)` resolves, or the signs bake in the fallback face.

---

## Corrected Phase 1 (one round, in this order)

1. **Harness.**
   - Work: seeded layouts, `__ws.reset(seed)`, `__ws.callsBy()`, `frameCheck()` and `occlusionCheck()`. Fixed poses: M = morning (4, 2); A = afternoon (−20, 4); G = afternoon near the gate, (−28, 4.5).
   - Accept: 3 runs at the same seed agree within ±2 calls.
2. **Buildings and shadows.**
   - Work: 1 call per building body; merged cornices and awnings; signs, banners, globes, windows and pole non-casting; tightened shadow camera with texel snap and normalBias.
   - Accept: shadow pass ≤ 50% of calls at A; flicker diff (static regions, 30 frames while walking) ≤ half the baseline.
3. **Hero figurine.**
   - Work: the Must-fix 4 spec; shared geometry; ≤ 3 calls per figure (or 1 skinned); no `BoxGeometry` in figure code (grep).
   - Accept: head : height 1 : 6–6.5, shoulder : hip ≥ 1.25, depth : width ≤ 0.75, ≤ 2k triangles per figure.
   - Evidence: a contact sheet of C1, C2 (pulling), C3, Old Xu, Rowe and Chen at 1:1 gameplay distance and at 3×.
4. **Crowd and police line.**
   - Work: part-split instancing with greyscale vertex detail; staged per Must-fix 5; tram halted east of the crowd in the afternoon.
   - Accept: minimum spacing ≥ 0.55; ≥ 80% face the gate within ±45°; front row 1.2–1.8 from the police line; no lamp or tram inside the crowd hull; ≥ 25% light garments.
5. **Tram.**
   - Work: merged to ≤ 3 meshes; swept-box easing stop; push-out; occlusion fade; player spawns off the track.
   - Accept: in a seeded 60 s simulation covering three scripts (standing on the track, crossing in front, standing behind on the north side), tram/player AABB overlap is 0 frames. The player's occluded fraction (5 raycasts along the body from the camera) is ≤ 20% in every frame.
6. **Framing, HUD and labels.**
   - Work: `LOOK_AHEAD` about 7.5; a one-line paper HUD strip; smaller cut-section plaque; lamps de-emphasised; labels proximity-only and hidden under panels.
   - Accept:
     - `.hud__top` height ≤ 52 px at 1280×720, with text contrast ≥ 4.5 : 1.
     - At A and G the Louza sign rect sits fully inside the safe rect.
     - At M the south block takes ≤ 12% of frame height.
     - With any panel open, 0 `.wlabel` elements are visible (computed style).
     - At A, no label intersects the gate rect.
7. **Minimal post** (last; do it before showing Jenny).
   - Work: N8AO half-res, ToneMapping (matching the current ACES look unless Jenny picks otherwise), Vignette; `?debug=nofx` to disable.
   - Accept: no NaN/black frames in a 20 s walk across all poses; before/after screenshots at M, A and G.
8. **Budget and hygiene.**
   - Accept: `drawCalls` ≤ 240 at M, A and G without post and ≤ 270 with post (median of 3, seeded); `tsc` and build clean; 0 console errors.
   - Evidence: in `docs/screens/opt-v1/`, with a PASS/FAIL table in `docs/opt-v1-notes.md`.

Deferred to Phase 2: walker instancing, sign atlas, bell audio, PerformanceMonitor tiers, fonts, error boundary and `?webgl=0`, `?shot=`.

Open question for Jenny (default in brackets): banner text, real 1925 slogans rendered as Chinese brush characters with an archive caption, versus blank [blank this round].
