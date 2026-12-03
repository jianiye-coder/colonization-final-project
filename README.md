# Nanking Road, 30 May 1925

**One City. Different Laws. Unequal Worlds.**

A browser-based 3D historical narrative set on Nanking Road in Shanghai's International Settlement on 30 May 1925. Experience the same afternoon as rickshaw puller Zhou Desheng, Sikh constable Bhag Singh, and British merchant Edward Lyle. The characters are fictional composites within a documented historical setting.

## Run locally

```bash
npm ci
npm run dev
```

```bash
npm run build
npm run preview
```

The production site is generated in `dist/`. Vite uses a relative asset base.

## Play

Choose an identity at `#/select`. Walk with WASD, look with the mouse, press E to interact, and use the displayed number keys for choices. Escape releases the mouse.

Each identity has morning encounters, a midday decision, the afternoon outside Louza Police Station, and an aftermath. The shooting is conveyed through sound, followed by historical photographs and a memorial. At `#/record`, compare your memories with three fictional composite records: a police report, a foreign newspaper, and a Chinese newspaper.

Read historical references at `#/sources` and project information at `#/about`.

## Project map

- `src/walk/`: first-person scene, characters, and the three playable days (`day.ts`, `bhag.ts`, `lyle.ts`).
- `src/record/records.ts`: memories and composite records affected by choices.
- `src/pages/`: landing, identities, records, sources, and supporting pages.
- `src/content/`: character information, references, and shared page text.
- `public/models/`: game-ready GLB assets; `public/images/`: images used in the experience.
- `blender/`: asset-generation scripts. `blender/native/`: the native Blender Chen Liang modeling workflow.
- `assets-src/native_human/chen_liang_look.blend`: editable high-resolution character source; separate from the model currently used in the game.
- `docs/HANDOFF.md`: detailed project status, workflows, and known issues.
- `docs/research/`: historical research and image-source records.

The older top-down prototype remains in `src/game/` and related legacy content. Historical references and asset acknowledgements should be checked before public release.
