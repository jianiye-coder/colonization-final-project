# Street population, #/walk (Nanking Road outside Louza, morning of 30 May 1925)

Everyone on the street is a **composite character**, not a real person. Clothing and colours follow
`docs/research/architecture-1925.md` §7. No group is drawn as a stereotype: the constables stand at ease on
gate duty and glance at you when you come close; nobody carries a weapon in this scene.

## Cast (all composites)

| id | model | who | where / behaviour |
|---|---|---|---|
| w1 | jacket_a | carter in an indigo short jacket (短打), shaved head | north pavement, eastbound |
| w2 | jacket_a (tinted grey-blue / black) | labourer | south pavement, westbound |
| w3 | jacket_b | shop hand in unbleached cotton, black 瓜皮帽 skullcap | south, eastbound |
| w4 | jacket_b (tinted dark) | older man in a dark cotton jacket | north, westbound |
| w5 | gown_b | student in a blue cotton 长衫, felt hat | north, westbound (slow gown gait) |
| w6 | gown_b (tinted grey) | clerk in a grey gown | south, eastbound |
| w7 | western_a | young British resident, linen suit, straw boater | south, westbound |
| w8 | western_b | older Western merchant, tussore suit, panama | north, eastbound |
| w9 | woman_a | girl student in 文明新装 (pale-blue jacket, black mid-calf skirt), bobbed hair | north, eastbound |
| w10 | woman_b | woman in a dark 袄裤 (jacket and trousers), hair in a bun | south, westbound |
| s1, s2 | gown_a (s2 tinted white) | shop assistants in gowns (s1 with a black 马甲 waistcoat) at their doors | standing |
| s3, s4 | jacket_b / gown_b (tinted) | two men talking outside a shop | standing |
| xu | xu | **Old Xu** (npcs.json N1): tea eggs and roasted sweet potatoes; brown coat `#5b4a3a`, trousers `#3b3128`, cap `#2c2620`; his shoulder-pole load is set down in front of him (stove + egg pot, basket of sweet potatoes, pole across) | north pavement, x 7, z −7.75 (clear of the telegraph pole at x 5.4); looks at you within 5 m |
| sikh | sikh | Sikh constable of the SMP, summer duty: red dastar, full beard, khaki drill tunic with belt and brass buttons, khaki trousers into puttees, black boots | Louza gate, west pier (−19.2, −8.05), at ease; looks at you within 9 m |
| cop | constable | Chinese constable of the SMP: dark-blue serge tunic, stand collar, brass buttons, belt, peaked cap with badge | Louza gate, east pier (−15.8, −8.05), on watch; looks at you within 9 m |
| r1 | puller_a + western_b seated | puller (straw hat) with a Western passenger | eastbound lane z −3.6 |
| r2 | puller_b + woman_b seated | public rickshaw (faded yellow body) with a woman passenger | westbound lane z +3.6 |
| r3, r4 | puller_a / puller_b (tinted) | empty rickshaws looking for fares | both lanes |

14 pedestrians (10 walking, 4 standing), 4 rickshaws (2 with passengers), Old Xu, 2 sentries: 23 figures
from 13 GLBs. Traffic keeps left (the Settlement drove on the left), so eastbound rickshaws use the north
lane. Rickshaw colours: the public "yellow" livery is reported (Wikipedia, *Pulled rickshaw*) but not
verified against a primary source; private carts are dark lacquer.

## Pipeline

- `blender/people_lib.py`: copied/adapted from `blender/chen.py` (which is untouched): MPFB2 macros and
  identity targets, eye bones, garments cut from the body, `iron()`, `clear_custom_normals()`, the cloth-shoe
  last, hair shells. New parts:
  - every part (skin, eyes, brows, lashes, clothes, hats, props, the whole rickshaw) is joined into **one
    skinned mesh with one alpha-tested atlas** (2048×1024 WebP), so a person costs 1 draw call + 1 shadow call;
  - a `_slot` vertex attribute (1 upper garment, 2 lower, 3 hat, 4 accent / cart body) and the slot base
    colours in the GLB extras let `Population.tsx` recolour one model into several people;
  - garments are relaxed (smoothed) and then pushed back out to their intended distance from the body, so
    cloth reads as cloth (no muscle relief) and never sinks into the skin or the garment beneath;
  - lofted skirts for 长衫 and women's skirts (support function of the legs' cross-section + ease); below the
    knee the hem follows the calves, so it moves with the shins instead of letting them through;
  - hats built on the head's own rim (skullcap, felt hat, panama, boater, peaked cap, conical straw hat,
    dastar), hand-modelled beard as a shell with a strand texture, puttees, belts, buttons, straw sandals;
  - **LOD1** (≈20% triangles) in the same GLB, used beyond 15 m.
- `blender/people_anim.py`: analytic two-bone IK. Each planted foot sits on a pivot (heel, then ball) that
  moves back at exactly the clip speed; the swing foot leaves and meets the ground with the ground's speed
  (Hermite tangents); pelvis height comes from leg reach. Clips: Idle, IdleB (hands behind / clasped), Walk,
  Sit (walkers); Pull, PullWalk, PullIdle (pullers: hands IK'd onto the shafts with a grip-centre correction
  loop, trunk 15° forward measured pelvis→neck); Idle / IdleB / Serve (Xu); AtEase / Watch (sentries).
  Stride scales with leg length (shorter legs walk slower, so nobody crouches).
- `blender/people_build.py`: the cast. Run
  `blender --background --factory-startup --python blender/people_build.py -- <variant>[,…] [--sheets]`,
  then `sh scripts/compress-models.sh` (now also compresses `public/models/people/`).
  Previews and per-variant measurement json go to `assets-src/people_tmp/prev/` (untracked).
- MakeHuman CC0 assets newly extracted to `assets-src/mh`: young/middle-aged Asian female and old Asian male
  skins, bob02 hair, eyebrow005/009, low-poly eyes. Punjabi complexion: the middle-aged caucasian skin toned
  warm brown. Turbans, beards, hats, puttees and the cart are hand-modelled.

## In the game (`src/walk/Population.tsx`, `PopulationCast.tsx`)

- `useGLTF` per model, `SkeletonUtils.clone` per person, its own `AnimationMixer`; one clip at full weight
  with 0.22–0.3 s fades; Walk / Pull play at `timeScale = speed / clip speed`, so the stride matches the
  ground at any speed (no sliding while easing in/out).
- Culling: hidden beyond 44 m or outside the view frustum (own sphere test; skinned bounds are unreliable);
  mixers update every frame inside 16 m, every 2nd frame to 28 m, every 3rd beyond; shadows only inside
  20 m; LOD1 beyond 15 m (back to LOD0 inside 13 m).
- Walkers: lane by pavement and direction; every obstacle within 2.6 m ahead (you, Chen Liang, people
  coming the other way, much slower people ahead, poles, Xu's load, standing people) blocks a z-interval,
  and the walker steers to the free z nearest its lane inside the pavement band. They stop if you step
  right in front (hysteresis 0.6 s) and edge round sideways after 1.5 s if there is room; never move closer
  than 0.62 m to you (or 0.5 m to another walker); follow people at their pace, overtake much slower ones;
  give way at narrow spots and, after 2 s face to face, squeeze past; turn round in a small arc at
  x −30.5 / 26.5. South pavement: z ≥ 7.3 between x −1.5 and 8.5 (Chen Liang's pacing patch), and while
  you talk to Chen the strip between you and him is blocked, so nobody walks through the conversation.
- Rickshaws: fixed lanes, run −48…46 and come back in at the far end only when both the exit and the
  entry point are out of view (or beyond the draw distance) and the entry is clear; Pull ↔ PullWalk
  switches carry the stride phase across; modes pull (2.0 m/s) → walk (1.25 m/s) at 5.5 m → stop at 2.4 m from you or the cart ahead,
  back to walk at 3.6 m and pull at 8 m (hysteresis); wheels turn by distance / 0.55 m about the axle.
- Collisions: `scene.crowd` holds circles (people 0.3 m, Xu's baskets) and oriented boxes (rickshaws,
  2.7 × 1.24 m) filled every frame; `FirstPerson` pushes the player out of them.
- Sentries / Xu: head turn ≤ 46° toward you, eased, applied on top of the freshly sampled pose each update.
- `?people=0` turns the crowd off (for comparisons). Dev: `window.__pop.agents()`, `__pop.place(id, x, z, dir)`.

## Numbers

### Foot drift (planted heel or ball, world space with the root moving at the clip speed; contact = < 5 mm above ground)

| clip | speed | max drift |
|---|---|---|
| Walk: jacket_a / jacket_b | 1.12 / 1.09 m/s | 8.1 / 7.4 mm |
| Walk: western_a / western_b | 1.15 m/s | 7.7 / 6.7 mm |
| Walk (gown gait): gown_a / gown_b | 0.64 m/s | 6.2 / 6.5 mm |
| Walk (skirt gait): woman_a | 0.61 m/s | 8.8 mm |
| Walk (stroll): woman_b | 0.70 m/s | 5.6 mm |
| Pull (jog): puller_a / puller_b | 2.0 m/s | 6.1 / 6.3 mm |
| PullWalk: puller_a / puller_b | 1.25 m/s | 6.9 / 7.1 mm |

The remaining drift is at heel strike and toe-off (pivot hand-overs), not mid-stance (≈ 1–3 mm).
Grip centre to the shaft (segment, every frame of the baked clip): Pull 0.0 mm, PullWalk ≤ 0.7 mm,
PullIdle ≤ 8.3 mm (target ≤ 15 mm). Trunk lean in Pull: 15.2° (pelvis → neck, measured).
Legs (trousers, stockings, shoes) outside the gown / skirt over the whole walk cycle, ray test at each
vertex's own height: gown_a 0.0 mm (7 176 vertex-frames tested), gown_b 0.0 mm (6 128), woman_a 0.0 mm (7 644).

### Budgets (`__walk.drawCalls(20)`, 1280×800, measured back to back with `?people=0` and with people)

| view | street only | with people |
|---|---|---|
| start (11, 4.6) looking west | 105 calls / 255k tris | 126 / 489k |
| Louza gate and sentries | 99 / 255k | 109 / 531k |
| Old Xu | 98 / 255k | 102 / 354k |
| south pavement, four walkers close | 104 / 254k | 125 / 568k |
| road looking east, 3 rickshaws | 102 / 255k | 129 / 546k |
| **busiest** (road, 4 rickshaws + 10 walkers placed in view) | 102 / 250k | **137 / 764k** |

Limits: ≤ 180 calls, ≤ 900k triangles: met. Frame time in headless Chrome (software-throttled, 120 frames):
36.2 ms without people, 33.3 ms with (no measurable cost; real-GPU feel is Jenny's call).
The brief's "before" (107 / 207k) was taken before the street section's latest rebuild by the other session.

GLBs (meshopt): 374–502 kB each (limit 1.2 MB); 13 files ≈ 5.9 MB, fetched only when #/walk mounts the
crowd (own Suspense, after the street). Triangles per person: 23–27k (LOD0), 4.7–5.4k (LOD1); pullers with
carts 30–31k / 6.1k.

## Evidence (`docs/screens/v2/people/`)

- `contact-crowd-1p5m-6m.png`, `contact-heroes-pullers-1p5m-6m.png`: every person at 1.5 m and 6 m.
- `cycle-walk-*.png`, `cycle-pull-*.png`, `cycle-pullwalk-*.png`: 8-frame side views with speed and measured drift.
- `street-*.png`: eye-level views in the game (gate and sentries, Old Xu, south pavement, the road, a rickshaw with passenger).
- `avoid-*.png`, `rickshaw-stops-*.png`, `collide-*.png` + `proof.json`: avoidance, stopping and collision runs:
  - step aside: w1 walking at the player in its lane moves out to z −6.73 and passes at ≥ 0.77 m, then returns;
  - stop: w9 stops 0.9 m short of the player, waits, then edges round sideways and walks on;
  - rickshaw: pull 2.0 → walk 1.25 at 5.7 m → stopped 2.38 m from the player; pulls off once the player steps
    onto the pavement;
  - collisions: walking into the Sikh constable stops the player 0.60 m from him; walking into a stopped
    rickshaw stops the player at its front edge.

## Known issues

- Walk drift is 6–9 mm at heel strike / toe-off, visible only in slow motion.
- Turning (U-turns at the ends, side steps) slides the feet slightly: walkers rotate while the clip plays.
- No cloth simulation: gowns and jackets are rigidly skinned; the skirt hem stretches between the legs.
- Hands are posed by bone aiming; IdleB "hands behind the back" can sink a few mm into the back.
- Faces share one MakeHuman topology; at close range the same face can repeat on a tinted twin (w1/w2,
  w3/w4, w5/w6). More variants are cheap to add in `CAST` (one config line each).
- The beard and short hair are alpha-tested shells (no strands); fine at 1.5 m, flat in close-up.
- Atlas UVs at LOD1 can bleed slightly at tile edges (only seen beyond 15 m).
- Passengers are separate draw calls (they reuse the walker GLBs and play `Sit`).

## Review

An independent reviewer read the code and the evidence. Fixed:
- **B1:** woman_a's calves were missing under the skirt. She now has stockings, and the skirt test fails loudly if
  it tests nothing.
- **B2:** garments showed anatomy, including the women's breasts, nipples and navel. Clearance is now measured
  against a smoothed body proxy, the front of the cloth falls straight from the chest, and women's jackets are
  relaxed harder.
- **M1:** single-pass avoidance. Replaced by free z-intervals.
- **M2:** an edging deadlock. Walkers now edge sideways, and moving away from the player is always allowed.
- **M3:** walkers could cross the Chen dialogue. The strip between you and Chen is now blocked while you talk.
- **M4:** Xu's floating pole. It now leans on the shop front.
- **M5:** the gait used the nominal T instead of N/FPS, a 1.2% speed error. This was the main source of the earlier
  ~1 cm drift; walk drift dropped from 9–13 mm to 6–9 mm.
- **M6:** rickshaw wrap-around could pop into view. It now checks both the exit and the entry point.
- **Minor:**
  - the stride phase is synced on gait switches;
  - the head-look base is cached;
  - the player is re-clamped after the crowd push-out;
  - shadow hysteresis and a screen-edge margin;
  - colliders are pooled;
  - no global preload of the 13 GLBs;
  - tinted materials are disposed on unmount;
  - the registry is cleared on unmount;
  - poles are flagged;
  - the hand-contact test is measured to the shaft segment;
  - the skirt test uses a ray at equal height;
  - woman_a's fringe is cut to short bangs.
- **Found by me while fixing:** a deadlock at the Xu pinch-point. Xu moved 1 m east, clear of the pole, and two walkers
  face to face now squeeze past each other after 2 s.

Not changed:
- **Textures:** 13 separate 2048×1024 atlases, about 110 MB of VRAM with mips. They could be shared per skin, or
  halved for LOD1.
- **Sikh beard:** it is still a shell. It reads as a beard at 1.5 m, but not in close-up.
