# Character portraits: AI prompts

The select page (`#/select`) shows a portrait at the top of each playable character's card. Until an image exists, the card shows a toned plate with the character's monogram.

## Where the files go

| Character | File | Card accent |
|---|---|---|
| Edward Lyle, British merchant | `public/images/portrait-lyle.jpg` | `#2f3540` (charcoal) |
| Zhou Desheng, rickshaw puller | `public/images/portrait-zhou.jpg` | `#2c4462` (indigo) |
| Bhag Singh, Sikh constable | `public/images/portrait-bhag.jpg` | `#6e5a32` (khaki) |

- **Shape:** portrait, 4:4.6. Generate at 4:5 (for example 1200 × 1500). The card crops from the top, keeping the point at 50% across and 18% down in view.
- **Layout:** keep the head in the upper half of the frame. The bottom 30% sits under a dark gradient with the name over it, so leave plain clothing or background there.
- **Format:** JPEG, about 1200 px wide, under 300 KB.

## Shared style (put at the start of every prompt)

> Painted portrait, chest up, three-quarter view, 1925 Shanghai. Oil on canvas in the manner of a 1920s academic portrait, visible brushwork, muted earth palette with warm sepia light from the left and a soft rim light. Shallow depth of field, a softly blurred Shanghai street behind. Serious, human, unidealised face. Cinematic framing like key art for a narrative game. Vertical 4:5.

**Negative:** text, letters, signage, logos, watermark, modern clothing, anime, cartoon, caricature, exaggerated ethnic features, glossy skin, fantasy costume, weapons drawn, smiling for the camera.

Use the same model, seed range and style reference image for all three, so the portraits read as a set.

## Edward Lyle (C1)

> [shared style] A 38-year-old English cotton merchant from Manchester who has lived in Shanghai since 1912. Clean-shaven, fair skin slightly weathered, short brown hair parted at the side under a black bowler hat. Dark charcoal three-piece lounge suit, stiff white collar, plain dark tie, watch chain. Composed and a little tired, the look of a man used to being listened to. Behind him, blurred: an office window over Nanking Road, grey morning light. Cool charcoal and slate tones.

## Zhou Desheng (C2)

> [shared style] A 31-year-old Chinese rickshaw puller from northern Jiangsu, working in Shanghai since 1919. Lean, wiry build, sunburnt face, short cropped black hair, a few days' stubble, a wide woven straw hat pushed back. Faded indigo-blue cotton jacket with knotted cloth buttons, worn and patched, a towel over one shoulder. Alert, wary eyes, a man counting the day's fares against the rent. Behind him, blurred: the shafts of his rickshaw and the busy street. Indigo and dusty ochre tones.

## Bhag Singh (C3)

> [shared style] A 27-year-old Sikh police constable of the Shanghai Municipal Police in 1925, from a village near Amritsar, Punjab. Full dark beard neatly tied, a tall red turban, khaki uniform tunic with a high collar and brass buttons, leather cross-belt. Upright, disciplined bearing; his expression is guarded, not heroic. Behind him, blurred: the arcaded front of a brick police station. Khaki, warm brown and a single accent of turban red.

## Credit on the site

The three portraits were added on 2026-12-03 from separate AI-generated images that Jenny made from these prompts. Each is cropped to 4:5 above the generated caption text and saved at 800 × 1000 (Lyle's is enlarged from 614 px wide). In Lyle's image, a hanging scroll of garbled Chinese characters on the wall behind him was painted out with the plain wall beside it. The select page has a credit line under the cards, and About has a ground rule saying they are AI-generated and do not show real people (rule 8 in `HANDOFF.md`). The tool that made them still needs to be named.
