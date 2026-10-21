# Whose Shanghai?

**One City. Different Laws. Unequal Worlds.**

This is a browser-based 3D historical narrative set on Nanking Road, Shanghai International Settlement, on 30 May 1925. You live the same afternoon as a British merchant, a rickshaw puller and a Sikh police constable. NPCs treat you differently depending on who you are, some choices are locked for your identity (with the reason shown), and a different court is waiting for each of you. The archive cards you unlock come with sources.

```bash
npm install
npm run dev
```

## How it plays

1. **Choose an identity** (`#/select`): C1 Edward Lyle, C2 Zhou Desheng or C3 Bhag Singh. All three are composite characters.
2. **Morning on Nanking Road** (`#/street`): walk with WASD, the arrow keys or a click. Press E to talk to Old Xu (street vendor), Sergeant Rowe (police) and Mr. Chen (comprador's clerk). Each NPC has identity-specific greetings, attitudes and replies, and some questions are locked for some identities.
3. **Afternoon**: the crowd gathers at Louza Police Station, and walking there opens Scenario 01. You make your path through it, the historical record is shown, and then you get an aftermath choice. Each identity has one open option and two locked ones.
4. **Compare** (`#/compare`) unlocks a column per completed identity. The **Ending** (`#/ending`) unlocks after two identities.
5. If you'd rather not walk, use the **People** button in the HUD. **Sources** (`#/sources`) lets you read the whole archive without playing.

## Content (edit without touching code)

| File | What |
|---|---|
| `src/content/characters.json` | Playable and locked identities |
| `src/content/npcs.json` | NPCs, positions and dialogue trees (`for` = identities that can ask; `locked` = the reason shown to the others) |
| `src/content/scenario.json` | Scenario 01: shared frame, a per-identity branching path, the historical record, aftermath options |
| `src/content/artifacts.json` | Archive cards, each with a source and a fact/interpretation tag |
| `src/content/places.json` | Places (in the street, or archive-only) |
| `src/content/compare.json` | The comparison grid |
| `src/content/pages.json` | Landing, ending, essay and about text |

Every piece of narrative carries a `tag`: `fact`, `interpretation` or `fiction`.

## Code map

- `src/game/`: the R3F scene (`World` street and buildings, `Player` controller and camera, `Npcs`, `Life` traffic, tram and crowd, `textures` canvas-drawn façades and signs)
- `src/ui/`: HUD, dialogue, scenario, archive drawer
- `src/lib/`: typed content loader, zustand store (persisted to localStorage), shared nav state
- `src/pages/`: landing, select, compare, ending, essay, sources, about

## Before publishing

Check the historical claims on each archive card against the cited works, especially casualty figures, dates and police ranks. Add images from Virtual Shanghai or HPC Bristol only once their licences are confirmed.
