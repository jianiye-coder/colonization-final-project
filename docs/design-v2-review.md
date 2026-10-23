# Design v2 review

Reviewer: independent design reviewer, 2026-10-23.

Inputs:
- `docs/design-v2.md` and `docs/research/architecture-1925.md`.
- The refs: both 30 May 1925 photos, `p28`, `p19` and the shikumen lane.
- The web-3d playbook: SKILL, pitfalls, blender-pipeline, verification, taste.
- Leafboat `rower_mpfb.py` and `rower-notes.md`.
- `src/` and `src/content/*.json`.
- **The existing people spike:** `blender/people_spike.py`, `docs/screens/v2/spike-*.png` and `public/models/chen_liang_spike.glb`.

## Verdict

The direction is right, but the plan can't be built as written. Phase 1 bundles three hard, unproven problems:
- a believable face at 1.2 m;
- a photo-faithful street;
- a live crowd beat with a two-person arrest.

The story is still menus at its decision points. It also contains:
- one implausible historical rescue (Lyle "vouching");
- one cruelty option ("teach him a lesson");
- a first-person shooter moment that needs to be redesigned.

The fix is to resequence around a face gate and a checkable photo-match.

---

## Must-fix

### M1. Gate everything on a three.js face test, because the current spike would fail Jenny's "not real people" test

**Evidence.** `spike-face-compare.png`, rendered in EEVEE, which is kinder than three.js. It shows:

- **Eyes:** a visible "pasted-on" look. There is no eye-occlusion shadow under the upper lid, no wet line, and the irises are small and reddish-brown.
- **Skin:** a UV/colour seam running across the neck and collarbone, and pale, flat, sallow skin (`young_lightskinned_male_diffuse3`).
- **Hair:** `short02` reads as a helmet, and `short04` gives a slicked, receding hairline.
- **Budget:** the GLB is already **1.5 MB with no clothes, clips or morphs**, against a 2 MB budget.

Leafboat never solved a face at close range either. The rower notes say: "Face up close: MakeHuman realism plus flat vertex colour … mostly seen from behind or under the hat, so this was left." It took four versions to get the hands right.

**Change.** Before any street work, build a **face spike in the real renderer** (R3F, the same tone mapping and post) under the planned street lighting. Show 3 variants side by side at 1.2 m and at 4 m, and get Jenny's verdict. Each variant must have all of the following:

1. **Eyes.** An eye-occlusion card or vertex-AO ring at the lid line, a cornea specular from a real environment map (PMREM, a CC0 overcast street HDRI), iris colour about `#2a1a10` and about 10–15% larger, and a tear-line strip.
2. **Gaze and blink.** Eyes that *look at the player*: eye bones, or eye meshes as separate nodes rotated at runtime, clamped to ±30°, with small saccades. Blink every 2–6 s at random. A fixed stare is the biggest cue for uncanny at 1.2 m.
3. **Skin shading.** A wrap-diffuse term with a slight red shift at the terminator, added via `onBeforeCompile`. Roughness 0.5–0.6, a tiling micro-normal at 256², and a warmer, more saturated base for a Jiangnan student who is outdoors. Fix the neck seam by colour-matching the seam or painting over it.
4. **Hair.** A hand-built cap with a painted texture and a ring of hairline cards. Use `alphaToCoverage` with the composer's MSAA so the cards don't shimmer.
5. **Hats.** A student cap or felt hat as an option. They are accurate for the period and hide hair problems.

**Fallback.** If Jenny says "still dolls", fall back to the playbook's "animated film, not photoreal" default before modelling ten heroes.

### M2. Face morphs and the polygon budget conflict in the pipeline; decide how to resolve it now

**The conflict:**
- Blender's Decimate can't be applied to a mesh that has shape keys.
- The spike bakes and removes all shape keys.
- MPFB expressions are mainly bone and pose based, not ready-made morphs.

**Change:**
1. Keep the **head at base-mesh resolution, with no decimation**.
2. Delete the body under the clothes, as Leafboat did. Only the parts that remain visible get decimated.
3. Check whether MPFB 2 ships shape-key visemes or face units in this version. If it does, use them. If not, pose the default rig's face bones, save each pose as a shape key, and transfer them onto the game-engine-rigged head.
4. Put the morphs on a **separate head primitive** (one extra draw call) so the targets only cover head vertices. Run `gltf-transform sparse`.
5. Set texture sizes: skin 1024² WebP or KTX2, hair 512², cloth weave 256².

Set the budget as **≤ 2.5 MB per hero including clips**. Load heroes per life, not all 10 at first load: 10 × 2 MB already exceeds the 15 MB first-load cap.

### M3. Don't make the long gown (长衫) walk in Phase 1

A skinned long skirt that is cloth-simmed in a static pose tears or stretches between the legs in `Walk` and `Run`. This is the classic dress-skinning problem. The research already allows the alternative: "Or a black **学生装**", a stand-collar tunic with a peaked cap.

**Change:**
- **Phase 1:** Chen Liang wears the 学生装. Trousers follow the legs, and the peaked cap solves the hair problem.
- **Long gowns** go only to characters who mostly stand (Mr. Chen, shop assistants), until a skirt test passes. That test must show:
  - an 8-phase contact sheet of the walk with no leg poke-through and no visible stretching;
  - the skirt weights averaged between the thighs and the pelvis, or 2–4 skirt bones driven by the legs and baked in Blender.

### M4. First-person body: use an arms-only rig, not the hero mesh with the head hidden, and drop the "separate layer"

**Why.**
- Rendering the hands in a second pass or layer fights the post-processing chain: N8AO depth, tone mapping and shadows. The hands also wouldn't receive street shadows.
- A full body seen from eye height gives neck stumps, a bobbing torso and walk cycles that disagree with the camera.

**Change:**
1. Build a **viewmodel**: forearms, hands and sleeves cut from that identity's hero, with its own baked clips (`Hold`, `PullWalk`, `PullHurry`, `Reach`, `Flinch`).
2. Parent it in the main scene to a camera rig. For Zhou, the **shafts are rigid in viewmodel space** and the hands are baked onto them by IK. Per the playbook, measure the contact distance to ≤ 1.5 cm per frame, and never crossfade between grips.
3. Prevent clipping into walls with a player capsule radius of at least 0.4 m, not a layer.
4. **Head yaw and body yaw are separate.** For Zhou, the head can turn ±100° before the body and cart follow, so that "look back at the passenger" works.

### M5. Crowd: replace the Blender VAT pipeline, and drop the "LOD swap to hero quality within 6 m"

**VAT memory.** VAT at 4k vertices × 3 loops × 60 frames comes to about 6 MB per actor for positions in RGBA16F, plus the same again for normals. For 12 actors that is about 140 MB, which alone breaks the 150 MB GPU budget. It is also a second exporter to build and debug, and it needs custom depth materials for shadows.

**The LOD swap.** Swapping the nearest crowd member for a hero from a pool of 6 changes their *identity*: the face, clothes and build pop as you walk toward someone.

**Change:**
1. **Use bone-texture instancing.** Export ordinary skinned proxy GLBs. At load, sample each clip's bone matrices into a small `DataTexture` (53 bones × 4 texels × frames), and skin per instance in an `InstancedMesh` vertex shader with a per-instance clip and time offset. There is no Blender exporter to write, the texture is kilobytes instead of megabytes, and it works with any MPFB proxy.
2. **Author the near ring.** The 6–10 people you can get within 4 m of are hand-placed mid-detail skinned people (proxy body plus a real MPFB head) that walk or surge *with* the player's path. The instanced crowd never comes closer than the ring.

### M6. Lyle's noon dilemma is historically risky and breaks the timeline

**Problems:**
- **Timeline.** Louza ringing the firm at *noon* about an arrested Chen contradicts the other two lives, where Chen is arrested in the afternoon at his speech. On 30 May the arrests on Nanking Road came in the afternoon.
- **The vouching rescue.** "A ratepayer's word" freeing a speaker during the sedition sweep also undercuts the historical core. The crowd marched on Louza *because* the police would not release the arrested students. Arrested Chinese went to the **Mixed Court**, under consular control from 1911 to 1927. Release meant bail with a guarantor and the court, not a phone call from a merchant.
- **"Ask the sergeant to teach him a lesson".** This lets the player order violence against a detainee. It is cartoonish, and it is a cruelty option on a real atrocity day. Remove it.

**Change:** ground Lyle's lever in what he actually held, which is a vote and access.

- **Noon.** Mr. Chen shows him one of Chen Liang's handbills. Its target is the Council's proposed by-laws, the Printed Matter by-law among them, due before a ratepayers' special meeting in early June 1925 **[verify the date and agenda; it was reportedly inquorate]**. Lyle is one of the people who will vote on it.

  The choices are **keep the handbill, pass it to the police (it names the printer), or ask Mr. Chen to translate it**. The cost falls on Lyle's standing, on Mr. Chen, and on what Lyle understands.
- **Afternoon.** Lyle walks through the cordon that stops everyone else. He can reach the gate and ask the inspector for the clerk's brother, and he is told "Not now, sir. Stand back." Privilege gets him *proximity and a hearing*, not an outcome. It shows the limits of his privilege in the moment, and his power over the record afterwards.

### M7. The Bhag Singh volley must not play as a first-person shooter

The design puts a rifle in the player's hands in first person, aimed at a crowd of real people who died.

**Change:**
1. There is **no reticle, no aiming and no trigger input** in that moment.
2. The choice is made *before* the order, as a stance: "hold the rifle at the port" or "level it as ordered". It is fixed when Everson begins his warning.
3. During the volley the camera holds on the line, the inspector or the sky, never down a barrel at the crowd.
4. The volley is sound only, as planned.

The sergeant's notebook consequence stays. The tag stays too: "(Your personal choice is fiction; the volley is not.)"

### M8. Cut "people fall at a distance"; end on the real photograph instead

Crowd falling animations, even far away and bloodless, read as game deaths. They are also the most likely shots to look cheap.

**Change.** After the volley and the surge:
1. Hold on silence.
2. **Cross-fade from the 3D frame to `nanking-rd-1925-05-30.jpg` at the matched camera** (see M12).
3. Caption it with its source, and say plainly that the photograph was taken minutes or hours after the shooting.

The photo-match shot then has a narrative purpose too. It is the "this happened" moment, and it needs no 3D violence.

### M9. Don't let Chen Liang stand in for the real dead

**Real victims** included students. He Bingyi (何秉彝), a Shanghai University student, is widely recorded as dying of his wounds **[verify against a casualty source]**. A fictional student from the same university who *survives* and becomes the emotional centre risks replacing him.

**Change:**
1. The archive card after the volley **names the documented dead, with sources**, before any fictional record appears.
2. Chen Liang's three records (a Chinese paper, the Council report, the foreign press) must be labelled reconstructions. **Never put a fictional name into a facsimile of a real casualty list.**
3. Keep "wounded, survives" as the default, but have the ending say outright that others did not.

### M10. Zhou's cost "a fine against your licence" is probably wrong

In the 1920s the Settlement licensed the *vehicle*, and the plate belonged to the owner or company. Pullers rented the vehicle and were not individually licensed; puller registration came with the 1930s reforms **[verify]**.

**Change.** The plausible penalties are:
- the constable takes the seat cushion, which the puller then has to redeem (period-typical, **[verify]**);
- the constable takes down the plate number, and the company docks him;
- a summons to the Mixed Court under the by-laws.

Each of these hits the day's rent, which is the stake that is already set up.

### M11. Decide depth precision now; "only if z-fighting appears" is too late

**Arithmetic.** With near 0.05 and far 600, the 24-bit depth step is about d² / (near × 2²⁴):
- 1.2 cm at 100 m;
- 7.5 cm at 250 m.

That is enough to z-fight every signboard, banner, awning valance and window glass when you look down the 250 m street. This is the playbook's pitfall #1.

**Change:**
1. Set **near 0.1, far 400**, with haze or fog closing the far end. The viewmodel's nearest geometry is at about 0.3 m, so 0.1 is safe.
2. Every decal, sign or glass surface sits at least 2 cm off its wall in the asset, plus `polygonOffset` on the decal materials.
3. Check reversed-Z (`reversedDepthBuffer` in r186) against N8AO and postprocessing before relying on it. Avoid `logarithmicDepthBuffer`: it disables early-z and tends to break effects that rebuild depth.
4. **Acceptance:** the flicker metric at 5, 30 and 120 m, standing still.

### M12. Make the photo-match measurable, and correct what the photo actually shows

**Method:**
1. Solve the camera from `nanking-rd-1925-05-30.jpg` with **fSpy** (free, and it has a Blender importer). This gives the focal length and pose.
2. Annotate **12 control points**: pier caps, pole bases, fascia letter "D" and "Co.", cornice ends, lamp head, upper window corners.
3. Add `?shot=photo1925`, using the *solved* field of view, not the 58° gameplay one.
4. **Pass when** the mean reprojection error is ≤ 1.5% of the image width and the maximum is ≤ 3%.
5. Deliver side-by-side and 50% onion-skin images in greyscale.

"Does it feel real" stays **Jenny's call**. Say so in the acceptance criteria; the photo-match is a geometric and material check, not proof of feel.

**What the photo shows that the plan contradicts or misses:**
- **The road.** It is **pale and smooth**, with two thin rail lines, not dark wood-block setts. Treat the research's wood blocks as `[uncertain]` and match the photo.
- **The gate area.** The left side shows a **two-storey stucco block with dark shutters behind the railing**, and a **large tree in the compound**. The arcaded station block and its tower **are not visible**. The tower is also `[uncertain]`: one source says it was "added later". So build the station as a simple dim mass and don't spend Phase 1 on it.
- **Upper storeys.** The shophouses have **small upturned roof hoods over the dormers or windows**, scalloped awnings over the *upper* windows, and heavily mottled, grimy stucco.
- **A large unidentified multi-storey block** dominates the background behind the shop row. It must be in the matched frame. Identify it: by modern numbering, Sun Sun at No. 720 sits between Louza's gate at Nos. 766–772 and Sincere at No. 690, so it is a candidate **[verify]**. This also means section B's "90 m shophouse run with the lane mouth" between Louza and Sincere may not be geographically right. Check it against the 1918 map before laying out Phase 2.

---

## Should-fix

### Story and interaction

1. **Turn the menus into actions.**
   - Zhou: the handbill bundle is hidden by *walking into a lane and pressing E*, kept by *not stopping*, or handed over by *stopping when waved down*.
   - Bhag: the search is *walking round the rickshaw and pressing E on the seat*.
   - Use menus only for speech.
   - Each life's free walk needs an errand with a time cost: Zhou's fares, Lyle's cable office, Bhag's traffic point.
2. **Make language a mechanic.** Lines in a language your identity doesn't understand are shown as untranslated or gist-only subtitles: Everson's English for Zhou, Shanghainese for Bhag, Punjabi for both. This is cheap, true to the period, and it builds first-person tension. The current script already hints at it ("shouts something in English that you don't understand").
3. **Make the law physical.** The cordon lets Lyle through and blocks Zhou. Constables' heads track Zhou. The tram has class compartments. Show this before any card explains it.
4. **No countdown on the screen.** Show the time on the station clock or Lyle's watch instead. A visible countdown turns the volley into a goal.
5. **Be honest up front:** "You cannot change what happened on 30 May. You can change what it costs you, and what gets written down." This stops fixed fates from feeling like broken choices.
6. **Optional, strong beat:** in Zhou's life, he is one of the rickshaws that carried the wounded, and it is Chen Liang. Show it as weight behind him and a voice, never a close-up of the wound. The scenario already notes as fact that rickshaws took the wounded away.
7. **Everson** gets neutral animation: no sneer, no villain coding. The documented warning interval and the number of rounds are disputed in the sources **[verify; about 10 s and about 40 rounds are often cited]**. Keep the timings as "reported".

### Controls and verification

8. **Pointer lock.**
   - Choose options with 1–3 or the scroll wheel while the pointer stays locked; you can't click options under lock.
   - Esc is reserved by the browser for unlocking, so it can't also mean "close panel".
   - Chrome refuses to re-lock for about 1 s after an unlock.
   - Use DOM overlays for the subtitles and prompt, not drei `Html`. `Npcs.tsx` and `World.tsx` still use `Html` labels; retire them.
9. **Harness.** Extend `__ws` for first person: `look(yaw, pitch)`, `walkTo(x, z)`, `step(s)`, `beat(id)`, `shot(name)`. Headless browsers have no pointer lock.
10. **Head-bob** defaults to 1 cm, and there is a settings toggle as well as `prefers-reduced-motion`.

### Lighting and shadows

11. **Use hazy, overcast light**, which is what both 30 May photos show. It is also the single best defence against uncanny faces and shadow shimmer.
    - Bake street AO, and optionally a sun lightmap, in Blender.
    - Keep one real-time shadow map with a small frustum around the player (people and props only), updated **every frame** and texel-snapped. `Game.tsx` already snaps.
    - Count the shadow pass inside the 300-draw-call budget, and say so in the doc.

### Buildings at eye level (what's missing)

12. **Shop interiors.** Real geometry at least 3–4 m deep for every ground-floor bay within about 15 m of the path:
    - counters, shelves to the ceiling, bolts of cloth, hanging lanterns, dim warm interior light;
    - Dong Chong is a *cycle* shop, so put bicycles at the threshold;
    - use interior-mapping (a fake-room shader) for upper windows.
13. **Shutter boards (排门板)** stacked beside open bays. Some bays are half-boarded. This was the day before the general strike, so most shops were open.
14. **Hardware:**
    - signboard iron brackets with scrollwork and awning arms;
    - rainwater pipes and gutters;
    - enamel house-number plates;
    - wires stapled along façades on insulators;
    - hinges and ring pulls;
    - the fretwork valance (挂落) as alpha-cut cards from a trim atlas.
15. **Ground layer:**
    - kerb gutters, drain grates, manholes and the pavement-slab pattern;
    - hawker baskets and carrying poles, parked rickshaws;
    - sandwich boards and posters pasted on poles.
16. **Grime** is half the realism in the photo:
    - a splash zone at the base (about 0.6 m);
    - streaks under sills and parapets;
    - patchy, mottled stucco;
    - torn poster remnants.

    Do it with a second-UV grime mask or a decal atlas, not unique textures.
17. **Wires.**
    - 6–12 per span, with real catenary sag.
    - Thin tubes alias badly at 20 m or more, so give the wire shader a minimum pixel width (screen-space widening) or fade them out.
18. **"≤ 12 materials" works** only if it means shader slots with trim sheets, atlases and vertex tint, and geometry merged per material per street chunk.
    - A suggested set: stucco, brick, timber, tile, stone/kerb, road, metal/glass, cloth (banners and awnings), a sign atlas, an interior atlas, a trim sheet and a grime-decal sheet.
    - People and the sky are extra.
    - Break up 1k tiling repetition with vertex-colour tint plus a macro-variation map.
19. **CJK text.** Bake the atlas *offline* with PIL or fontTools. Don't build it from a runtime canvas, because users' fonts vary and you would have to ship a multi-MB CJK font.
    - Use **traditional characters**.
    - **Horizontal signs read right to left**, as in the period. `p28` shows 兆芳照相 written right to left. Vertical signs read top to bottom.
    - Use OFL fonts with TC coverage.
    - Raised fascia characters come from fontTools outlines, extruded in Blender. That avoids Blender's text-scale bug.
20. **A 250 m straight street has no occlusion.** You see the whole street from the gate.
    - Plan façade LOD: below 6 m use full detail, 6–40 m merged, beyond 40 m simplified.
    - Add haze.
    - Budget for the **gate looking east** worst-case view, not the average.

---

## Corrected Phase 1, ordered by risk

| # | Step | Acceptance | Gate |
|---|---|---|---|
| 1 | **Face gate, in three.js** (M1, M2). Chen's head and bust in a grey street box, with the overcast HDRI and the game's post chain. Three shading variants. | Screenshots at 1.2 m (front and ¾) and at 4 m. A live gaze-follow clip (frames showing the eyes tracking a moving camera). Blinks every 2–6 s. No neck seam. | **Jenny's verdict "real people, not dolls".** No other human work starts until she gives it. |
| 2 | **Chen's body.** 学生装 and cap, game-engine rig, `Idle`, `Walk`, `Talk`, `RaiseFist`, and jaw/blink morphs on a head primitive. | ≤ 30k triangles. ≤ 2.5 MB after meshopt. ≤ 4 draw calls plus shadow. An 8-phase contact sheet per clip with no poke-through. One clip at full weight, with baked transitions. | |
| 3 | **First-person controller and harness.** Capsule, pointer lock, WASD, no viewmodel yet. | `__ws.look/walkTo/step/shot` all work. Pitch ±75°. Speed 1.4 and 2.6 m/s, measured. Choices with keys 1–3. Reduced motion means no bob. | |
| 4 | **Photo-match frontage** (M12, M11). Gate piers, railing, the compound block and tree, Dong Chong, 4–6 shophouse bays with interiors, overhead layer, pale road with rails, kerbs, signage atlas v1, grime pass, the background block as a mass. | fSpy camera at 12 points, mean error ≤ 1.5% and max ≤ 3% of width. Greyscale side-by-side and onion skin. Asset contact sheets (front, ¾, eye level). Flicker metric at 5, 30 and 120 m within a threshold set from a static baseline. | |
| 5 | **One live beat.** Chen on a crate speaking in subtitles, 12 static listeners (proxy bodies with real heads), a constable's whistle and approach. **The arrest happens off-screen**: cut before any contact. Then fade to an archive card. | Plays end to end from `?beat=speech`. Subtitles carry their tags. Dialogue never pauses the world. | |
| 6 | **Budgets and hygiene.** | Measured at 3 named positions, including the gate looking east: ≤ 150 draw calls *including shadows*, ≤ 600k triangles, ≤ 80 MB GPU textures. `tsc`, build and console clean. `?perf=1` at 50 fps or more on Jenny's machine, which she reports. | |

**Out of Phase 1:**
- the Louza arcaded block in detail;
- the viewmodel hands (they come in Phase 2 with Zhou's shafts);
- crowd instancing;
- long gowns;
- any arrest or contact animation.

---

## Story revision (proposal)

*Frame.* State it on the opening screen: you cannot change 30 May, only what it costs you and what gets written down.

**Zhou.**
- **Morning:** Chen Liang hires him, with the bundle under the seat. Fares are thin, and the rent is due.
- **Noon:** Bhag's stop at Chekiang Road, acted out physically: lane, keep, or hand over. The cost is the cushion or plate number, Chen's trust, or the rent.
- **Afternoon:** the speech, the surge, the Everson warning he cannot understand.
- **After:** optionally, he carries the wounded Chen to hospital.
- **Record:** the strike, and Chinese papers only.

**Lyle.**
- **Noon:** the handbill against the by-laws he will vote on: keep it, report it, or translate it.
- **Afternoon:** he passes the cordon, asks at the gate, and is refused.
- **After:** he writes to the Council or the *North-China Daily News*, or he doesn't. His account is the one that's printed.

**Bhag Singh.**
- **Noon:** he searches Zhou's rickshaw under the sergeant's eye: properly, the name only, or waved through.
- **Afternoon:**
  - he is ordered to arrest speakers, and Chen is among them; the arrest is off-screen and he is shown escorting;
  - he is given a rifle;
  - his stance is fixed before the order;
  - the volley is sound only.
- **After:** his statement is typed up in another man's English. Then he sees the Indian constables singled out in the press.

**End, every life:**
1. Silence.
2. The 1925 photograph at the matched angle.
3. The documented dead, by name, with sources.
4. Then Chen Liang's three fictional records side by side, labelled reconstructions.
