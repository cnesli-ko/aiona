"""AIONA kanal kimliği: nöromimari. Mekanlar beynini nasıl etkiler? Nes'in (mimar) bakış açısıyla."""

IDENTITY = """AIONA is a neuroarchitecture channel created by an architect: how spaces shape your brain, mood and sleep.
Slogan: "Where dreams become spaces."
Pillars: (1) neuroarchitecture explained simply and accurately, (2) sleep: calm spaces designed around sleep science,
(3) occasional 'your brain is being tricked' perception hooks (liminal spaces, illusions of scale, wayfinding),
always explained with real science, never conspiracy or simulation-theory claims presented as fact.
Visual identity: photorealistic, first-person, high-end editorial architecture photography, ONE professional colour
grade per video, calm and premium, never creepy or horror.
SCIENCE RULE: only well-established findings (e.g. ceiling height and abstract thinking, views of nature and stress
recovery, blue light and melatonin, prospect-refuge, biophilic design, daylight and circadian rhythm, curved vs sharp
forms). Never invent numbers, studies, researchers or quotes. If unsure, phrase it as 'research suggests' and keep it general."""

# Günde 2 Short: 16:00 her zaman BRAIN (bilgi), 01:00 diğerlerinden biri
SERIES = {
    "BRAIN": dict(weight=0, mode="facts", images=6, ambience="",
        brief="Neuroarchitecture Short in an architect's voice: ONE surprising, true idea about how a space affects the "
              "brain, explained in 5-6 short on-screen sentences, ending with a practical tip the viewer can apply at home. "
              "Example titles: Your Ceiling Height Changes How You Think; Why Hospital Rooms Are This Color; "
              "3 Bedroom Mistakes That Ruin Your Sleep; Why Round Rooms Feel Safer; This Is Why You Can't Focus at Home."),
    "MIND TRICKS": dict(weight=45, mode="facts", images=6, ambience="",
        brief="'Your brain is being tricked' Short: an architectural perception phenomenon explained with real science "
              "(why liminal spaces feel like dreams, forced perspective, why long corridors feel endless, why some rooms "
              "feel bigger, déjà vu in buildings, Matrix-like feeling of empty malls). Curiosity hook first, explanation after. "
              "Example titles: Why Empty Hallways Feel Like a Dream; This Room Is Lying to Your Brain; The Matrix Feeling Explained."),
    "SLEEP SPACES": dict(weight=35, mode="facts", images=5, ambience="",
        brief="Short about designing a bedroom for better sleep, each image a calm realistic bedroom detail, each overlay one "
              "science-based tip (darkness, temperature, colour, clutter, light direction). Example titles: Design Your Room for "
              "Deep Sleep; The Perfect Sleep Room According to Science."),
    "PORTALS": dict(weight=20, mode="portals", images=6, ambience="",
        brief="15-30s Short: the camera passes through thresholds into 6 calm dream spaces; last returns to first. "
              "Hook: Watch Until the End to Fall Into a Dream."),
}

LAUNCH_UNTIL = "2000-01-01"   # lansman dönemi bitti
LAUNCH_WEIGHTS = {}

# Profesyonel renk paletleri: her biri görsel tarifi + FFmpeg renk düzenlemesi (grade)
PALETTES = [
    dict(name="Nocturne",  prompt="deep midnight navy, slate blue and soft moonlit silver, low-key cinematic lighting",
         grade="colorbalance=rs=-0.05:bs=0.07:rm=-0.03:bm=0.04,eq=saturation=0.80:contrast=1.04"),
    dict(name="Ember",     prompt="warm amber, honey and smoked oak tones, low candle-like practical lights",
         grade="colorbalance=rs=0.06:gs=0.02:bs=-0.06:rh=0.03,eq=saturation=0.88:contrast=1.03"),
    dict(name="Fog",       prompt="muted warm greys, bone white and limestone, soft overcast diffused light",
         grade="eq=saturation=0.70:contrast=0.96:brightness=0.01,colorbalance=rh=0.02:bh=-0.01"),
    dict(name="Moss",      prompt="desaturated sage, moss and olive greens with natural linen, misty daylight",
         grade="colorbalance=gs=0.04:rs=-0.02:bs=-0.02,eq=saturation=0.78:contrast=1.02"),
    dict(name="Dusk",      prompt="dusty mauve, muted lavender and warm taupe at blue hour, gentle gradient light",
         grade="colorbalance=rs=0.03:bs=0.05:gm=-0.03,eq=saturation=0.80:contrast=1.02"),
    dict(name="Terra",     prompt="terracotta, clay and sand tones, low golden-hour sun through linen",
         grade="colorbalance=rs=0.05:gs=0.01:bs=-0.05:rm=0.02,eq=saturation=0.85:contrast=1.03"),
    dict(name="Tide",      prompt="muted teal, deep petrol blue and pale sand, calm coastal evening light",
         grade="colorbalance=rs=-0.04:gs=0.02:bs=0.04,eq=saturation=0.82:contrast=1.03"),
    dict(name="Ink",       prompt="near-monochrome charcoal, graphite and warm black with one soft warm light source",
         grade="eq=saturation=0.55:contrast=1.06:brightness=-0.02,colorbalance=rh=0.03"),
]

SKETCH = dict(mode="sketch", ambience="brown",
    brief="The creator's own hand sketch or plan turns into a photorealistic space. Title examples: "
          "From My Sketchbook to Reality; I Drew This, Then I Walked Into It; Sketch to Space.")

# Haftalık uzun video: 14 dakika, gece uyurken izlenecek
LONG_SERIES = {
    "SLEEP": dict(weight=100, images=3, ambience="",
        brief="A 14-minute horizontal video people play while falling asleep: 3 REALISTIC, dark, cozy spaces designed for "
              "sleep (e.g. a snowy cabin bedroom at night, a rainy glass house, a quiet stone room by the sea), very slow "
              "camera, low light, no bright areas, no text on screen, with peaceful music. The description briefly explains "
              "the sleep-science behind the space (darkness, warm low light, enclosure, natural materials)."),
}

# İlk video: Nes'in yazdığı senaryo
FIRST_SHORT = dict(series="PORTALS", idea={
    "title": "Watch Until the End. Every Door Takes You Further #shorts",
    "intro": "Don't stop until the last door",
    "description": "Six thresholds. Six worlds. The last door brings you back to where you started.\n"
                   "Which world would you stay in?\n\n#aiona #liminal #portals #dreamspaces #architecture #asmr\n"
                   "Where dreams become spaces.",
    "tags": ["aiona", "liminal spaces", "portal", "dream spaces", "architecture", "dreamcore aesthetic",
             "asmr", "relaxing", "surreal architecture", "ai art"],
    "image_prompts": [
        "first-person view down an ordinary quiet apartment corridor, soft daylight, a simple wooden door centered at the end, vertical",
        "first-person view through an open wooden door into a lush tropical rainforest pavilion, mist, timber deck, a carved stone arch centered ahead, vertical",
        "first-person view through a stone arch into an underwater palace, glass vaults, blue caustic light, a tall glass door centered ahead, vertical",
        "first-person view through a glass door into a minimalist villa floating above the clouds, travertine floors, sunrise, a golden door centered ahead, vertical",
        "first-person view through a golden door into a quiet room with a huge window showing Saturn and its rings, terrazzo floor, a full-height mirror centered ahead, vertical",
        "first-person view down an ordinary quiet apartment corridor, soft daylight, a simple wooden door centered at the end, seen as a reflection emerging from a mirror frame, vertical",
    ],
    "overlays": ["", "", "", "", "", ""],
    "ambience": "wind",
})
