"""Yapay zeka görsel üretimi (OpenAI Images). Sağlayıcı sonra değiştirilebilir."""
import base64, os, pathlib
from openai import OpenAI

IMAGE_MODEL = os.environ.get("IMAGE_MODEL", "gpt-image-2.6-flare")  # gpt-image-1 Ekim 2026da kapandı

def generate(prompts: list[str], out_dir: pathlib.Path, vertical: bool) -> list[pathlib.Path]:
    client = OpenAI()
    size = "1024x1536" if vertical else "1536x1024"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, p in enumerate(prompts):
        r = client.images.generate(model=IMAGE_MODEL, prompt=p + ", photorealistic architectural photography, no people, no text",
                                   size=size, quality=os.environ.get("IMAGE_QUALITY", "medium"))
        path = out_dir / f"img_{i:02d}.png"
        path.write_bytes(base64.b64decode(r.data[0].b64_json))
        paths.append(path)
    return paths


def sketch_to_render(sketch: pathlib.Path, prompt: str, out: pathlib.Path) -> pathlib.Path:
    """Eskizi koruyarak fotogerçekçi görsele çevirir."""
    client = OpenAI()
    with open(sketch, "rb") as f:
        r = client.images.edit(model=IMAGE_MODEL, image=f, size="1024x1536",
                               prompt=prompt + ". Keep the exact composition and perspective of the sketch. No people, no text.")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(r.data[0].b64_json))
    return out
