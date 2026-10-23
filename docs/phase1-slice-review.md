# Phase 1 slice review: Chen's body, clips and the first-person street (`7f8b5a4`)

Reviewer: independent implementation review, 23 Oct 2026. Everything below was checked live in headless Chrome for Testing (Metal ANGLE) against `http://localhost:5183/#/walk`, with three.js objects reached through a `__THREE_DEVTOOLS__` hook. Screenshots, metrics and scripts are in `/private/tmp/claude-501/-Users-yejiani-Desktop/1f766aca-e497-46ea-8b69-b55a89a331ff/scratchpad/review2/` (scripts are in `../pw/rv_*.mjs`).

## Verdict: 5 / 10, not ready to show as "real people"

The code side is in good shape. The controller is tidy. Speeds come out at exactly 1.4 and 2.6 m/s. Morphs are on all three face meshes, blinks and jaw work in real time, and head and eye gaze track within limits. The harness is absent from the prod build, and `tsc` is clean.

The character fails at gameplay distance, and it fails for measurable reasons:
- **He stands about 6 cm below the pavement**, and during Walk his soles dip another 3.9 cm. Only the toe caps and the white socks show.
- **His planted foot skates about 14 cm per step.** `WALK_SPEED` is about 0.24 m/s too fast for the stride the clip actually has.
- **The 学生装 reads as a black catsuit.** The cloth is offset only 7–20 mm from the skin, so the glutes, pecs and knock-knees all show, and the tunic has no hem.
- **The open mouth has no teeth or cavity.**
- **The head snaps about 30° in one frame** at the 7 m attend boundary.

Against the corrected Phase 1 step 2 acceptance, Chen also misses three items:
- "≤ 4 draw calls plus shadow": he has 17 primitives, which comes to about 50 calls.
- `RaiseFist`: missing.
- "one clip at full weight, with baked transitions": the code uses 0.3 s crossfades instead.

## Verified checks

| Check | Result | Evidence |
|---|---|---|
| Triangles ≤ 30k | ✅ 28,654 (body 14,968, tunic 5,354, trousers 2,492, eyes 2,040, shoes 1,600, cap 732, buttons 500, hair 408, lashes 368, brows 192) | `gltf-transform inspect` |
| GLB ≤ 2.5 MB | ✅ 0.91 MB (meshopt + webp). GPU textures ≈ 40 MB, of which the 2048² skin is 22 MB | inspect |
| Draw calls ≤ 4 + shadow | ❌ 17 primitives. The scene measures 99 calls with Chen and 49 without, so Chen costs **50** (color + shadow + AO). Shoes alone are 6 primitives because of duplicate `ShoeCloth/.001`, `Sole/.001` and `Sock/.001`; `Brass/.001` is also duplicated | `__walk.drawCalls()` with Chen hidden and shown |
| Morph targets on body + brows + lashes | ✅ `blink_L, blink_R, jaw, smile, brows_up, brows_down, mouth_down` on Human, eyebrow001 and eyelashes02. ⚠ They sit on the **full 8,182-vertex body**, not on the separate head primitive M2 asked for | live `morphTargetDictionary` |
| Clips Idle 4 s / Walk 1 s / Talk 3 s | ✅ durations 4 / 1 / 3 at 30 fps, 165 channels each. ❌ no `RaiseFist` | inspect |
| Skin influences | ✅ JOINTS_0/WEIGHTS_0 only (≤ 4), 55 bones. Shoes are 100% rigid per bone (foot / ball / calf), which gives a hard crease at the ball | inspect, chen.py `shoes()` |
| Materials | ⚠ All 17 are `doubleSided`, including Skin, Tunic and Trousers. Eyes, brows, lashes and hair are all `BLEND` (none are MASK), so `ChenActor.tsx:33` `alphaToCoverage` never runs | inspect, live material dump |
| Walk-cycle foot plant | ❌ Planted-foot drift is **13.7 cm per stance**, every stance. Slide speed is median 0.18 m/s and p90 0.63 m/s while walking at 1.12 m/s. The planted foot moves **forward** with him at a mean of +0.24 m/s, so the clip supports about 0.88 m/s | `walk-slide-v3.json`, `rv_walk3.mjs`, `rv_dir.mjs` (stepped inside a single `evaluate`, so no rAF frames sneak in) |
| Feet vs ground | ❌ Soles sit at y = 0. The pavement top is at **y = 0.06** (`World.tsx:80`) and the curb at 0.13. During Walk the soles reach **y = −0.039** (min-y range −0.039 … +0.017) | `g3-feet-zoom.png`, `walk-side-sheet.png` |
| Turning in place | ❌ He turns 180° at 137°/s on the Idle pose, at every pace end and whenever you circle him. Feet slide at median 0.35 m/s, peaking at 2 m/s | `walk-slide-v3.json` |
| Hands / arms vs tunic | ⚠ No hand-through-tunic clipping in the 8 Walk phases. The swing is tiny, about 12°. Sleeve cuffs have a **jagged, saw-tooth hem** (vertex-cut boundary). On the Talk gesture the forearm shows a lighter inner band at the sleeve opening (back faces through the open cuff) | `walk-side-sheet.png`, `g4-talk-gesture.png` |
| Shoe / sock / hem gaps | ⚠ No gap between the hem and the sock. The sock tube is **wider than the trouser hem** and reads as a grey cuff. The shoes are mostly under the pavement | `g3-feet-zoom.png` |
| Tunic poke-through in Walk/Talk | ✅ No skin poke-through (the body is culled). ❌ The silhouette is skin-tight: glute cleft, pec and nipple shading, and knock-knees all read through the cloth | `behind-0.png`, `g2-chen-2.4m.png` |
| Head turn toward camera | ✅ Neck twist peaks at **39.4°** (55° × 0.7), with no flip when approached from 130° behind or from the side. The body turns to face you within about 1.3 s. ❌ **One-frame snap of about 30°** when crossing 7 m (attend → pace: face yaw goes 225.9° → 192.3° in one frame), and the same snap in reverse when he notices you | `head-metrics.json`, `rv_snap.mjs` |
| Eyes tracking | ✅ Eye-to-camera error is 0° whenever the remainder is ≤ 25°. ⚠ Beyond 40° the eyes **snap** back to rest, a jump of up to 25° | `head-metrics.json` |
| Blinks | ✅ In real time: 2 blinks in 12 s, peak 0.98 (the spec is every 2–6 s). Under harness `step()` there are none: harness bug, see B8 | `rv_walk3.mjs` |
| Jaw while talking | ✅ Jaw morph runs 0 → 0.43 in real time. ❌ The open mouth shows a flat pink slab: no teeth, tongue or dark cavity, which reads as a doll | `talk-zoom-0-jaw0.43.png` |
| Speeds | ✅ 1.400 m/s walk and 2.600 m/s Shift, measured over 2 s | `rv_speed.mjs` |
| Pitch limit | ✅ ±1.3 rad (74.5°) | `FirstPerson.tsx:25` |
| Reduced motion means no bob | ✅ in code (`FirstPerson.tsx:8,75`). Not toggled live | — |
| Choices via keys | ✅ `2` → "ask" works. ⚠ Enter or Space on a *focused* choice button does nothing, because the global `preventDefault` swallows activation | `rv_misc.mjs` |
| Held E | ❌ One press plus 4 auto-repeats skips straight from line 1 to line 3, so the narration line about the bundle is never seen | `rv_misc.mjs` |
| Harness leak into prod | ✅ `vite build` to a scratch outDir: no `__walk`, `WalkHarness` or `setFrameloop("never")` in `dist` | grep |
| `tsc` | ✅ clean | `tsc --noEmit -p .` |
| Console | ⚠ `THREE.Clock` deprecation warning, plus a 404 for `/favicon.ico` (index.html has no icon) | console |
| Frame time (headless, M-series) | 8.3 ms/frame | rAF probe |

## Bugs, ranked

**B1 (high). Chen is sunk into the pavement.**
- Where: `src/walk/scene.ts:14,21` puts him at y = 0. `src/game/World.tsx:80` puts the pavement at y = 0.06. `blender/chen.py:707` puts the sole at z = 0.
- Repro: `__walk.goto(chen.x+3, chen.z-0.3); faceChen()`, then zoom on his feet. Only the toe caps show (`g3-feet-zoom.png`). The player's eye is also measured from 0, so Zhou is effectively 1.56 m tall.
- Fix: put actors and the camera on the walking surface. Either use `PAVE_Y = 0.06` for `chen.pos.y` and `fp.eye` while on the pavement (and 0 on the road), or drop the pavement plane to 0 and raise the road. Long term, raycast the ground height once per frame for actors.

**B2 (high). Walk clip feet sink, and the root moves faster than the stride.**
- Where: `blender/chen.py:870–885, 914` (`leg_phase` and `bob = 0.018·cos − 0.012`, legs aimed by angle with no ground constraint) and `src/walk/scene.ts:22` (`WALK_SPEED = 1.12`).
- Repro: `rv_walk3.mjs`. Soles dip to −3.9 cm, and the planted foot drifts 13.7 cm per step, moving forward at +0.24 m/s.
- Fix, as a quick win: set `WALK_SPEED ≈ 0.88` (or `actions.Walk.timeScale = 1.12/0.88`). The proper fix is to bake Walk with IK foot targets in Blender: feet locked to z = sole height and moving backward at exactly WALK_SPEED during stance, and the pelvis bob derived from leg length rather than keyed. Then re-measure drift; the playbook target is ≤ 1.5 cm.

**B3 (high). Head-look and eyes switch on and off with no blend, and attend has no hysteresis.**
- Where: `src/walk/ChenActor.tsx:71` (`dist < ATTEND_DIST`, no band), `:96–110` (look applied only `if attentive`), `:118` (eyes snap to rest past 40°).
- Repro: `rv_snap.mjs`. Stand 6.8 m away at about 70° off his facing, then step to 7.1 m: the head jumps about 30° in one frame.
- Fix:
  - Attend at < 7 m and release at > 8.5 m.
  - Keep a `lookW` that eases toward 0 or 1 (`lookW += (target − lookW)·min(1, dt·4)`) and use it as the slerp weight instead of the fixed 0.3/identity.
  - Ease the eye weight the same way instead of snapping at 1.6 × limit.

**B4 (high). He pivots on the spot with feet sliding.**
- Where: `src/walk/ChenActor.tsx:77–87`.
- Problem: at each pace end, and whenever you move around him while he is attending, he yaws at 2.4 rad/s while Idle plays. Feet slide at median 0.35 m/s and up to 2 m/s.
- Fix: bake `TurnL90` / `TurnR90` / `Turn180` clips with stepping feet and play them at full weight for large turns. Only allow continuous yaw below about 20°, and make his head and eyes take up the rest. As a minimum, cut `2.4` to about 1.2 rad/s and let the head lead.

**B5 (medium). Module state survives navigation, so Chen freezes in `talk`.**
- Where: `src/walk/scene.ts:13–18` with `WalkPage.tsx:48,54`.
- Repro: start the dialogue, go to `#/`, return to `#/walk`. `chen.state` stays `'talk'` forever (checked 3 s later), and he never paces again.
- Fix: reset `chen.state = 'pace'`, `chen.talking = false` and `nav.keys.clear()` in a mount effect in `WalkPage`. Optionally also reset `fp.pos`/`yaw` and the `ChenActor` refs.

**B6 (medium). Held E or Space skips lines.**
- Where: `src/walk/WalkPage.tsx:59–63`.
- Repro: hold E: line 1 jumps straight to line 3.
- Fix: `if (e.repeat) return` at the top of the handler. Also consider a short (~250 ms) minimum display time per line.

**B7 (medium). Draw calls: 17 primitives against a budget of 4, from duplicate materials.**
- Where: `blender/chen.py:723–725` creates new `pbr()` materials per shoe side. The cap has 3 materials and the brass buttons and badge are separate.
- Fix:
  - Create the shoe, sole and sock materials once.
  - Atlas the cloth materials (tunic, trousers, cap cloth, visor, shoes, socks, soles, brass) into one vertex-coloured or atlased material on a single "Clothes" primitive.
  - Merge brows and lashes into one alpha primitive.
  - Body (with head morphs) + eyes + clothes + hair/brows/lashes comes to 4, or about 8 with shadows.
  - Disable `castShadow` on eyes, lashes, brows, buttons and hair (`ChenActor.tsx:28`).
  - Run `gltf-transform dedup` + `join` in `scripts/compress-models.sh`.

**B8 (medium, harness). `step()` resets the R3F clock and lets real frames interleave.**
- Where: `src/walk/WalkPage.tsx:145–151`.
- Problem:
  - R3F 9's `setFrameloop()` zeroes `clock.elapsedTime` on every call, so each `step()` restarts time at 0. Blinks never fire under `step()`, the jaw oscillation and head-bob freeze, and `Tram`'s bell timer misbehaves.
  - `setFrameloop('always')` at the end also lets rAF frames run between scripted calls, so per-frame measurements across `evaluate` calls are contaminated. My first foot-slide numbers were wrong for this reason.
- Fix: keep `frameloop='never'` while the harness is driving (e.g. a `__walk.hold(true)`), keep a private `t` that accumulates across calls, and only restore `'always'` on `release()`.

**B9 (medium, looks). The clothing reads as a bodysuit.**
- Where: `blender/chen.py:672` (trouser offset 7–20 mm) and `tunic()` (offset and cut).
- Fix:
  - Give the tunic a straight hem at mid-hip, flared about 3 cm off the body below the waist, and a separate skirt ring.
  - Use about 25–35 mm offsets on the trousers below the knee and a straight-leg taper.
  - Smooth the glute and pec regions (`smooth_region`) after offset.
  - Weld or clean the cuff boundary loops into a straight ring.
  - Bring the sock radius under the hem radius.
  - A light cloth sim or `Corrective Smooth` bake per clip would do more for "real" than any shader.

**B10 (medium, looks). No mouth interior.**
- Where: `blender/chen.py` `build_human()` (no teeth or tongue proxy).
- Problem: the jaw at 0.43 exposes a flat pink slab.
- Fix: add MPFB `teeth` + `tongue` proxies (skinned to `head`/`jaw`), or at minimum a dark inner-mouth shell. Cap jaw at about 0.25 and vary it with `mouth_down`/`smile` so it reads as speech, not gaping (`ChenActor.tsx:133`).

**B11 (low). Per-frame allocation.**
- Where: `src/walk/ChenActor.tsx:104`, `new Quaternion()` every frame while attending.
- Fix: add `id: new Quaternion()` to `tmp`.

**B12 (low). One-frame-stale parent matrix.**
- Where: `src/walk/ChenActor.tsx:88–95`.
- Problem: `rig.scene.updateMatrixWorld(true)` uses `root.current.matrixWorld` from the previous frame, because `root` was moved but not updated. The head-look delta mixes this frame's yaw with last frame's head world quaternion. That is about 2° of error while turning.
- Fix: call `root.current.updateMatrixWorld(true)` instead.

**B13 (low). Head clamp is lerp-based.**
- Where: `src/walk/ChenActor.tsx:102`.
- Problem: `d.lerp(fwd, 1 − L/a)` on near-opposite vectors collapses toward forward (170° gives a 9° target) and flips sides through 180°.
- Fix: clamp by angle instead: `q.setFromUnitVectors(fwd, d); const a = 2·acos(q.w); if (a > L) q.slerp(id, 1 − L/a)`. Spread the turn about 25% spine_03, 30% neck_01 and 45% head, rather than all on the head bone, so it doesn't read as an owl on a stick.

**B14 (low). Focused choice buttons can't be activated by keyboard.**
- Where: `src/walk/WalkPage.tsx:63`.
- Problem: `preventDefault` on Enter and Space blocks activation of a focused button.
- Fix: skip the handler when `e.target` is a `button`.

**B15 (low). Pointer lock promise not caught.**
- Where: `FirstPerson.tsx:20`.
- Problem: in Chrome, `requestPointerLock()` rejects if called right after Esc, which produces an unhandled-rejection console error.
- Fix: add `?.catch?.(() => {})`.

**B16 (low). Prompt sits over his face.**
- Where: `src/styles.css:296`.
- Problem: the prompt at `top: calc(50% + 36px)` covers Chen's mouth and eyes at talk distance (`face-2m-zoom.png`).
- Fix: move it to the lower third.

**B17 (low). Dead code: `alphaToCoverage`.**
- Where: `ChenActor.tsx:33` never fires, because every alpha material exports as BLEND.
- Fix: export brows, lashes and hair as MASK (`alpha="clip"` path, which needs `blend_method='CLIP'` for the exporter) and use alpha-to-coverage with the composer's MSAA. That also fixes transparent sort ties between the four BLEND meshes that share one origin.

**B18 (low). Misc.**
- The tram "Clang!" toast goes nowhere: `Life.tsx:100`, and WalkPage renders no toasts.
- Lamp posts have no collision.
- `Ground` `onPointerDown` writes `nav.target` on every click in walk mode (`World.tsx:88`).
- No favicon.
- Skin and cloth are double-sided for no reason: about 2× fragment cost on the biggest meshes. Turn on backface culling in `pbr()` except for the cap visor and the collar.

## Real person or doll, at gameplay distance

At 5–8 m (`g1-chen-5m.png`, `s1-west.png`) he reads as a **black mannequin**. The silhouette is skin-tight, his arms hang dead straight with a tiny swing, the cap is oversized, and his feet are invisible because they are sunk. The face at 2 m (`face-2m-zoom.png`) is the best part: credible skin, eyes that track and blinks. But the collar shows a rectangular skin tab, and the open mouth (`talk-zoom-0-jaw0.43.png`) breaks it.

The motion problems hurt more than the shading: skating feet, the pivot turn and the snapping head. Fix B1–B4 and B9 and he will read far more human with the same mesh.

## The old street in first person: worst offenders

These are for the Blender rebuild (`street-sheet-half.png`).

1. **Street ends are a void** (`s5`, `s6`): beige ground to the fog, the rails running off into nothing, a lone flagpole and a teal strip for the Bund. You reach it in about 30 s of walking.
2. **Façades are single low-res canvas textures on boxes** (`s3`, `s7`). At 1 m they are a blur, with painted windows and no depth, sills or reveals. Shop fronts are flat brown rectangles.
3. **The tram is a two-tone box** with black planes for windows and no wheels or detail. In first person it fills the frame.
4. **No life:** no people, rickshaws, carts, litter, handbills or wires overhead. The road is a flat slab with hairline rails.
5. **Awning and cornice strips float as thin dark bars** (the `||||` slivers above the shop fronts in `talk-gameplay.png`), and signage sits flush and flat.

## Top 5 next steps

1. **Ground the feet (B1 + B2).** Put actors and the camera on the pavement height. Re-bake Walk with IK-planted feet, or as a stop-gap set `WALK_SPEED` to about 0.88. Add a CI-style check to the harness: max sole y < 0.5 cm below ground and planted drift ≤ 1.5 cm per step.
2. **Make attention smooth (B3 + B4 + B13).** Add hysteresis (7 / 8.5 m), an eased look weight and eye weight, and spread the look across the spine, neck and head. Bake turn-in-place clips so he steps around instead of spinning.
3. **Re-cut the clothes and add a mouth (B9 + B10).** Give the tunic a hem and flare, loosen the trousers, smooth the anatomy, clean the cuffs and fix the sock radius. Add teeth, tongue and a dark cavity. Then show Jenny a 4 m and 8 m pair for the "real people, not dolls" verdict before any more body work.
4. **Hit the Phase 1 budget and contract (B7).** Get Chen to 4 primitives, cast shadows from the body and clothes only, and morphs on a head primitive per M2. Add `RaiseFist`, and baked start/stop transitions to match "one clip at full weight". Run dedup + join in `compress-models.sh`.
5. **Harden the harness and the dialogue (B5, B6, B8, B14).** Make `step()` hold the frameloop and keep its own clock. Add `shot()` per the acceptance table (`__ws.look/walkTo/step/shot`). Ignore `e.repeat`, reset module state on mount, and allow keyboard activation of focused choices. Then do the street rebuild, starting with the two street ends and the façades nearest the pavement.
