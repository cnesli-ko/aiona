"""AIONA kanal kimliği ve 6 seri. Nes'in yazdığı konsept belgesinden alındı."""

IDENTITY = """AIONA is a digital universe where people step out of the real world into the spaces of their dreams.
Slogan: "Where dreams become spaces." Created by an architect: everything is seen through an architect's eye.
Shared identity across all videos: photorealistic architecture, first-person perspective, original spatial
sound design, English titles, seamless loops where possible, every world unique and different.
What sets us apart: the design of spatial transitions. Other channels show beautiful rooms; we design how
you enter them, how spaces transform into each other, and how the viewer experiences these worlds.
Tone: serene, dreamlike, aesthetic, calm. Never creepy or horror, even though 'liminal space' online often is."""

SERIES = {
    "PORTALS": dict(weight=35, mode="portals", images=6, ambience="wind",
        brief="15-30s fast Shorts. The camera never stops: it passes through doors, corridors, stairs and thresholds. "
              "A new world every 3-4 seconds. The LAST image must be the same space as the FIRST so the video loops "
              "seamlessly. Each image is framed so the next threshold (door/arch/mirror) is centered, because the "
              "camera zooms through it. Example titles: Every Door Leads to Another Universe; Don't Stop Until the "
              "Last Door; Choose Your Next Reality; The Last Door Is Your Dream Life."),
    "CHOOSE": dict(weight=25, mode="choose", images=4, ambience="pink",
        brief="The viewer picks a space for themselves. 4 numbered options, each with a one-word name "
              "(e.g. 01 Cosmic, 02 Ocean, 03 Forest, 04 Heaven). Viewers comment their number. Example titles: "
              "Choose Your Dream Bedroom; Choose Your House Based on Your Birth Month; Where Would You Sleep Forever?; "
              "Choose a Room to Escape Reality; Which Bathroom Would You Choose?; Choose Your Dream Life."),
    "MANIFEST": dict(weight=15, mode="manifest", images=5, ambience="ocean",
        brief="First-person POV of the viewer's dream life: camera leaves the bedroom, walk-in closet, down the stairs, "
              "veranda, sea-view pool. On-screen English affirmations like 'I am creating the life I desire.' "
              "Motivational only: never promise that affirmations alone bring wealth or success. Example titles: "
              "POV: You Finally Own Your Dream House; POV: You Woke Up in Your Dream Life; Visualize Your Future Self."),
    "SLEEP": dict(weight=10, mode="sleep", images=1, ambience="rain",
        brief="Architectural atmospheres people open to fall asleep. Example titles: Sleep Inside a Rainy Forest; "
              "Sleep Above the Clouds; Sleep Beneath the Ocean; Sleep on Another Planet; Sleep in a Snowy Mountain Cabin. "
              "Sound: white/pink/brown noise, rain, fireplace, snowstorm, waves."),
    "RESET": dict(weight=10, mode="reset", images=3, ambience="brown",
        brief="30-60s sensory spaces for a mental break. Parametric geometry, rhythmic opening/closing surfaces, moving "
              "light; computational design expertise shows most here. Example titles: A Room for Your Overthinking Mind; "
              "Take a 30-Second Mental Break; Breathe With This Room; A Place Where Time Stops."),
    "MEMORIES": dict(weight=5, mode="memories", images=4, ambience="rain",
        brief="Nostalgic spaces people miss. Warm, soft, slightly faded light, never creepy dreamcore. Example titles: "
              "One More Night in Your Childhood Home; A Summer Afternoon in 1999; Your Grandmother's House on a Sunday. "
              "Sound: rain, old radio, wall clock, kitchen sounds, creaking wood floors."),
}

# Lansman dönemi: ilk haftalarda sadece Portals + Choose (algoritma kanalı tanısın diye)
LAUNCH_UNTIL = "2026-12-31"
LAUNCH_WEIGHTS = {"PORTALS": 60, "CHOOSE": 40}

# Mimar imzası: Nes'in eskizi fotogerçekçi mekana dönüşür.
# sketches/inbox/ klasörüne eskiz konunca bir sonraki Short bu seriden üretilir.
SKETCH = dict(mode="sketch", ambience="brown",
    brief="The creator's own hand sketch or plan turns into a photorealistic space. Title examples: "
          "From My Sketchbook to Reality; I Drew This, Then I Walked Into It; Sketch to Space.")

# Haftalık uzun video: sadece uyku değil, portal yolculukları da
LONG_SERIES = {
    "PORTALS JOURNEY": dict(weight=40, images=8, ambience="wind",
        brief="1-3 hour horizontal journey through 8 dream spaces, lingering several minutes in each, then passing "
              "through a threshold into the next. The last space returns to the first."),
    "SLEEP": dict(weight=40, images=1, ambience="rain",
        brief="1-3+ hour horizontal sleep atmosphere in one architectural space with a calm sound bed."),
    "RESET": dict(weight=20, images=3, ambience="brown",
        brief="1-2 hour focus / study atmosphere moving slowly between 3 calm parametric spaces."),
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
