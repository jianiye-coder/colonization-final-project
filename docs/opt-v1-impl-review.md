# Optimization pass v1, Phase 1: implementation review

Reviewer: independent implementation review of commit `dd258e4` against the corrected Phase 1 in `docs/opt-v1-review.md`, 2026-10-21.

How I checked it:
- Read the plan, the design review and `docs/opt-v1-notes.md`, the full diff of `src/game/*`, `src/lib/*`, `src/ui/Hud.tsx`, `src/styles.css`, `src/pages/Lineup.tsx` and `src/App.tsx`, and the playbook (SKILL.md, pitfalls, verification, taste).
- Re-measured live on the dev server (port 5183) in headless Chromium at 1280×720, with and without `?debug=nofx`.
- Ran `tsc` and a production build into a scratch `outDir`.
- Changed no source files.

My screenshots are in `/private/tmp/claude-501/-Users-yejiani-Desktop/1f766aca-e497-46ea-8b69-b55a89a331ff/scratchpad/review/`:
- `r-{M,A,G}-post.png` and `r-{A,M}-nofx.png`: the measurement poses.
- `a-front.png` and `a-gate.png`: 3× crops.
- `c2-in-crowd.png`: the puller inside the crowd.
- `tram-fade-north.png`: the tram faded in front of the player.
- `hud-1100x720.png`, `hud-760x900.png` and `hud-390x844.png`: the HUD at narrower widths.
- `lineup-3x.png`: the figure contact sheet.

## Score

**7 / 10** (baseline 4 / 10).

What changed for the better:
- People now read as people, and as small painted figurines rather than LEGO or bowling pins. At gameplay distance you can tell gowns from jackets. Hands, feet and straw hats all read. The light changshan lift the afternoon out of the brown mass.
- The afternoon is now a staged confrontation:
  - The police line sits in front of the gate, with red turbans and peaked caps, facing south.
  - The crowd faces the gate, packed densest there, with banners at the front and a few raised arms.
  - The Louza sign is on screen.
  - The tram is halted east of the crowd.
- Draw calls dropped from about 515–614 to about 114–135, and they are now reproducible.
- The HUD is a light paper strip, not a black slab.
- The rickshaw with a seated passenger in a bowler reads at a glance. It is the best single image of the game's theme so far.

What keeps the score at 7:
- The HUD breaks below about 780 px wide.
- The C2 cart clips through the crowd in the default afternoon frame.
- The triangle count went up 18×.
- The faded tram looks like a glass ghost box.
- The scene is about 10% darker than baseline.
- The confrontation is staged but static: nobody is doing anything to anybody yet.

## Verified claims

| Claim (notes) | My measurement | Agree? |
|---|---|---|
| Reproducible, no post: M 114/113/113, A 119/119/118, G 101/100/100 | `?debug=nofx`: M 114/114/114, A 119/119/119, G 101/101/101 | **Yes** |
| With post: M 115, A 119, G 100 | M **128**/128/128, A **135**/135/135, G **117**/117/117 (`callsBy` at A shows 9 post calls, and the transparent tram and player ring are drawn twice) | **No**: the numbers are about 15 low, probably taken before the composer mounted. Still within ≤ 270, so the item passes |
| 1 call per building body | `callsBy` A: buildings 10 main + 13 shadow | Yes |
| Shadow pass 53% at A (FAIL, close) | 63 / 119 = 53% (walkers 24, crowd 13, buildings 13, NPCs 7) | Yes, still FAIL |
| Flicker not measured | Also not measured: the camera follows the player, so there is no static region to diff. The texel-snap math is correct by inspection (light basis matches the shadow camera's `lookAt`) | n/a |
| Figurine spec: 1 : 6.25, shoulder:hip 1.33, depth 0.7, no `BoxGeometry` in figures | Matches `people.ts`. Grep: there is no `BoxGeometry` in figure code (the rickshaw uses boxes, which is fine). ≤ 2k triangles per figure is met just barely: about **1.9k per crowd agent** and about 2.5k per walker | Yes |
| Crowd: 90, minSpacing 0.552, facing 100%, frontRow 1.27, light 31% | `__ws.crowd()` gives exactly that | Yes |
| No lamp or tram inside the crowd | Lamps at x −32.7 and −23.4 north are gone; tram held at x = −6 | Yes |
| Tram 60 s × 3 scripts: overlap 0, > 20% occluded 0 | Re-ran `tramSim()`: 0/0/0 overlap, worst occlusion 0 | Yes, with a caveat: occlusion ignores any material with opacity < 0.6, so "north of tram" passes by construction once the fade runs. Visually the faded tram is a ghost box (`tram-fade-north.png`) |
| Spawn off the track (4, 6.2) | Confirmed after the identity switch | Yes |
| HUD 50 px | 50 px at 1280, 1100, 760 and 390 wide | Yes at ≥ 1100. **Regression below about 780 px**: see bug 1 |
| Louza sign inside the safe rect at A and G | `frameCheck('louza')`: pass at A and G | Yes, but the safe rect ignores `.hud__objective` and `.hud__skip`. At A the Sincere sign sits under the "Go straight to Louza Station" button |
| Sincere sign inside the safe rect at M | pass | Yes |
| 0 labels visible with a panel open | Computed `visibility` is `hidden` on all 4 labels with a dialogue open. The class is cleared after a hash change | Yes |
| Post with no black frames | No NaN or black frames seen in my roughly 40 screenshots. Palette is preserved: post vs nofx region means differ by ≤ 3/255 except the vignette corners (−10 to −18) and AO in the crowd (−6) | Yes |
| `tsc` and build clean, 0 console errors | `tsc` exit 0; build OK at 1.48 MB / 451 kB gzip. The console shows only the `THREE.Clock` deprecation warning | Yes |
| Harness not in production | Scratch build: 0 hits for `__ws`, `tramSim`, `callsBy`, `frameCheck`, `POSES` or `__nav`. The Lineup page is dead-code-eliminated | Yes |
| Rickshaw shafts end at the leaning puller's hands | Math: the hand after a 0.26 rad lean is at (±0.30, 0.911, 0.283) and the shaft end is at (±0.30, 0.91, 0.30), so **1.7 cm** apart at rest. While walking, the hip bob lifts the hands up to 3.5 cm off the shafts (the playbook target is ≤ 1.5 cm) | Mostly |
| The player is pushed out of crowd members | The puller's centre is pushed out (r 0.5), but a click-walk into the crowd still slides through it (spacing 0.55 is less than 2 × 0.5, and the pushes run one after another). **The cart is not collided at all**: see bug 2 | Partly |
| Rowe stands at the end of the line, not on the gate | Rowe is at (−22.2, −7.5), right of the arch. His full label (within 10 u) covers the right end of the police line, not the gate | Yes |

Behaviour checks:
- **Afternoon trigger (STATION r = 8).** It fires from the south (x −22.4, z 4), from the east through the crowd edge (x −17.4, z −1), and along the north pavement (x −18.1, z −7.4). The scenario opens in all three. The player can't be blocked out by the crowd.
- **Rowe in the afternoon.** You can't reach him before the scenario opens, because he is inside the trigger circle. This was also true at baseline. After Esc, you can walk the pavement gap to him, `nearest` becomes N2, and E opens his dialogue.
- **Identity switch mid-afternoon.** C2 → Switch identity → C3 lands in the morning as C3, at (4, 6.2), with the crowd unmounted, the `panel-open` class cleared, the tram resuming from −6, and no errors.
- **Labels.** The near label is the top element at its centre, and clicking it opens the dialogue. A far "dot" label does nothing when clicked (same as baseline).

## Bugs, ranked

**1. HUD overflows and hides navigation below about 780 px (regression).**
- Where: `src/styles.css` (`.hud__top { … height: 50px; white-space: nowrap }`; the ≤ 1100 px rule only hides `.hud__who span` and `.hud__home`; the old `flex-wrap` was removed).
- Repro: `$B viewport 760x900` on `#/street`. `.hud__top` has `scrollWidth` 781 against a width of 760, so COMPARE is clipped. At 390×844, People, Archive, Switch identity and Compare are all off-screen (`.hud__btns` starts at x 394). The objective box also overlaps "Go straight to Louza Station" (`hud-390x844.png`).
- Baseline wrapped, so every button stayed reachable.
- Fix:
  - At ≤ 900 px, collapse the four buttons into a single "Menu" button (a popover with the same 4 items), and hide `.hud__time`.
  - At ≤ 760 px, set `.hud__objective { top: auto; bottom: 0.75rem; max-width: calc(100vw - 2rem) }` so it clears the skip button.
  - Add `frameCheck` and an overflow assert at 375, 768 and 1280 widths to the harness.

**2. The C2 rickshaw cart clips through crowd members (and the tram, NPCs and façades).**
- Where: `src/game/Player.tsx:57-63`. Every push-out (tram AABB, NPCs, `AGENTS`) treats the player as a point plus radius. The cart in `rickshaw.ts` extends about 2.3 u behind the puller.
- Repro: pose A. In the default frame (`a-front.png`, right edge), a white-gown agent stands inside the cart hood. Click-walk to (−26, −3) for a worse case (`c2-in-crowd.png`). Rickshaw puller is the flagship identity.
- Fix:
  - When `character.id === 'C2'`, also push out two sample points along the cart axis. These are the player position minus the heading vector times 1.2 and times 2.0, each with r 0.45.
  - Apply the correction to the player, so the cart steers him.
  - In the afternoon, optionally skip crowd push-out for the puller and stop him at the crowd hull instead.

**3. Walkers and rickshaws walk through the police line and crowd after the afternoon starts.**
- Where: `src/game/Life.tsx:41-44`. The `lo = -14` clamp only teleports *west-bound* walkers (`x < lo`). East-bound walkers already west of −14 keep walking through x −35 to −17.
- The lanes put them inside the scene:
  - z −7.4 ± 0.3 is the police line (z −7.7).
  - z −6.2 is the crowd's front row.
  - The east-bound rickshaws use z = −3.7 (`i % 2 === 0` gives `v > 0`), which is the middle of the crowd.
- Repro: let the morning run for 10–30 s, then press "Skip to the afternoon" while standing at Louza. My scripted repro (`setPhase` after `step(T)`) was still running in the slow daemon when I wrote this; the logic is unambiguous from the code.
- Fix: in the frame the phase becomes `afternoon`, move every walker with `x < -14` to `50 - rand*10` (off-screen east). Or, cheaper, in `WalkerActor`: `if (afternoon && x < -14 && x > -40) x = 50`.

**4. The harness `pose()` can measure the wrong scene.**
- Where: `src/game/Harness.tsx:45-51`. `setPhase()` schedules a React commit, but `step()` renders synchronously in the same task. So the crowd mounts or unmounts *after* the measurement.
- Repro: from afternoon, `__ws.pose('M'); __ws.drawCalls(30)` in one eval returned 162 calls and 448k triangles (the afternoon scene). A run of A right after M returned 96 calls (the morning scene).
- This is probably also why the "with post" numbers in the notes are about 15 low.
- Fix: make `pose()` async. Use `flushSync(() => setPhase(p))` from `react-dom`, or `await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))` before `goto`. Have `drawCalls` return the phase it measured.

**5. The triangle count rose 18× (23k → 420k per frame at A).**
- Where: `src/game/Crowd.tsx:90-109` and `src/game/people.ts`.
- 96 crowd agents × about 1.9k triangles × 2 passes is about 370k. 16 walkers × about 2.5k is another 41k per pass.
- Counts: lathe at 16 segments, head sphere 16×12, hands 10×8, feet 10×6, and every slot (hands, beards, hats) casts shadows.
- This is fine on Jenny's desktop GPU, but a phone or iGPU risk, and it is invisible at 44 px.
- Fix:
  - Build a low-detail crowd set: lathe 10, head 10×8, hands 6×4, feet 6×4, capsules 3×6. That is about 500 triangles per agent.
  - Set `castShadow` only on the `gown`, `jacket`, `tunic` and `hat:straw` slots.
  - Target: ≤ 150k triangles per frame at A.

**6. Hero figures "hover" while walking: gown wearers float and hands leave the shafts.**
- Where: `src/game/Figure.tsx:36`. The bob `|sin| * 0.035` lifts the whole upper geometry. For gown wearers (no legs) that includes the feet, which leave the ground by up to 3.5 cm.
- Gown walkers (hat `fedora` maps to garment `gown`) glide with no leg motion and a periodic lift, which reads as hovering. The puller's hands also bob up to 3.5 cm off the fixed shafts.
- Fix:
  - For `!legs`, skip the bob. Sway the hem with ±0.04 rad roll and pitch instead, which matches the review's "sway the hem, or skip it".
  - For the rickshaw, bob the rickshaw group by the same offset, or set bob = 0 while pulling.

**7. The faded tram reads as a ghost/glass box.**
- Where: `src/game/Life.tsx:68-69, 115-119`. `transparent: true` is set permanently, the opacity fades to 0.3 with `depthWrite` off, and the full-strength shadow stays.
- Repro: `__ws.goto(-4, 0)` with `nav.tramX = -6` gives `tram-fade-north.png`.
- There are no sorting artifacts, but Jenny explicitly dislikes ghosting. The tram is also always drawn in the transparent queue, and twice with N8AO.
- Fix:
  - Use `alphaHash: true` (dithered, with depth writes, no sorting) on the *upper* material only, at opacity 0.4.
  - Keep `transparent: false`.
  - Leave the lower body opaque, so it reads as "the tram is here, you are behind it".

**8. Per-frame allocations in `useFrame`.**
- Where:
  - `src/game/Game.tsx:80`: `offset.clone().negate()` every frame.
  - `src/game/Life.tsx:113`: `target.clone()` every frame.
  - `src/game/Crowd.tsx:169-186`: a `put` closure plus a `[-1, 1]` array and closure per agent per frame, about 300 objects per frame.
- Fix:
  - Hoist a `negOffset` vector, updated on phase change.
  - Use `dir.subVectors(target, eye).normalize()`.
  - Use a plain `for` loop with a module-level `put`.

**9. Crowd geometries leak on every afternoon mount.**
- Where: `src/game/Crowd.tsx:124-126`. `bodyGeo('gown' | 'jacket' | 'tunic')` is built inside `useMemo` on each mount and passed through `args`, so R3F never disposes it.
- Repro: `info.memory.geometries` climbed 77 → 80 → 83 across repeated M→A poses.
- In real play this is about one mount per run, so it is minor.
- Fix: hoist the three body geometries to module level, like `headGeo`.

**10. `#/lineup?zoom=3` falls back to Landing.**
- Where: `src/App.tsx` (`readRoute` keeps the query, so the route is `/lineup?zoom=3`). `Lineup.tsx:12` reads `location.search`, not the hash.
- Repro: `#/lineup?zoom=3` renders the landing page. Only `?zoom=3#/lineup` works. This is dev-only, but the notes document the broken form.
- Fix: strip `?…` in `readRoute` and parse the hash query in `Lineup`.

**11. Small items.**
- **Shadow frustum corners.** The shadow frustum misses the top-right (A, G) and top-left (M) corners: 3–6 of 170 screen samples fall outside it. Shadows on the upper façades there would cut off abruptly. Extend `half` by about 4 toward the up-sun side, or shift the centre toward −z.
- **Tram brakes after a reset.** `tram.clearFor` starts at 0 (`Life.tsx:30, 57`), so after every reset or remount the tram brakes for 1 s for no reason. Start it at 1.
- **Far labels.** A far label is an 8 px dot that does nothing when clicked. Make it set `nav.target`, like clicking the figure does, and give it a hit area of at least 24 px.
- **Click target into the crowd.** Clicking Rowe in the afternoon sends the player to (−22.2, −5.9), which is inside the crowd.
- **Draft copy.** "Clang! The tram stops for you." is new user-facing copy and should be marked draft for Jenny.
- **Value.** The frame is about 10% darker than baseline: the mean is 113 vs 129 at A, and pavement 171 vs 189 at M. Jenny dislikes dark. Consider hemisphere +0.15, or Vignette darkness 0.2.

## Does it read as a staged confrontation, and as figurines?

**Figurines: yes.** At gameplay distance (`a-front.png`) they read as small painted miniatures: gowns, jackets, hands, feet, straw cones. They no longer read as LEGO, though the gown figures with their arms tight to the body still lean a little toward "bottle". The 3× contact sheet is clean.

**Confrontation: staged, but not yet tense.** The geometry of a stand-off is right: a line, a gate, a crowd facing it, and banners up front. But it is a tableau. Everybody stands still, the 6 police are small against 90 people, and the banners are blank. The player, once inside the crowd, loses their marker. It reads as "a crowd outside a station", not yet as "this is about to go wrong".

## Proposed next round (≤ 6 items)

1. **Responsive HUD (bug 1)**
   - Work: a Menu popover at ≤ 900 px, and move the objective at ≤ 760 px.
   - Accept: no `.hud__top` overflow at 375, 768, 1100 or 1280 wide; all 4 actions reachable; objective and skip button don't intersect.
2. **Cart collision and afternoon traffic (bugs 2 and 3)**
   - Work: cart sample points in the push-out; walkers west of −14 relocated when the afternoon starts.
   - Accept: a new `__ws.clipCheck()` reports, over a 20 s seeded run, 0 frames with a cart-to-agent distance < 0.35 and 0 walkers inside the crowd hull.
3. **Harness correctness (bug 4)**
   - Work: async `pose()`; `drawCalls` returns the phase it measured.
   - Accept: re-publish M, A and G with and without post, median of 3, in the notes.
4. **Perf trim (bug 5, and the 2b FAIL)**
   - Work: a low-detail crowd set, shadow only on body slots, and walker instancing (the review's Phase 2 item, with `frustumCulled = false` and no per-frame allocations).
   - Accept: ≤ 150k triangles per frame at A; shadow pass ≤ 50%; calls ≤ 120 with post.
5. **Motion hygiene (bugs 6, 7 and 8)**
   - Work: no bob for gown wearers; the rickshaw bobs with the puller; `alphaHash` tram upper; hoisted temporaries.
   - Accept: hand-to-shaft distance ≤ 1.5 cm in 8 phases; feet y = 0 ± 0.5 cm in 8 phases; a screenshot of the tram occlusion with no ghost box.
6. **Raise the tension (story)**
   - Work, all cheap and all within existing systems:
     - Move the police line 0.6 u closer and widen it to 8–10 constables.
     - Give 2 constables a raised baton or rifle (arm pose `raised` with a stick on the instanced hand).
     - Turn the front row square to the line (yaw jitter ±0.15).
     - Give the player a visible marker inside the crowd (a rust ring drawn with `depthTest: false`, or a label).
     - Ask Jenny about banner text (real 1925 slogans with an archive caption, versus blank).
   - Accept: `r-A` and `r-G` side by side with the current versions for Jenny.
