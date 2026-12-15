"""Claude ile yeni bir AIONA video fikri, görsel tarifleri ve YouTube metinlerini üretir."""
import base64, datetime, json, os, random, pathlib
from .series import IDENTITY, SERIES, LONG_SERIES, LAUNCH_UNTIL, LAUNCH_WEIGHTS, SKETCH, PALETTES

MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
HISTORY = pathlib.Path("data/history.json")

SYSTEM = IDENTITY + """
Architect's eye: name materials (travertine, board-formed concrete, oak, terrazzo, brass...), light (clerestory,
skylight, low winter sun), proportion, threshold, section and plan ideas. Image prompts must be photorealistic,
first-person, no people, no text in the image.

TITLES AND HOOKS must be gripping and make people watch to the end:
- Use curiosity, a challenge or a promise of what happens at the end: "Watch Until the End to Enter Another World",
  "Don't Skip: The Last Door Changes Everything", "Only 1% Reach the Final Portal", "Stay Until the End. You'll Wake Up Somewhere Else",
  "Keep Watching and You'll Pass Through 6 Worlds", "Pick a Door. Don't Look Back".
- Speak to the viewer directly ("you"), short, punchy, max ~60 characters, 0-1 emoji.
- Never repeat the same title pattern twice in a row; vary the wording.
- The promise must be true for the video (no misleading clickbait).
- "intro" is the on-screen hook in the first 1-2 seconds, same energy (e.g. "Don't stop until the last door").
Respond with JSON only."""

OPENAI_TEXT_MODEL = os.environ.get("OPENAI_TEXT_MODEL", "gpt-4.1-mini")

def _ask(prompt: str, image: tuple[str, str] | None = None, max_tokens=2500) -> dict:
    """Claude anahtarı varsa Claude'u, yoksa OpenAI'ı kullanır. JSON döndürür.
    image = (media_type, base64_data)"""
    if os.environ.get("ANTHROPIC_API_KEY"):
        import anthropic
        content = [{"type": "text", "text": prompt}]
        if image:
            content.insert(0, {"type": "image", "source": {"type": "base64", "media_type": image[0], "data": image[1]}})
        msg = anthropic.Anthropic().messages.create(model=MODEL, max_tokens=max_tokens, system=SYSTEM,
                                                    messages=[{"role": "user", "content": content}])
        text = msg.content[0].text
    else:
        from openai import OpenAI
        content = [{"type": "text", "text": prompt}]
        if image:
            content.insert(0, {"type": "image_url", "image_url": {"url": f"data:{image[0]};base64,{image[1]}"}})
        r = OpenAI().chat.completions.create(model=OPENAI_TEXT_MODEL, max_completion_tokens=max_tokens,
                                             response_format={"type": "json_object"},
                                             messages=[{"role": "system", "content": SYSTEM},
                                                       {"role": "user", "content": content}])
        text = r.choices[0].message.content
    return json.loads(text[text.find("{"): text.rfind("}") + 1])

def history():
    return json.loads(HISTORY.read_text()) if HISTORY.exists() else []

def pick_series(kind: str) -> str:
    table = SERIES if kind == "short" else LONG_SERIES
    weights = {n: c["weight"] for n, c in table.items() if n != "BRAIN"}
    if kind == "short" and datetime.date.today().isoformat() <= LAUNCH_UNTIL:
        weights = LAUNCH_WEIGHTS
    names = list(weights)
    return random.choices(names, weights=[weights[n] for n in names])[0]

def make_idea(kind: str, series: str | None = None, chosen: str = "") -> dict:
    recent = [h.get("palette") for h in history()][-3:]
    pal = random.choice([p for p in PALETTES if p["name"] not in recent] or PALETTES)
    palette = pal["name"]
    table = SERIES if kind == "short" else LONG_SERIES
    series = series or pick_series(kind)
    cfg = table[series]
    past = [h["title"] for h in history()][-80:]
    orient = "vertical 9:16" if kind == "short" else "horizontal 16:9"
    prompt = f"""Create one new {'YouTube Short' if kind == 'short' else 'long YouTube video'} for "AIONA / {series}".
Series brief: {cfg['brief']}
Do not repeat these past titles or worlds: {past}
COLOUR: the whole video uses ONE professional colour palette, "{pal['name']}": {pal['prompt']}. Every image prompt must
stay inside it, like a consistent high-end editorial photo series.
{('The audience voted for this world, build the video around it: ' + chosen) if chosen else ''}

Return JSON with keys:
- "title": English title, max 70 chars{', end with #shorts' if kind == 'short' else ''}
- "description": 2-4 evocative English sentences, a question inviting comments, 5 hashtags, the line "Visuals are AI-generated illustrations.", then the line "Where dreams become spaces."
- "tags": 10 English tags
- "image_prompts": exactly {cfg['images']} detailed {orient} image prompts, in viewing order
- "overlays": exactly {cfg['images']} short on-screen English texts, one per image ("" for none).
  BRAIN / MIND TRICKS / SLEEP SPACES: each overlay is one clear, true sentence (max 14 words) and together they explain the idea step by step; the first one is the hook.
  CHOOSE: "01 · Cosmic" style labels. MANIFEST: one affirmation each. RESET: calm breathing cues. Others: mostly "".
- "intro": short on-screen hook for the first second (max 6 words) or ""
- "ambience": one of "rain", "brown", "pink", "ocean", "wind"
- "choice": for PORTALS only, {{"A": "...", "B": "..."}} two very different next worlds (max 5 words each); otherwise null"""
    idea = _ask(prompt)
    idea.update(kind=kind, series=series, palette=palette, palette_prompt=pal["prompt"], grade=pal["grade"])
    return idea

def remember(idea: dict, video_id: str):
    h = history()
    h.append({"title": idea["title"], "series": idea["series"], "kind": idea["kind"],
              "video_id": video_id, "choice": idea.get("choice"),
              "palette": idea.get("palette"), "form": idea.get("form")})
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(json.dumps(h, indent=2, ensure_ascii=False))


def make_sketch_idea(sketch: pathlib.Path) -> dict:
    """Claude eskize bakar; fotogerçekçi render tarifi ve YouTube metinlerini yazar."""
    media = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}[sketch.suffix.lower()]
    data = base64.b64encode(sketch.read_bytes()).decode()
    prompt = f"""This is my own architectural hand sketch. Series: "AIONA / SKETCH TO SPACE". Brief: {SKETCH['brief']}
Return JSON with keys:
- "title": English, max 70 chars, end with #shorts
- "description": 2-4 English sentences about the design idea (materials, light, threshold), a question for comments, 5 hashtags, then "Where dreams become spaces."
- "tags": 10 English tags
- "render_prompt": instruction to turn THIS sketch into a photorealistic vertical 9:16 architectural photograph, keeping its exact composition, perspective and design; name the materials and light you infer
- "intro": on-screen hook, max 6 words (e.g. "I drew this...")
- "outro": on-screen line for the reveal, max 6 words
- "ambience": one of rain, brown, pink, ocean, wind"""
    idea = _ask(prompt, (media, data), 1500)
    idea.update(kind="short", series="SKETCH TO SPACE", choice=None)
    return idea
