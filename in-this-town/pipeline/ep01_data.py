"""IN THIS TOWN — Episode 01 "Seven and a Half": script, casting and shot list.

Pure data (no bpy). Times in seconds. Shot durations are minimums: the
timeline builder (make_audio.py) stretches a shot if its dialogue runs long,
then writes timeline.json, which the renderer and editor read.
"""

EPISODE = {
    "number": 1,
    "code": "EP01",
    "title": "Seven and a Half",
    "fps": 30,
    "width": 1080,
    "height": 1920,
}

# Kokoro v1.0 speaker ids (see characters.md for casting notes)
VOICES = {
    "mina":  {"sid": 3,  "speed": 1.00, "pitch": 1.03, "name": "MINA"},   # af_heart
    "theo":  {"sid": 18, "speed": 1.10, "pitch": 1.00, "name": "THEO"},   # am_puck
    "pike":  {"sid": 26, "speed": 0.88, "pitch": 0.94, "name": "MR. PIKE"},  # bm_george
    "radio": {"sid": 22, "speed": 0.92, "pitch": 0.97, "name": "RADIO"},  # bf_isabella
}

# id: (speaker, subtitle text, text sent to TTS)
LINES = {
    "theo_pizza":   ("theo", "—and I'm telling you, the cafeteria pizza is legally a cracker.",
                     "And I'm telling you, the cafeteria pizza is legally a cracker."),
    "mina_theo":    ("mina", "Theo.", "Theo."),
    "theo_sad":     ("theo", "Okay. A sad cracker.", "Okay. A sad cracker."),
    "mina_count":   ("mina", "Count the houses.", "Count the houses."),
    "theo_count":   ("theo", "One, two, three... eight. Wow. Riveting.",
                     "One, two, three... eight. Wow. Riveting."),
    "mina_seven":   ("mina", "Seven... then this one. Then eight.",
                     "Seven... then this one. Then eight."),
    "theo_always":  ("theo", "That's... always been there. Right?",
                     "That's... always been there. Right?"),
    "mina_never":   ("mina", "I've walked this street every day for six years. It has never been there.",
                     "I've walked this street every day for six years. It has never been there."),
    "mina_pike":    ("mina", "Mr. Pike! Who lives there?", "Mister Pike! Who lives there?"),
    "pike_nobody":  ("pike", "Nobody you'd want to meet.", "Nobody you'd want to meet."),
    "pike_school":  ("pike", "Off to school now.", "Off to school now."),
    "theo_normal":  ("theo", "Cool. Totally normal. Very normal mailman.", "Cool. Totally normal. Very normal mailman."),
    "theo_mail":    ("theo", "Mina, you can't just open people's mail—",
                     "Mina, you can't just open people's mail!"),
    "theo_name":    ("theo", "Why does it have your name on it?", "Why does it have your name on it?"),
    "mina_hand":    ("mina", "That's... my handwriting.", "That's... my handwriting."),
    "theo_leave":   ("theo", "Okay. Okay. We're leaving. We are LEAVING.",
                     "Okay. Okay. We're leaving. We are leaving!"),
    "pike_again":   ("pike", "She's noticed again.", "She's noticed again."),
    "radio_times":  ("radio", "How many times is that now?", "How many times is that now?"),
    "pike_14":      ("pike", "Fourteen.", "Fourteen."),
}

# Shot list. set: night/day/card. lines: (line_id, offset_s). sfx: (cue, offset_s)
SHOTS = [
    {"id": "S01", "set": "night", "dur": 3.2, "desc": "HOOK. Low angle, clock tower at night. Minute hand clicks to 3:03. One dull bell.",
     "sfx": [("clock_tick", 0.4), ("clock_tick", 1.0), ("clock_clunk", 1.5), ("bell_wrong", 1.55)]},
    {"id": "S02", "set": "night", "dur": 5.2, "desc": "Larkspur Lane, wide. Streetlights die one by one toward camera. In the dark, a narrow house rises from the ground between No.7 and No.8.",
     "sfx": [("light_pop", 0.5), ("light_pop", 0.95), ("light_pop", 1.4), ("light_pop", 1.85), ("rumble", 2.1), ("riser", 3.2)]},
    {"id": "S03", "set": "card", "dur": 2.4, "desc": "Title card: IN THIS TOWN (glitch in).",
     "sfx": [("title_hit", 0.0)]},
    {"id": "S04", "set": "day", "dur": 3.4, "desc": "Morning. Push-in on the town sign: WELCOME TO WRENFIELD — Nothing Ever Changes Here.",
     "sfx": [("birds", 0.0)]},
    {"id": "S05", "set": "day", "dur": 4.0, "desc": "Side tracking shot. Mina and Theo walk along Larkspur Lane. Mina stops dead.",
     "lines": [("theo_pizza", 0.2), ("mina_theo", 3.55)]},
    {"id": "S06", "set": "day", "dur": 2.2, "desc": "Two-shot: Theo turns back, shrugs.",
     "lines": [("theo_sad", 0.1)]},
    {"id": "S07", "set": "day", "dur": 1.8, "desc": "Close-up Mina, eyes fixed on the houses.",
     "lines": [("mina_count", 0.25)]},
    {"id": "S08", "set": "day", "dur": 3.6, "desc": "Over-the-shoulder from behind the kids; camera pans along the house fronts as Theo counts.",
     "lines": [("theo_count", 0.2)]},
    {"id": "S09", "set": "day", "dur": 2.8, "desc": "Medium on Mina. She points: Seven... this one... eight.",
     "lines": [("mina_seven", 0.15)]},
    {"id": "S10", "set": "day", "dur": 3.0, "desc": "REVEAL. Slow low-angle push-in on the narrow faded-blue house. Door plaque: 7½.",
     "sfx": [("sting_low", 0.1)]},
    {"id": "S11", "set": "day", "dur": 2.6, "desc": "Close-up Theo, unsure.",
     "lines": [("theo_always", 0.15)]},
    {"id": "S12", "set": "day", "dur": 4.6, "desc": "Close-up Mina, quiet certainty.",
     "lines": [("mina_never", 0.15)]},
    {"id": "S13", "set": "day", "dur": 4.4, "desc": "Wide. Mr. Pike walks in, drops a letter into the 7½ mailbox without looking at the house. Mina calls out.",
     "lines": [("mina_pike", 2.9)], "sfx": [("mailbox", 2.7)]},
    {"id": "S14", "set": "day", "dur": 3.9, "desc": "Close on Pike, back to the kids. He answers without turning... then turns, smile far too wide.",
     "lines": [("pike_nobody", 0.2), ("pike_school", 2.4)], "sfx": [("sting_soft", 2.2)]},
    {"id": "S15", "set": "day", "dur": 3.0, "desc": "Two-shot, kids watch Pike walk away.",
     "lines": [("theo_normal", 0.3)]},
    {"id": "S16", "set": "day", "dur": 3.4, "desc": "Mina marches to the mailbox and pulls it open. Theo protests.",
     "lines": [("theo_mail", 0.3)], "sfx": [("mailbox_open", 2.3)]},
    {"id": "S17", "set": "day", "dur": 2.4, "desc": "INSERT. The envelope: Mina Okafor, 7½ Larkspur Lane.",
     "sfx": [("paper", 0.1), ("sting_soft", 0.3)]},
    {"id": "S18", "set": "day", "dur": 2.4, "desc": "Close-up Theo over Mina's shoulder.",
     "lines": [("theo_name", 0.2)]},
    {"id": "S19", "set": "day", "dur": 3.2, "desc": "The porch light SNAPS on. The door creaks open a few inches onto darkness.",
     "sfx": [("light_on", 0.4), ("door_creak", 1.1)]},
    {"id": "S20", "set": "day", "dur": 2.2, "desc": "Both kids frozen. Mina tears the envelope open.",
     "sfx": [("paper_tear", 0.9)]},
    {"id": "S21", "set": "day", "dur": 3.0, "desc": "INSERT. The note: STOP COUNTING. You did this last time too. — M",
     "sfx": [("sting_hit", 0.2)]},
    {"id": "S22", "set": "day", "dur": 2.6, "desc": "Close-up Mina, horrified.",
     "lines": [("mina_hand", 0.2)]},
    {"id": "S23", "set": "day", "dur": 3.2, "desc": "Theo grabs her arm, pulls her away. Behind them the door SLAMS and the light dies.",
     "lines": [("theo_leave", 0.1)], "sfx": [("door_slam", 2.4)]},
    {"id": "S24", "set": "day", "dur": 6.6, "desc": "Around the corner. Pike by his mail truck, walkie-talkie raised.",
     "lines": [("pike_again", 0.5), ("radio_times", 2.6), ("pike_14", 5.0)], "sfx": [("radio_click", 0.3), ("radio_click", 2.4), ("radio_click", 4.4)]},
    {"id": "S25", "set": "day", "dur": 3.4, "desc": "Clock tower in broad daylight. Its hands read 3:03. Push in. One bell. Smash to black.",
     "sfx": [("bell_wrong", 1.4)]},
    {"id": "S26", "set": "card", "dur": 3.6, "desc": "End card: IN THIS TOWN — Next: Episode 02 \"The Fourteenth Time\".",
     "sfx": [("end_hit", 0.0)]},
]

CUSTOM_LEXICON = """theo θ ˈ i O
mina m ˈ i n ə
okafor O k ˈ ɑ f ɔ ɹ
wrenfield ɹ ˈ ɛ n f ˌ i l d
that's ð ˈ æ t s
people's p ˈ i p ᵊ l z
"""
