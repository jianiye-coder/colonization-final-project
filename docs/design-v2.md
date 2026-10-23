# Whose Shanghai? Design v2: first person, real people, a street you could have walked

Status: draft for review, 2026-10-23.

Jenny's direction, in her words:
- "Make every building more refined, built in Blender, more faithful: shikumen and the Bund as they were."
- "The story is boring now."
- "The little figures have no faces, they don't look like real people. I don't like these dolls, I want real people."
- "Make the view the first person of the person walking, not this overview of the whole city."

Decisions she has made (2026-10-23):
- **Story:** "one student, three lives".
- **The shooting:** shown with restraint.
- **People:** "cinematic realism" (MakeHuman bodies and faces, film-like materials, not pore-level photoreal).

Research for this design is in `docs/research/architecture-1925.md`, with 25 reference images in `docs/research/refs/`. Two of the images were taken outside Louza Station on 30 May 1925.

---

## 1. Story: one student, three lives

### Why the current story bores

- You walk to three people and read Q&A menus.
- Then a modal window narrates the afternoon to you.
- Nothing ever *happens in the street*. There are no stakes you can feel, no time pressure, and no person whose fate you care about.

### The fix

A single composite character, **Chen Liang (陈良)**, ties the three lives together. He is 19 and a student at **Shanghai University (上海大学)**. Students from this university were prominent among the street speakers in May 1925. That is a fact for the archive; Chen is fiction. He is the younger brother of Mr. Chen, the comprador's clerk.

- Each identity meets Chen Liang at a different moment of the same day.
- Each identity's legal position decides what they can do *for* him or *to* him.
- The afternoon is **staged live in the street**, in first person, with a clock.
- The historical frame never changes: the arrests, the crowd at Louza, Everson's order and the volley. What changes is where you are standing and what you could do.

### Beats

| | Morning (free walk, ~4 min) | Noon (one decision, ~2 min) | Afternoon, live (~5 min, clock 14:45 → 15:40) | After (archive) |
|---|---|---|---|---|
| **Zhou Desheng, rickshaw puller** | Chen Liang hires you. He slides a bundle of handbills under the seat. Fares are thin because of the mill strike. | Bhag Singh is stopping rickshaws at Chekiang Road. **Hide the bundle, hand it over, or throw it in a lane.** Each choice has a cost: a fine against your licence, Chen's trust, the day's rent. | Chen Liang stands on a crate and speaks. Police drag speakers to Louza. The crowd carries you to the gate. Choices are physical: stay, pull out, carry someone. | Rent unpaid; the strike. Your account survives only in Chinese papers. |
| **Edward Lyle, merchant** | The comprador says the cotton orders are stalling. Mr. Chen asks for the afternoon off: his brother is "out with the students". | Louza Station rings the firm: a student named Chen gave the firm as his brother's employer. **Vouch for him (a ratepayer's word), stay out of it, or ask the sergeant to "teach him a lesson".** | From the office window, then the pavement: you can walk where others are stopped. You see the arrest you did or didn't prevent. | You write to the Council or you don't. Your account reaches the foreign press. |
| **Bhag Singh, constable** | Traffic duty. The sergeant: "Search rickshaws for seditious handbills." | You stop Zhou's rickshaw with Chen Liang in it. **Search properly, wave it through, or take only the passenger's name.** Your sergeant is watching. | You are ordered to arrest speakers, and Chen Liang is one of them. Then you are given a rifle and a place in the line. At the gate, on Everson's order: fire, or lower the rifle. *(The volley happens either way.)* | Your statement is typed into the file in another man's English. |

### Chen Liang's fate

He is the same in every playthrough:
- He is **wounded and taken to hospital**.
- His name appears in a Chinese newspaper's list.
- It does not appear in the Council's report.

The ending compares the three records ("who shapes how it is remembered") instead of awarding a score.

### The shooting, with restraint

Play it in this order:
1. Everson's warning.
2. Two seconds of silence.
3. The volley as sound, with a camera flinch.
4. The crowd breaks and runs past you.
5. People fall at a distance, with no blood and no close-ups.
6. The image desaturates and fades into the archive card A06 with the historical text.

### Writing rules

These still hold:
- Every line is tagged fact / interpretation / fiction.
- The composites are labelled.
- Everson is the only real person shown, and only in the documented act.

---

## 2. Camera and controls: first person

- **Eye height:**
  - Zhou 1.58 m (he leans into the shafts while pulling, 1.64 m standing).
  - Lyle 1.70 m.
  - Bhag Singh 1.74 m.
- **Field of view:** vertical fov 58°, about 90° horizontal at 16:9. Near plane 0.05 m, far 600 m. Use a logarithmic depth buffer only if z-fighting appears (playbook: depth precision).
- **Desktop:**
  - Click once to lock the pointer. The mouse looks around, with pitch limited to ±75°.
  - WASD to walk at 1.4 m/s, Shift to hurry at 2.6 m/s.
  - E to interact, Esc to release the pointer or close a panel.
- **Head-bob:** 2 cm vertical and 1 cm lateral at step frequency. Off when `prefers-reduced-motion` is set.
- **What you see of yourself:**
  - Zhou: hands on the shaft ends, with the shafts running out of frame bottom-left and bottom-right, and the rickshaw's weight felt as slower turning. The empty cart is behind you; a passenger is visible if you look back.
  - Lyle: shirt cuff and a cane when you look down.
  - Bhag Singh: khaki sleeves, and the rifle in the afternoon line.
  - Hands come from the identity's hero mesh, with the head hidden, rendered on a separate layer so they never clip into walls.
- **Interaction:**
  - A small centre reticle.
  - Looking at a person within 2.5 m shows a quiet prompt ("E · Speak to Old Xu").
  - Dialogue appears as cinematic subtitles at the bottom. The option list rises from the lower third. The world keeps moving, so dialogue doesn't pause the street.
- **Scripted moments:**
  - The camera is never yanked. A gentle look-at nudge (≤ 25°/s) is used only for the arrest and the order.
  - During the volley the player is held for 6 s by the crowd surge.
- **Phone (Phase 3):** drag to look and a left-thumb joystick. Keep a tap-to-read archive mode.

---

## 3. The street, at true scale

### Layout

The street is laid out in metres, west → east, along +x:

| Section | Length | Contents |
|---|---|---|
| A. Louza frontage | 60 m | **Gate piers + railing + forecourt**, the arcaded station block set back about 12 m with its central tower, and the Dong Chong Cycle & Motor shop next to the gate (from the 30 May 1925 photos). Shophouses either side. |
| B. Shophouse run | 90 m | The **shikumen lane mouth** (过街楼 arch with a name plaque, a glimpse of a black-door lane). |
| C. Chekiang Road junction | 40 m | **Sincere (north-west corner, 摩星塔 tower)** facing **Wing On (south-west corner, 绮云阁)**. Sun Sun next to Sincere, under scaffolding. Tram stop. |
| D. East run | 60 m | Ends where the street **opens onto the Bund**: the Palace Hotel (red brick with white bands) on the south corner, the old Sassoon block on the north, and the river and ships as backdrop. |

### Street section

- 18 m between façades.
- 3 m pavements with granite kerbs.
- Two metre-gauge tram tracks in a wood-block centre strip.
- Wooden poles with crossarms, porcelain insulators and criss-crossing wires.
- Tram span-wires.
- Gooseneck bracket lamps.
- No street trees.

### Compression

The real distance from Louza to the Bund is roughly 1.2 km. Here it is about 250 m, and this is disclosed on the Places card. Everything else is at true scale.

### Signage

This is the single biggest authenticity cue (research §1):
- Long white cloth banners with black characters (大減價 …).
- 竖招牌 signboards on brackets.
- Fascia characters.
- A few English letter signs ("DONG CHONG CYCLE & MOTOR Co.", "THE SINCERE CO. LTD.").

**Open question 1:** period-accurate Chinese in-world, against Jenny's "all English".

### Building method (Blender, scripted, GLB)

This follows the playbook pipeline:
- One script per kit, `blender/street_*.py`.
- Previews and a contact sheet are rendered and **looked at** before integration.
- Meshopt compression.

**The kit:**
1. **Shophouse kit**, 3 variants: a timber shopfront with fretwork valance (挂落) and shutter boards; an upper floor as a timber balcony with lattice, or stucco with sash windows and canvas window-awnings; a pitched grey-tile roof; a stucco parapet-gable with scrolls.
2. **Western commercial block kit:** stucco or 汰石子 render, cornice, cast-iron balconies.
3. **Sincere corner and Wing On corner:**
   - Ground and first floor in detail: arcade, Ionic doors, display glass, canopy valance with lettering.
   - Upper floors as cleaner mass.
   - The towers as skyline anchors.
4. **Louza frontage:** as in section A above.
5. **Shikumen lane mouth:** the 过街楼 arch, the plaque "□□里 民國□年", grey brick with red bands, a black lacquered door in a stone frame with a carved head, and brass rings.
6. **Signage pack:** banners, boards and fascia lettering, rendered from text in Blender, or as a canvas atlas if Chinese text renders badly in Blender (playbook: CJK text ≈ 0.37×).
7. **Overhead layer:** poles, insulators, wires as thin tubes, lamps.
8. **Tram set:** a Brush four-wheel motor car with trolley pole, a centre-entrance trailer and a stop shelter. Livery is dark green and cream, marked [uncertain].
9. **Street props:** rickshaws (public ones yellow, [uncertain]), a wheelbarrow, a hand-cart, bollards and round iron manhole covers.
10. **Bund backdrop:** a low-poly Palace Hotel, the Sassoon block, a river plane, and ship and sampan cards.

**Materials:**
- Tileable 1k textures, baked or painted procedurally in Blender: brick (grey with red bands, red Flemish), stucco, weathered timber, grey tile, wood block, granite.
- A trim sheet for mouldings.
- Vertex AO.
- Shared across all buildings: ≤ 12 materials for the whole street.

---

## 4. Real people (cinematic realism)

### Pipeline

The playbook pipeline (`references/blender-pipeline.md`), proven on Leafboat's rower:

- **Body and face:** MPFB 2 in Blender 5.2, using macro sliders for gender, age, weight, muscle, height and proportions, the race blend (asian / caucasian / african), and face targets.
  - Every character is a new composite face. No real person is reproduced; Everson is generic.
- **Skin:** MakeHuman CC0 skins (`young_asian_male`, `middleage_asian_male`, `young_caucasian_male`, `middleage_caucasian_male`). The Punjabi complexion is a tinted blend [art choice].
  - Diffuse ≤ 1024², a mild roughness map.
  - A subsurface-like warm wrap term in the shader, not real SSS.
- **Eyes:** MH `high-poly` eyes with their materials, plus a specular highlight.
- **Brows and lashes:** MH CC0 eyebrows and eyelashes (alpha cards, alpha-tested).
- **Hair:** MH CC0 `short01–04`, recoloured and reshaped, or hand-built hair caps for the queue-less 1925 cuts.
- **Facial hair:** hand-modelled. Bhag Singh has a full beard; Rowe has a moustache.
- **Clothes:**
  - Lyle: an MH `male_elegantsuit01` retailored (tussore suit), plus a hand-built boater.
  - Students and Mr. Chen: a 长衫 (long gown) cut from the body and extended, then cloth-simmed and baked.
  - Zhou: a 短打 jacket and rolled trousers.
  - Bhag Singh: a khaki tunic, puttees and a red turban.
  - Sergeant Rowe and Inspector Everson: dark uniform, peaked cap, Sam Browne belt and boots.
  - Weave normal map ≤ 512².
- **Rig and animation:** the MPFB `game_engine` rig. Clips are hand-keyed in Blender and baked:
  - `Walk`, `Idle`, `Talk` (gesture loop), `Listen`, `Point`, `RaiseFist`, `Shout`, `PullRickshaw`, `Flinch`, `Run`.
  - Face: MPFB expression targets baked to morph targets for jaw-open, smile, frown and blink. Visemes are driven by subtitle timing (simple jaw-flap with random accents).
  - Playbook rule: one clip at full weight, baked transitions, hysteresis.
- **Budget per hero:**
  - ≤ 30k triangles, 2–3 materials (skin+eyes, cloth, hair), GLB ≤ 2 MB after meshopt + webp textures.
  - About 10 heroes in total: Chen Liang, Mr. Chen, Old Xu, Rowe, Everson, Lyle, Zhou and Bhag Singh as NPCs in each other's stories, plus a student speaker and a shop assistant.

### The crowd

About 120 people at the gate. The near crowd matters most in first person.

- **12 crowd "actors"**, built at MPFB proxy level (`male_generic` proxy, ~3–5k triangles each), with 4 garment and colour variants each and shared atlas textures.
- **Animation without per-person skeletons:** 3 baked loops (Shout, Sway, Push) as **vertex animation textures**, drawn as `InstancedMesh` with a time offset per instance. That costs 12 draw calls for everyone.
- **LOD:** the 10 nearest crowd members (≤ 6 m) are swapped for full hero-quality skinned people from a pool of 6.

---

## 5. Systems

- **Beat timeline (`src/story/`):** time- and trigger-driven beats (`at: '15:12'`, `when: near('gate', 8)`).
  - Each beat can move NPCs along paths, play a clip, show subtitles, offer a choice, or set flags.
  - Choices are written into the same `completed` record the Compare page already reads.
- **Subtitles:**
  - Speaker name plus a line, with the fact/interpretation/fiction tag on hover.
  - Voice in Phase 3 (Kokoro, local, free, per the playbook).
- **Audio (Phase 3, off until first click):** street murmur, tram bell, crowd swell, volley, silence.

---

## 6. Performance budget (laptop-smooth)

- **Draw calls:** ≤ 300 at the gate crowd view and ≤ 200 on an empty street.
- **Triangles:** ≤ 1.5 M visible.
- **GPU textures:** ≤ 150 MB. **First load:** ≤ 15 MB, with the street streamed in two chunks.
- **Quality:** `PerformanceMonitor` tiers (DPR, AO, shadow map size, crowd LOD distance). Headless runs are pinned to high.
- **Fallbacks:** an error boundary and `?webgl=0`, which fall back to archive mode.

---

## 7. Phases

### Phase 1: the vertical slice (does it feel real?)

Scope:
- The first-person controller.
- **Section A only**, 60 m around the Louza gate: gate piers and railing, Dong Chong shop, the arcaded station block with tower, 2 shophouse variants, signage pack v1, the overhead layer, and wood-block road plus kerbs.
- **One real person: Chen Liang**, with Idle, Talk, Walk and RaiseFist, and blink plus jaw.
- **One live beat:** Chen Liang on a crate making a speech in subtitles, 12 low-poly listeners (static poses), and a constable walking up to arrest him.

Acceptance:
- **Photo-match:** an eye-level frame reproducing the angle of `refs/nanking-rd-1925-05-30.jpg` (the station gate and the Dong Chong shop), shown side by side.
- **Close-up of Chen Liang's face** at 1.2 m in daylight, and at 4 m in the crowd.
- Draw calls ≤ 150 and triangles ≤ 600k in the slice. `tsc`, build and console all clean.
- An asset contact sheet for every Blender asset (front, three-quarter, eye level).

### Phase 2: the whole street and all the people

- Sections B–D: the shikumen lane, Sincere and Wing On with towers, the tram set, and the Bund backdrop.
- All hero humans.
- The crowd system with VAT and LOD.
- **Zhou's whole day**, playable end to end.

### Phase 3: the other two lives, voice and polish

- Lyle's and Bhag Singh's days.
- Voice and ambience.
- Phone controls.
- Comparison and ending updated to Chen Liang's three records.

Retired: the top-down camera, the cut-section south side, the figurine people, and the modal-only scenario. The text archive, Compare, Sources and Essay stay.

---

## 8. Open questions (with defaults)

1. **In-world signage language:** period Chinese (with an English gloss when you look at it) or all English? *Default: period Chinese in-world, all UI and dialogue in English.*
2. **Chen Liang's fate:** wounded and surviving, or ambiguous? *Default: wounded, survives; the record omits him.*
3. **Voice acting:** Kokoro English voices, or subtitles only? *Default: subtitles in Phases 1–2, voice in Phase 3.*
4. **Banner slogans at the gate:** documented 1925 slogans (Chinese, glossed), or blank? *Default: documented slogans, glossed, with sources on a card.*
