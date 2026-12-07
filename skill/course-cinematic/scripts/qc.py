"""Quality gates for a cinematic lesson: runtime errors before render, and after render a frame-by-frame
comparison against the original lesson plus a contact sheet for a human look."""
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

FATAL = {"page_error", "console_error", "request_failed"}
KNOWN_HARMLESS = ("assets/assets/img/grain.png",)   # engine's own index.css path; the inline grain loads fine
MAX_DRIFT = 0.22          # mean abs luma diff (0-1) vs the original at quiet beats; a broken render scores ~0.4+
SAMPLE = (64, 36)
SHEET_W, SHEET_COLS, MAX_TILES = 640, 3, 9
FIRST_FRAME_MIN_MEAN, FIRST_FRAME_MIN_SPREAD = 0.08, 0.05   # an empty dark frame scores ~0.12 / ~0.02
THUMB_LATEST, THUMB_BEFORE_END = 2.1, 0.55


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          encoding="utf-8", errors="replace")


def check_runtime(hf, proj):
    """A failed CDN load or a JS error kills every chapter timeline while snapshots still 'succeed'."""
    r = run(f"npx --yes {hf} check --json", cwd=str(proj))
    raw = r.stdout + r.stderr
    data, _ = json.JSONDecoder().raw_decode(raw[raw.find("{"):])   # npx appends notices after the JSON
    bad = [f for f in data.get("runtime", {}).get("findings", [])
           if f.get("code") in FATAL and not any(k in str(f.get("message")) for k in KNOWN_HARMLESS)]
    if bad:
        raise RuntimeError("runtime errors: " + " | ".join(str(f.get("message"))[:160] for f in bad[:4]))


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(path)])
    d = json.loads(r.stdout)
    return {"duration": float(d["format"]["duration"]), "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def gray(path, t):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1",
                        "-vf", f"scale={SAMPLE[0]}:{SAMPLE[1]},format=gray", "-f", "rawvideo", "-"], capture_output=True, stdin=subprocess.DEVNULL)
    return r.stdout


def quiet_times(plan, n=8):
    """Mid-points of beats that the level-2 effects do not redraw (no shot, no night)."""
    busy = [(s["t0"], s["t1"]) for s in plan["shots"]] + [tuple(x) for x in plan["nights"]]
    if plan.get("opener"):   # the opening image is new in this edition, so it differs from the original on purpose
        busy.append((plan["opener"]["t0"], plan["opener"]["t1"]))
    mids = [round((b[2] + b[3]) / 2, 2) for b in plan["beats"] if b[3] - b[2] > 2]
    mids = [t for t in mids if not any(a - 0.5 <= t <= z + 0.5 for a, z in busy)]
    step = max(1, len(mids) // n)
    return mids[::step][:n]


def compare_frames(src, out, plan):
    worst = 0.0
    for t in quiet_times(plan):
        a, b = gray(src, t), gray(out, t)
        if len(a) != len(b) or not a:
            raise RuntimeError(f"could not read a frame at {t}s")
        d = sum(abs(x - y) for x, y in zip(a, b)) / (255 * len(a))
        worst = max(worst, d)
        if d > MAX_DRIFT:
            raise RuntimeError(f"frame at {t}s differs too much from the original ({d:.2f} > {MAX_DRIFT}) - content may be missing")
    return worst


def check_first_frame(video):
    """Frame 0 is the preview in WhatsApp and course players: it must show the opening image, not a blank."""
    px = gray(video, 0)
    if not px:
        raise RuntimeError("could not read frame 0")
    mean = sum(px) / (255 * len(px))
    spread = (sum((x / 255 - mean) ** 2 for x in px) / len(px)) ** 0.5
    if mean < FIRST_FRAME_MIN_MEAN or spread < FIRST_FRAME_MIN_SPREAD:
        raise RuntimeError(f"frame 0 looks empty (mean {mean:.2f}, spread {spread:.2f}) - the opening image did not load")


def thumbnail(video, plan, out):
    """Same-name JPG next to the MP4, taken inside the opening card after the light streak has passed."""
    op = plan.get("opener") or {"t1": THUMB_LATEST + THUMB_BEFORE_END}
    t = max(0.0, min(THUMB_LATEST, op["t1"] - THUMB_BEFORE_END))
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(t), "-i", str(video), "-frames:v", "1", "-q:v", "3", str(out)])


def key_times(plan):
    t = [0.0, 1.0]
    t += [round(s["t"] + 1.2, 2) for s in plan["says"][:2]]
    for s in plan["shots"][:2]:
        t += [round(s["t0"] + 1.5, 2)] + [round(m["t"] + 1.0, 2) for m in s["marks"][:1]]
    t += [round((a + b) / 2, 2) for a, b in plan["nights"][:1]]
    t += [round(b + 0.15, 2) for b in plan["bounds"][:2]]
    return sorted(set(x for x in t if x < plan["total"]))[:MAX_TILES]


def tile(paths, out):
    ims = [Image.open(p).convert("RGB") for p in paths]
    h = round(SHEET_W * 9 / 16)
    rows = (len(ims) + SHEET_COLS - 1) // SHEET_COLS
    sheet = Image.new("RGB", (SHEET_W * SHEET_COLS, h * rows), (16, 16, 20))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((SHEET_W, h)), ((i % SHEET_COLS) * SHEET_W, (i // SHEET_COLS) * h))
    sheet.save(out, quality=85)


def contact_sheet(video, plan, out, proj=None, hf=None):
    times = key_times(plan)
    with tempfile.TemporaryDirectory() as tmp:
        if video:
            paths = []
            for i, t in enumerate(times):
                p = Path(tmp) / f"{i:02d}.png"
                run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(t), "-i", str(video), "-frames:v", "1", str(p)])
                paths.append(p)
        else:
            run(f'npx --yes {hf} snapshot --at {",".join(map(str, times))} --no-end -o "{tmp}"', cwd=str(proj))
            paths = sorted(Path(tmp).glob("frame-*.png"))
        tile([p for p in paths if p.exists()], out)
