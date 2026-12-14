# IN THIS TOWN: Character Reference (locked)

All models are built procedurally by `pipeline/itt_world.py` (`Rig` class), so every episode
rebuilds **identical** characters from code. Do not change a colour, prop or voice without
updating this sheet *and* the code. The rendered sheet is `character_sheet.png`; the
expression guide is `expression_sheet.png`.

**Proportions (all characters, classic R6 style):** legs 1×1×2 studs · torso 2×1×2 · arms 1×1×2 ·
cylinder head r≈0.66 h≈1.22 with rounded bevel · total height ≈5.3 studs (Pike scaled ×1.04).
Faces are geometry (eyes with glint, brows, mouth disk + smile corners, Pike's teeth), driven
per frame for blinks, expressions and lip-sync.

---

## MAIN CAST (appear in EP01)

### MINA OKAFOR · 16 · protagonist
| | |
|---|---|
| **Look** | Dark brown skin `#7a4a2e`. Black curly hair: cap + big high puff + curls, **red band** `#d93a4b`. |
| **Wardrobe** | **Yellow raincoat** `#f6c624` (always, even in sunshine), brown toggles, rolled hood, coat skirt to mid-thigh. Navy jeans `#2c3f6b`, white sneakers. Brown crossbody satchel; **red notebook** on her left hand. |
| **Personality** | Observant, stubborn, dry. Speaks little and precisely. Counts things when anxious. Never lets a detail go. |
| **Voice** | Kokoro `af_heart` (sid 3), speed 1.00, pitch +3%. Calm, low, measured; she never shouts. |
| **Relationships** | Theo: best friend "since always". Lives with her aunt Celeste (unseen). Pike: delivers her mail and knows her far too well. |
| **Secret** | 14 pages are torn out of her notebook. She has noticed before, 14 times. The letters are from herself. |
| **Arc** | Doubt → investigator → the girl who chooses to remember and breaks the loop. |

### THEO LINDQVIST · 16 · best friend / comic relief
| | |
|---|---|
| **Look** | Light skin `#f2c7a5`. Messy **ginger** hair (tufts + fringe) `#c4582a`. **Round black glasses**. |
| **Wardrobe** | **Green hoodie** `#3f9a54` with **orange chest stripe**, white drawstrings, kangaroo pocket. Grey joggers `#8a8f98`, **red sneakers**. **Orange backpack**. |
| **Personality** | Fast talker, jokes when scared, fiercely loyal. Says "okay" twice when panicking. |
| **Voice** | Kokoro `am_puck` (sid 18), speed 1.10. Bright, quick, cracks with nerves. |
| **Relationships** | Mina's shadow and conscience. Thinks Mr. Pike is "a lot". |
| **Secret** | His family "moved here three years ago", but everyone in town says the Lindqvists have always lived on Larkspur Lane. He owns no photo of himself younger than 13. |
| **Arc** | Comic sidekick → the one with the most to lose when the truth comes out. |

### HARLAN PIKE · 64 · the mailman
| | |
|---|---|
| **Look** | Pale skin `#e8b49a`, grey moustache and hair `#7d7d7d`. **The only character with a nose** (deliberate design cue: something about him isn't from Wrenfield). |
| **Wardrobe** | Navy postal **cap** with black brim and brass badge. Light-blue shirt `#8fb3d9`, navy tie, red shoulder patch, brass chest badge, dark belt with brass buckle. Navy trousers, black shoes. Brown **mailbag** on a cross strap. **Walkie-talkie** (S24 onward). |
| **Personality** | Polite, patient, unsettling. Never looks at No. 7½. Smiles one size too wide when he means it. |
| **Voice** | Kokoro `bm_george` (sid 26), speed 0.88, pitch −6%. Warm British baritone, slow, chillingly courteous. |
| **Relationships** | Reports to "the radio" (the Committee). Knows Mina's count. |
| **Secret** | He is the town's **Counter**, and the one who keeps delivering Mina's letters back to her. Jailer and secret ally. |
| **Arc** | Creepy obstacle → reluctant ally → the man who has to choose. |

---

## RECURRING CAST (introduced later, models planned)

### OFFICER DEE ROURKE · 38 · police *(EP03)*
- **Look (planned):** warm olive skin, short black bob, freckles; navy police uniform, silver badge, radio on the shoulder.
- **Personality:** tired, practical, trustworthy, dry humour.
- **Voice (planned):** Kokoro `af_kore` (sid 5), speed 0.95.
- **Secret:** keeps a missing-persons board that is completely empty, and doesn't know why it hurts to look at it. Her brother was removed.

### MAYOR ODESSA VALE · 55 · the voice on the radio *(heard in EP01, seen EP08)*
- **Look (planned):** silver-white updo, emerald blazer, pearl earrings, Town Hall office.
- **Personality:** warm, gracious, in total control.
- **Voice:** Kokoro `bf_isabella` (sid 22), speed 0.92, radio-filtered in EP01 (credited only as "RADIO").
- **Secret:** chairs the Committee that keeps the count at 1,204.

### ROSA DELGADO · 71 · owner, the Lantern Diner *(EP04)*
- **Look (planned):** tan skin, grey braid, cat-eye glasses, pink diner uniform, pencil behind the ear.
- **Personality:** funny, loud, gossipy, kind; remembers everything and tells it as jokes.
- **Voice (planned):** Kokoro `bf_lily` (sid 23), speed 0.92, pitch −4%.
- **Secret:** keeps a list, *People Who Used To Live Here*, on the back of a menu.

---

## Expression set (shared, `EXPRESSIONS` in `itt_world.py`)
`neutral · smile · smirk · focused · suspicious · annoyed · worried · scared · wide`
(`wide` = Pike's too-wide smile with teeth. Use sparingly; it's a story beat.)

## Consistency rules
1. Mina is **never** without the yellow raincoat in season 1.
2. Theo's glasses and backpack are always on.
3. Pike never looks directly at No. 7½. Animate his head away (look at the letters, the road).
4. Voices are fixed by speaker id + speed + pitch above; re-use `pipeline/ep01_data.py::VOICES`.
5. Only Pike has a nose.
