# -*- coding: utf-8 -*-
"""Opening image for every lesson (OpenAI GPT Image). Every lesson must start on one.

    python -X utf8 gen_openers.py [ids...]                 -> common/openers/<id>.png (1920x1080), skips existing
    python -X utf8 gen_openers.py --edit <id> "Change ONLY ..."   (keeps the original as <id>_v1.png)
    python -X utf8 gen_openers.py --sheet                  -> qc_openers.jpg contact sheet with the lesson titles

Scenes live in openers.json ({lesson id: scene}). Names in capitals listed under "_cast" (e.g. RUTI) expand to
the fixed character descriptions there, so the same people look the same in every lesson.
Key: OPENAI_API_KEY from the environment, or from the .env file named in OPENAI_ENV_FILE.
Price: check https://developers.openai.com/api/docs/pricing on the day and tell the user the estimate.
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

from course import BUILD, COMMON, LESSONS, lesson_ids
from gen_images import PEOPLE, STYLE, TAIL, save

MODEL = os.environ.get("OPENER_MODEL", "gpt-image-2.6-sunburst")
API = "https://api.openai.com/v1/images"
SIZE = "1536x1024"
QUALITY = os.environ.get("OPENER_QUALITY", "high")
OUT = COMMON / "openers"
SCENES = json.loads((BUILD / "openers.json").read_text(encoding="utf-8"))
CAST = SCENES.pop("_cast", {})   # {"NAME": "fixed description"}: the same people in every lesson
FRAME = (" COMPOSITION: this is the opening title image of a video lesson. Keep the main people and objects in the "
         "left and right thirds of the frame; the middle third is calm, softly lit and uncluttered, with room for a "
         "large title. Cinematic depth, a warm key light, rich but gentle detail. Any distant buildings are plain modern "
         "residential blocks with flat roofs: no towers, no spires, no pointed roofs, no domes. ")
WORKERS = 3
RETRY_CODES = (429, 500, 502, 503)


def load_key():
    if os.environ.get("OPENAI_API_KEY"):
        return os.environ["OPENAI_API_KEY"].strip()
    path = os.environ.get("OPENAI_ENV_FILE")
    if not path:
        raise SystemExit("No OpenAI key: set OPENAI_API_KEY, or OPENAI_ENV_FILE=<path to a .env that has it>.")
    for line in open(path, encoding="utf-8"):
        if line.strip().startswith("OPENAI_API_KEY"):
            key = line.split("=", 1)[1].split("#")[0].strip().strip('"').strip("'")
            if key:
                return key
    raise SystemExit(f"OPENAI_API_KEY is empty or missing in {path}. Point OPENAI_ENV_FILE at a file with a real key.")


def prompt_of(lid):
    scene = SCENES[lid]
    for name, desc in CAST.items():
        scene = scene.replace(name, desc, 1).replace(name, name.capitalize())
    return scene + FRAME + STYLE + PEOPLE + TAIL


def request(url, key, body, ctype):
    req = urllib.request.Request(url, data=body, headers={"Authorization": f"Bearer {key}", "Content-Type": ctype})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "ignore")[:300]
            print("  HTTP", e.code, msg, flush=True)
            if "insufficient_quota" in msg or "credit_balance" in msg:
                raise SystemExit("OpenAI account has no credits left - add credits at "
                                 "https://platform.openai.com/settings/organization/billing and run again (existing images are kept).")
            if e.code not in RETRY_CODES:
                raise SystemExit(f"OpenAI image request failed ({e.code}): {msg}")
        time.sleep(15 * (attempt + 1))
    raise SystemExit("OpenAI image API retries exhausted - try again later.")


def png_of(resp):
    data = resp.get("data") or []
    return base64.b64decode(data[0]["b64_json"]) if data and data[0].get("b64_json") else None


def one(key, lid):
    out = OUT / f"{lid}.png"
    if out.exists():
        return f"skip {lid}"
    body = json.dumps({"model": MODEL, "prompt": prompt_of(lid), "size": SIZE, "quality": QUALITY, "n": 1}).encode()
    raw = png_of(request(f"{API}/generations", key, body, "application/json"))
    if not raw:
        return f"NO IMAGE {lid}"
    save(raw, out)
    return f"saved {lid}"


def multipart(fields, files):
    bound = uuid.uuid4().hex
    parts = [f'--{bound}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
    for k, (name, data) in files.items():
        parts.append(f'--{bound}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\n'
                     f'Content-Type: image/png\r\n\r\n'.encode() + data + b"\r\n")
    return b"".join(parts) + f"--{bound}--\r\n".encode(), f"multipart/form-data; boundary={bound}"


def edit(key, lid, instruction):
    src, backup = OUT / f"{lid}.png", OUT / f"{lid}_v1.png"
    if not backup.exists():
        backup.write_bytes(src.read_bytes())
    body, ctype = multipart({"model": MODEL, "size": SIZE, "quality": QUALITY,
                             "prompt": instruction + " Keep EVERYTHING else exactly the same." + TAIL},
                            {"image[]": (src.name, src.read_bytes())})
    raw = png_of(request(f"{API}/edits", key, body, ctype))
    if not raw:
        raise SystemExit(f"edit of {lid} returned no image")
    save(raw, src)
    print("edited", lid)


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    titles = {lid: t for lid, t, _p, _m in LESSONS}
    fs = [OUT / f"{lid}.png" for lid in titles if (OUT / f"{lid}.png").exists()]
    W, H, cols = 480, 270, 4
    rows = (len(fs) + cols - 1) // cols
    sh = Image.new("RGB", (cols * W, rows * (H + 30)), "white")
    d, font = ImageDraw.Draw(sh), ImageFont.truetype("arial.ttf", 18)
    for k, f in enumerate(fs):
        x, y = (k % cols) * W, (k // cols) * (H + 30)
        sh.paste(Image.open(f).convert("RGB").resize((W - 6, H - 6)), (x + 3, y + 3))
        d.text((x + 6, y + H + 2), f"{f.stem}  {titles[f.stem][::-1]}", fill="black", font=font)
    sh.save(BUILD / "qc_openers.jpg", quality=85)
    print("sheet", len(fs), BUILD / "qc_openers.jpg")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    args = sys.argv[1:]
    if args[:1] == ["--sheet"]:
        return sheet()
    key = load_key()
    if args[:1] == ["--edit"]:
        return edit(key, args[1], args[2])
    ids = [lid for lid in lesson_ids(args) if lid in SCENES]
    missing = [lid for lid in lesson_ids(args) if lid not in SCENES]
    if missing:
        print("no scene in openers.json for:", missing)
    with ThreadPoolExecutor(WORKERS) as ex:
        for msg in ex.map(lambda lid: one(key, lid), ids):
            print(msg, flush=True)
    sheet()


if __name__ == "__main__":
    main()
