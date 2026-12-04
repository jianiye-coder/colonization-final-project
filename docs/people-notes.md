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
  - lofted skirts for 长衫 and women's skirts (support function of the legs' cross-section + ease). The long
    gowns and woman_a's skirt hang from **8 two-segment panel bones** (`skirt_k` waist→knee, `skirt_k_lo`
    knee→hem, children of the pelvis), swung each frame just far enough to clear the legs and lagged by a
    damped spring for follow-through (`Poser.skirt_alpha` / `lag_panels`): the front drapes over the leading
    knee instead of creasing between the legs. Short jacket hems still follow the thighs;
  - hats built on the head's own rim (skullcap, felt hat, panama, boater, peaked cap, conical straw hat,
    dastar), hand-modelled beard as a shell with a strand texture, puttees, belts, buttons, straw sandals;
  - **LOD1** (≈20% triangles) in the same GLB, used beyond 15 m.
- `blender/people_anim.py`: analytic two-bone IK. Walkers' Walk / WalkB are **captured walks** (CMU mocap,
  retargeted, see "Walking" below); the rest is hand-keyed: each planted foot sits on a pivot (heel, then ball)
  that moves back at exactly the clip speed; the swing foot leaves and meets the ground with the ground's speed
  (Hermite tangents); pelvis height comes from leg reach. Clips: Idle, IdleB (hands behind / clasped), Walk
  (+ WalkB on jacket_a / jacket_b / gown_b), Sit (walkers); Pull, PullWalk, PullIdle (pullers: hands IK'd
  onto the shafts with a grip-centre correction loop, trunk 15° forward measured pelvis→neck); Idle / IdleB /
  Serve (Xu); AtEase / Watch (sentries). Clips are keyed at 30 fps and exported at 30 fps (`build()` sets the
  scene rate; before 28 Oct the exporter used Blender's default 24, so every clip played at 80% speed).
- `blender/people_build.py`: the cast. Run
  `blender --background --factory-startup --python blender/people_build.py -- <variant>[,…] [--sheets]`,
  then `sh scripts/compress-models.sh` (now also compresses `public/models/people/`).
  Previews and per-variant measurement json go to `assets-src/people_tmp/prev/` (untracked).
- MakeHuman CC0 assets newly extracted to `assets-src/mh`: young/middle-aged Asian female and old Asian male
  skins, bob02 hair, eyebrow005/009, low-poly eyes. Punjabi complexion: the middle-aged caucasian skin toned
  warm brown. Turbans, beards, hats, puttees and the cart are hand-modelled.

### Chests and hems (3 Dec 2026)

- **No busts.** Garments are cut from the body and pushed out along its normals, so they kept the round of the
  pectorals and the nipples, and every figure read as having a bust. `people_lib.straighten_chest()` now pulls the
  front of the torso, both ways, onto the straight line from the upper chest (neck base − 7 cm) to the waist (pelvis
  + 10 cm). The two ends are measured in 1 cm columns and smoothed across the chest, so neighbouring columns agree
  (independent 2 cm columns left a 7 mm ridge right over the nipples). It runs on the **body** in `build_human`,
  before any garment is cut, so no skin pokes through, and again on each `jacket()`. The relax afterwards stays
  light (3 passes front-to-back). 40 passes dragged the front back toward the sides and raised a new ridge.
  - Amount: men 1.0; women `P.meta["chest"] = 0.8` (hardly any bust, not quite flat). `PEOPLE_CHEST=0` builds as cut, for comparison.
  - `chen.py` calls the same function on Chen Liang's body before the tunic is cut, and lays `membrane()`s over his navel and nipples (the navel had folded into a star, which became a hole once the chest was straightened).
- **The Chinese constables look like police, and like three men** (constable, constable_b, constable_c). Next to Chen
  Liang's black student tunic and cap they read as students. From SMP photographs of Chinese constables (Sept 1924,
  hpcbristol.net Hn06-086; 1929, Bi-s058): breeches into dark puttees and ankle boots instead of long trousers, pale
  metal numerals on both sides of the stand collar (`collar_numerals`: plates, the digits do not read at street
  distance), a round badge on the upper left sleeve (`sleeve_badge`: its design is unknown, so a plain disc). Not added:
  cross-straps and whistle chains (seen in 1929, unsure for 1925) and summer khaki (no source dates the changeover).
  constable_b is older, rounder and heavier, constable_c young and lean; the line at the gate is a, b, c, b.
- **The Sikh constables (sikh, bhag): shorter, and one uniform.** Height 0.8 → 0.52: their eyes were at 2.02 m, a head
  above the Chinese constable (1.57) at the gate; now 1.64, the dastar above that. The tunic runs to 7.5 cm below the
  pelvis and its skirt starts under it, hardly flared (it began below the hem and wider, and read as a separate
  piece). `buttons()` now places each button where a ray from in front meets the cloth, 3 mm proud: placed by the
  nearest vertex they sank into the tunic, and the plain khaki front read as a bare chest.
- **A tidy waistcoat (gown_a, 马甲).** It read as torn in rags: the armholes followed the weight groups and zigzagged,
  the shoulders stood off 4 cm like a cape, and the gown under it was culled in ragged patches at the neck and
  sleeves. Now `jacket(sleeve=-1)` cuts round the arm by shape at the shoulder joint (`on_arm`) and smooths the
  armholes (`relax_armholes`), keeps the shoulders just over the gown, cuts a level neckline 6 mm over the gown's,
  and `cull_under(keep_fn=...)` leaves the gown whole above the neckline and beyond the armholes. Under a waistcoat
  the 大襟 binding is not drawn (it ran out to the armpit and read as a tear).
- **Straight hems.** A hem cut along mesh edges zigzags by centimetres, and where it rode up it left holes above the hem skirt or the trousers: the hems read as torn. `snap_hem()` snaps the torso's open edges within 7 cm of the hem line onto it, and relaxes the loop in plan. It runs before smoothing and again after decimation. Cuffs are left alone. `jacket()` also keeps the thigh-weighted skin at the sides of the hips above the hem, which had been cut out as notches.

### Zhou Desheng and Bhag Singh as the others see them (3 Dec 2026)

Two variants built after their portraits on `#/select` (`public/images/portrait-*.jpg`). Only the story uses them (`Story.tsx`): the crowd's other pullers and Sikh constables stay `puller_a/b` and `sikh`, so the street isn't full of copies of them.
- `zhou`: Zhou pulling Chen Liang up to Bhag's corner, and the cart you pull as him. A leaner, older, sunburnt face (hollow cheeks, high cheekbones, stubble 0.85). A broad, low-domed straw hat pushed back (`hat_conical(dome=True)`). A worn indigo jacket (cloth noise 0.14). A towel over the left shoulder, hanging front and back (`drape_towel`, two `surface_ribbon`s).
- `bhag`: the constable at the Chekiang Road corner (Zhou's and Lyle's days), and the fourth Sikh constable in the gate line (`BHAG_SPOT`). Younger (age 0.5). A fuller, taller deep-red dastar (`hat_turban(size=1.35)`). A brown leather cross-belt from the right shoulder to the left hip and down the back.
- Edward Lyle has no model: nobody else's day shows him.

### Two more fixes (3 Dec 2026)

- **Mr. Chen's gown showed through his waistcoat in patches** (`gown_a`): the two layers are cut from the same body with different ease and cross in places. `people_lib.cull_under()` now deletes the gown wherever the waistcoat lies within 6 cm along its normal, in front or behind, keeping one ring so the cut edge stays under the waistcoat.
- **Heads tilted to one side when walking**: the captures carry the head rolled (woman_b 12 deg the whole way, jacket_a 9, woman_a swinging 2-12; standing, everyone is level). `clip_mocap(roll_keep=0.25)` levels the head about the forward axis and keeps a quarter of the sway. It is the default for every mocap walker, so all eight were rebuilt; walking roll is now 0.5-4 deg.
- **woman_a's bob**: MakeHuman's bob02 alpha cards, squeezed into a 512 px tile, read as strips with gaps. `people_lib.hair_bob()` builds it as solid shells instead: the cropped shell with straight bangs (`BOB_LINE`), and a curtain from above the temples to the jaw. The curtain follows the skull with the ears left out of its outline, hangs straight below the widest point and turns in at the ends.
- **The suits' shirts showed through in white patches** (western_a / western_b, when the arms swing): `cull_under(shirt, suit)`. Only the V and the collar of the shirt remain.
- **woman_a's walk pushed her head forward**: capture 142_13 carries the neck 53 deg forward (about 25 standing). `clip_mocap(neck=24)` holds the neck at that tilt and lets the head alone level the gaze. Head ahead of the chest: 10.8 → 6.8 cm, the same as western_a.

## In the game (`src/walk/Population.tsx`, `PopulationCast.tsx`)

- `useGLTF` per model, `SkeletonUtils.clone` per person, its own `AnimationMixer`; one clip at full weight
  with 0.22–0.3 s fades; Walk / Pull play at `timeScale = speed / clip speed`, so the stride matches the
  ground at any speed (no sliding while easing in/out).
- Culling: hidden beyond 44 m or outside the view frustum (own sphere test; skinned bounds are unreliable);
  mixers update every frame inside 16 m, every 2nd frame to 28 m, every 3rd beyond; shadows only inside
  20 m; LOD1 beyond 15 m (back to LOD0 inside 13 m).
- Walkers: lane by pavement and direction; every obstacle within 3.4 m ahead (you, Chen Liang, people
  coming the other way, much slower people ahead, poles, Xu's load, standing people) blocks a z-interval,
  and the walker steers to the free z nearest its lane inside the pavement band. They stop if you step
  right in front (hysteresis 0.6 s) and edge round sideways after 1.5 s if there is room; never move closer
  than 0.62 m to you (or 0.5 m to another walker); follow people at their pace, overtake much slower ones;
  give way at narrow spots and, after 2 s face to face, squeeze past; turn round in a small arc at
  x −30.5 / 26.5. South pavement: z ≥ 7.3 between x −1.5 and 8.5 (Chen Liang's pacing patch), and while
  you talk to Chen the strip between you and him is blocked, so nobody walks through the conversation.
- Rickshaws: fixed lanes, run −48…46 and come back in at the far end only when both the exit and the
  entry point are out of view (or beyond the draw distance) and the entry is clear; Pull ↔ PullWalk
  switches carry the stride phase across; modes pull (2.4 m/s) → walk (1.5 m/s) at 7 m → stop at 2.8 m from you or the cart ahead,
  back to walk at 4 m and pull at 9.5 m (hysteresis); wheels turn by distance / 0.55 m about the axle.
- Collisions: `scene.crowd` holds circles (people 0.3 m, Xu's baskets) and oriented boxes (rickshaws,
  2.7 × 1.24 m) filled every frame; `FirstPerson` pushes the player out of them.
- Sentries / Xu: head turn ≤ 46° toward you, eased, applied on top of the freshly sampled pose each update.
- `?people=0` turns the crowd off (for comparisons). Dev: `window.__pop.agents()`, `__pop.place(id, x, z, dir)`,
  `__pop.footLock(false)` (compare without the foot lock), `__pop.probe(id)` (ankles / balls in world, contact flags).

## Walking (gait v2, 28 Oct 2026)

Jenny: "the people on the street walk strangely". What was wrong, measured with `blender/people_gaitlab.py`
on the exported GLBs (side / ¾ / front cycle strips + joint-angle curves) and in the game itself:

1. **Every clip played at 80% speed in the game.** The clips are keyed at 30 fps but the glTF exporter used
   Blender's default 24 fps scene, so a 1.07 s Walk lasted 1.33 s while the root moved at full speed: planted
   feet skated forward **10–16 cm per step** (≈ 0.2 m/s), pullers 11–15 cm. Blender-side checks re-imported at
   the same wrong rate, so nothing caught it. Fixed in `build()`; the gait lab now imports at 30 fps.
2. **A 35 cm straddle.** The procedural gait planted each foot on the MPFB rest-pose ankle line (±0.18 m), so
   everyone walked bow-legged; real step width is ≈ 8–12 cm.
3. **Knees never straightened** (17° minimum) and the pelvis bobbed 7–9 cm (real: ≈ 4–5 cm).
4. **No pelvic obliquity at all, trunk counter-rotation 2°, elbows locked at 14–22°, head pitch frozen**,
   arm swing a stiff ±13°: the mannequin look. Every walker had the same synthetic clip, so twins moved in step.
5. Gowns and skirt: the hem creased between the legs (cloth skinned to both thighs) and legs poked through.
6. In the game: walkers rotated on the spot at 2.4 rad/s while the clip played (feet swept round), starts began
   with the legs scissored apart, and stops slid the feet into the stand.

What well-made games do and what we took (references: motion matching on captured locomotion, Ubisoft's
For Honor, GDC 2016, and The Last of Us Part II; Unreal Engine's Lyra sample: distance matching, stride
warping, orientation warping, foot placement; the per-person variety of crowds in games like Red Dead
Redemption 2). Motion matching itself needs hours of capture and a runtime search; at 23 people on a straight
street, a captured cycle per person plus the warping / locking tricks gets most of the way:
- **Captured locomotion, not synthesised.** CMU Graphics Lab mocap (cgspeed's BVH release via
  github.com/una-dinosauria/cmu-mocap; "free for use in research and commercial projects worldwide"; files in
  `assets-src/mocap/cmu/`, `python3 blender/people_mocap.py fetch` re-downloads them). One actor per person:
  07_01 (brisk, carter), 39_01, 16_15, 35_01, 82_09 (confident, older merchant), 82_11 (gowns, woman_b), 142_13
  ("relaxed", the girl student, and the second gown walk). No NC/ND data, nothing behind a login.
- **Retarget + foot-plant correction** (`people_anim.clip_mocap`): one strike-to-strike cycle from the steadiest
  stretch, resampled to 30 fps, looped (end residual ramped out) and put on a constant-velocity root, scaled by
  leg length. Pelvis / spine / neck / head take the actor's rotations (delta from the T-pose): pelvic rotation
  and obliquity, thoracic counter-rotation and head bob are a real person's. Trunk lean and head pitch are
  re-centred per costume, and the head is stabilised (only 35% of the actor's nod is kept). Arms aim along the
  captured bone directions with a per-costume swing amount and minimum abduction (sleeves clear the body).
  Legs are two-bone IK: the planted foot is pinned on a heel / ball pivot moving back at exactly the clip speed
  (the old procedural foot-plant, now a correction pass, with the foot's whole orientation set so the pivots are
  exact), the swing foot follows the captured path plus a blended correction, and a trailing leg that can't
  reach rolls further onto the ball instead of dragging the pelvis down.
- **Stride warping and step width** (per costume): `stride` shortens / lengthens the step about the hips, and
  the pelvis keeps the actor's own leg extension, so a short gown step doesn't crouch; `step` moves each leg's
  line to a target step width; `lift` lowers the swing for gowns and skirts; `trunk` restrains the hips.
- **Speed-matched playback**, as before (timeScale = speed / clip speed), with per-clip speeds and per-frame
  planted flags exported in the GLB extras (`walks`).
- **Foot locking in the game** (`src/walk/PopulationFeet.tsx`, walkers within 16 m): while the clip plants a
  foot it is held in the body frame it landed in, carried back by the clip's own ground motion (so the heel
  rocker and toe roll stay as captured), and a two-bone IK keeps it there; at lift-off the offset fades over
  0.16 s; a pin that strays > 14 cm (turning on the spot, settling into a stand) releases and the foot steps,
  one foot at a time. Straight walking: the lock changes nothing (the clip already plants the feet).
- **Variation**: a second actor (`WalkB`) for the look-alike twins (w2, w4, w6), each person ±4% in size
  (stride with it), a random phase, and starts that begin on a passing step (one foot under the body).
- **Turns**: walkers turn on an arc (1.6 rad/s, 2.4 when edging round someone) and lean into it (tan θ = vω/g,
  ≤ 7°).
- **Tempo** (Jenny, 28 Oct, "too slow"): walkers 1.07–1.57 m/s (+15–35% over the old street), gowns and the
  girl's skirt ≈ 0.74 m/s (still the slowest), Pull 2.0 → 2.4 m/s, PullWalk 1.25 → 1.5 m/s; re-baked as longer
  *and* quicker steps (`TEMPO`, `TEMPO_EXTRA`, `PULL` in `people_build.py`), so the feet still match the ground.
- **Run** (for `Story.tsx`: the crowd fleeing the volley): a captured frightened jog on the six crowd models,
  exported like Walk (`walks.Run = {v, contact}`), played at its captured pace (no TEMPO): jacket_a 02_03
  (alarmed, arms working) 2.5 m/s, jacket_b and woman_b 16_35 (hers with a shorter stride), the gowns and the
  girl's skirt 16_36 with a short, low stride (≈ 1.5–1.7 m/s, the cloth limits them); trunk leaning 7–9°
  forward. The panel solver also samples the shoe's heel (a running foot kicks it up into the back of a gown).
  Measured: jacket_a 2.51 m/s, jacket_b 2.54, woman_b 1.78, gown_a 1.67, gown_b 1.70, woman_a 1.49; knee 9–110°,
  planted-foot drift ≤ 1.1 mm; legs through the cloth 0.0 mm, except gown_b's run: 7 mm of trouser at the back
  hem on one frame of the kick. (Runs have ~56% flight: the pelvis height averages only the frames with a foot
  down, and runs pass `min_cycle=0.5`; walks keep the 0.75 s cycle floor.)
- Pullers keep their hand-keyed Pull / PullWalk (no rickshaw mocap exists), with the step width brought in
  to ≈ 13 cm, a pelvic list, exact foot orientation and the stand's feet matching the gait's.

Not done: no start / stop / turn-in-place clips (the foot lock and the passing-step start stand in for them);
no cloth simulation (the panels approximate it: the skirt reads as a full A-line skirt); Chen Liang
(`blender/chen.py`) keeps his hand-keyed Walk (his role may change; the same retarget would apply in a day).

Evidence (`docs/screens/v2/people/gait/`, not in git):
- `cycle-<model>-<clip>-{before,after}.png`: side, ¾ and front, 8 frames each, the root moving at the clip's own
  speed over a 25 cm checker (planted feet stay on their square); header: speed, knee range, pelvis / thorax
  rotation, arm swing, step width.
- `chart-<model>-Walk.png`: knee, thigh, pelvis rotation / obliquity, thorax, arm, elbow, head pitch and head
  height over the gait cycle, before vs after, with the normal ranges from the gait literature.
- `seq-<who>.png`: in the game at eye level, before (top) and after (bottom), the camera turning to follow.
- `street-<view>-{before,after}.png`: the same eye-level views of the street, before and after.
- `metrics.md`: the table below.

## Numbers

### Walking, before → after (gait v2; `docs/screens/v2/people/gait/metrics.md`)

Measured on the exported GLBs at the game's clock (`people_gaitlab.py`, imported at 30 fps; left leg; "slide" =
how far the ankle / ball joint travels while within 4 mm of its lowest, so it includes a little heel-and-toe
roll). Healthy adults: knee ≈ 5° at contact to 60–65° in swing, pelvis rise 4–5 cm, obliquity ≈ 8°, arm swing
30–40°, step width 8–12 cm.

| clip | speed m/s | knee | pelvis rise | obliquity | thorax | arm swing | elbow | step | slide |
|---|---|---|---|---|---|---|---|---|---|
| jacket_a Walk, before → after | 1.12 → 1.50 | 17–59° → 9–72° | 8.7 → 4.5 cm | 0 → 14° | 2 → 11° | 26 → 42° | 14–22° → 6–45° | 35 → 9 cm | 162 → 6 mm |
| jacket_b Walk | 1.09 → 1.31 | 17–60° → 9–66° | 8.0 → 2.9 | 0 → 10° | 2 → 11° | 26 → 15° | → 22–36° | 34 → 10 | 157 → 5 |
| western_a Walk | 1.15 → 1.57 | → 9–72° | 7.0 → 4.1 | 0 → 11° | 2 → 10° | 26 → 15° | → 23–34° | 41 → 13 | 166 → 7 |
| western_b Walk | 1.15 → 1.30 | → 9–68° | 7.3 → 2.9 | 0 → 11° | 2 → 17° | 26 → 41° | → 2–37° | 38 → 10 | 166 → 6 |
| gown_a / gown_b Walk | 0.64 → 0.74 / 0.75 | 16–47° → 13–56° | 3.0 → 2.7 | 0 → 6° | 1 → 19° | 10 → 29° | → 8–42° | 35 → 10 | 112 → 5 |
| woman_a Walk (skirt) | 0.61 → 0.71 | 16–52° → 10–59° | 2.2 → 1.5 | 0 → 9° | 1 → 14° | 11 → 9° | → 15–37° | 29 → 7 | 107 → 13 |
| woman_b Walk | 0.70 → 0.83 | 16–60° → 9–65° | 3.9 → 2.2 | 0 → 8° | 2 → 19° | 13 → 25° | → 8–38° | 31 → 8 | 115 → 10 |
| puller_a Pull | 2.0 → 2.4 | 16–79° → 16–82° | 2.1 → 1.9 | 0 → 7° | | | | 36 → 13 | 124 → 5 |
| puller_a PullWalk | 1.25 → 1.5 | | 5.6 → 7.1 | 0 → 7° | | | | 36 → 13 | 154 → 6 |

WalkB (twins): jacket_a 1.56 m/s, jacket_b 1.17, gown_b 0.78. The "before" slide is the 24 fps export bug.

### Foot drift at build time (planted heel / ball pivot, world space with the root moving at the clip speed)

| clip | speed | max drift |
|---|---|---|
| Walk / WalkB: jacket_a | 1.50 / 1.56 m/s | 0.0 / 0.2 mm |
| Walk / WalkB: jacket_b | 1.31 / 1.17 m/s | 0.1 / 0.2 mm |
| Walk: western_a / western_b | 1.57 / 1.30 m/s | 0.1 / 0.3 mm |
| Walk: gown_a / gown_b (WalkB) | 0.74 / 0.75 (0.78) m/s | 1.2 / 1.4 (1.1) mm |
| Walk: woman_a / woman_b | 0.71 / 0.83 m/s | 0.3 / 0.1 mm |
| Pull / PullWalk: puller_a, puller_b | 2.4 / 1.5 m/s | 0.0 / 0.1 mm |

(Before: 6–9 mm, and in the game 10–16 cm because of the frame-rate bug.) Grip centre to the shaft, every frame:
Pull ≤ 0.1 mm, PullWalk ≤ 0.6 mm, PullIdle ≤ 3.8 mm. Legs outside the gown / skirt over the walk cycle (ray test
at each vertex's own height): gown_a 0.0 mm (7 681 vertex-frames), gown_b 0.0 mm (6 553; WalkB 6 404), woman_a
0.0 mm (8 363).

### In the game: planted feet, foot lock off / on (`gait/foot-lock-slide.json`, `__pop.probe`, 30 fps steps)

| case | lock off | lock on |
|---|---|---|
| straight, w8 (western_b), steering slightly | 16 mm | 5 mm |
| straight, w3 (jacket_b) | 7 mm | 7 mm (heel roll; ball 2 mm) |
| U-turn at the east end, w1 (jacket_a), 3.5 rad | 73 mm | ball 0.5 mm; the heel swings 21 mm round it (the pivot) |
| U-turn at the west end, w5 (gown_b), 3.1 rad | 45 mm | 3 mm |

(Max travel of the ankle / ball joint while the clip plants that foot and the joint is within 4 mm of its
lowest; includes a few mm of heel-and-toe roll. The held heading is capped at 25°, then the foot pivots on
its ball, so on a U-turn the heel visibly swings round while the ball stays put.)

### Budgets (`__walk.drawCalls(20)`, 1280×800, measured back to back with `?people=0` and with people)

| view | street only | with people |
|---|---|---|
| start (11, 4.6) looking west | 105 calls / 255k tris | 126 / 489k |
| Louza gate and sentries | 99 / 255k | 109 / 531k |
| Old Xu | 98 / 255k | 102 / 354k |
| south pavement, four walkers close | 104 / 254k | 125 / 568k |
| road looking east, 3 rickshaws | 102 / 255k | 129 / 546k |
| **busiest** (road, 4 rickshaws + 10 walkers placed in view) | 102 / 250k | **137 / 764k** |
| gait v2, 28 Oct (street since rebuilt by others): start | | 122 / 404k (HEAD: 126 / 425k) |
| gait v2, 28 Oct: busiest, all 10 walkers + 4 rickshaws in view | | **141 / 812k** (HEAD: 141 / 752k) |

Limits: ≤ 180 calls, ≤ 900k triangles: met. Frame time in headless Chrome (software-throttled, 120 frames):
36.2 ms without people, 33.3 ms with (no measurable cost; real-GPU feel is Jenny's call).
The brief's "before" (107 / 207k) was taken before the street section's latest rebuild by the other session.

GLBs (meshopt): 374–502 kB each (limit 1.2 MB); after gait v2 (and the people session's faces) 381–561 kB;
13 files ≈ 6.4 MB, fetched only when #/walk mounts the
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

- No start / stop / turn-in-place clips: starts begin on a passing step and the foot lock steps the feet when a
  walker settles or turns on the spot; close up, a stop still reads as the clip slowing into the stand.
- The foot lock runs only within 16 m (mixers are throttled beyond); far walkers still turn with the clip playing.
- No cloth simulation: gowns and the skirt hang from panel bones (rigid segments, a damped lag); the skirt
  reads as a full A-line skirt, a little bell-like from the side. Jackets are rigidly skinned.
- Captured walks carry their actors: 82_11 (the gowns, woman_b) walks with the head a little forward; 82_09
  (western_b) crosses its feet less after the step-width fix but keeps a confident sway.
- The knees land with ≈ 9–15° of flexion (CMU marker joint centres), not the textbook 5°.
- Chen Liang (`chen.py`) keeps his own hand-keyed Walk.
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

## Review, gait v2

An independent reviewer agent read the change twice (code, not my conclusions). Fixed:
- **Foot lock, high:** the eased step after a release and the lift-off fade were no-ops: `reach()` reused the
  caller's scratch vector as its target. It now copies its target first.
- **Foot lock:** the pin frame was a frame old (the root had moved since the last render); walkers out of view
  kept stale pins and stretched a leg when seen again; a stale fade could survive a release step. All fixed.
- **Foot lock, medium (second pass):** holding the landing heading while the knee follows the body twisted
  the foot against the shin on turns (up to ~40° on a gown's long stance). The hold is capped at 25°, past
  which the foot pivots on its ball.
- **Pullers:** the stand (PullIdle) kept the old wide feet, so every stop slid them 13 cm sideways; then 3.5 cm;
  now on the gait's own lines.
- **Build-time guards:** a foot with no stance (or no swing) after contact clean-up raises instead of looping
  forever; a yawed BVH T-pose is reported.
- Not changed: `MOCAP_OVERRIDE` (trial builds) replaces Walk's arguments after the tempo scaling and drops
  WalkB; documented as dev-only.

Found by me while measuring: the 24 fps clip export (the biggest single cause), the step-width warp scaling
about the swaying hips (it dragged planted feet sideways and threw the swing foot out), the gown panels'
first solve (rigid single panels, billowing like a dance dress), and the skirt panels' hinge band.

