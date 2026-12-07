"""Read one built course-engine lesson and decide where every cinematic effect goes.

python plan.py <clip_dir> <beats_dir> <out_plan.json>
clip_dir  = build/videos/<id>/clip        (the HyperFrames project the engine built)
beats_dir = build/videos/<id>/build/beats (the engine's per-chapter beat specs: shot marks, say text)
"""
import json
import re
import sys
from pathlib import Path

# Whole Hebrew words only: "ישן" alone also means "old", and "בשלילה" contains "לילה".
NIGHT_WORDS = re.compile(r"(?<![א-ת])(?:ו|ש|כש)?(?:ישנים|לישון|נרדמים|נרדם|בלילה|הלילה|לילה|בחושך|במיטה)(?![א-ת])")
NIGHT_PAD_IN, NIGHT_PAD_OUT = 0.2, 0.45
STORY_LIGHT = {"x": 14, "y": 18}
STORY_TILT = 5
SECTION_RE = re.compile(
    r'<section id="(ch\d+-b\d+)" class="clip beat t-(\w+)"[^>]*data-start="([\d.]+)" data-duration="([\d.]+)"')
SAY_RE = re.compile(r'K\.in\(tl, R, "(#ch\d+-b\d+) \.say", ([\d.]+),')
KEN_RE = re.compile(r'K\.ken\(tl, R, "(#(ch\d+-b\d+)-kb)", ([\d.]+), ([\d.]+),')
MARK_RE = r'R\.querySelectorAll\("#{bid} \.mk"\)\[(\d+)\], \{{ opacity: 0, scale: 1\.25 \}}, \{{[^}}]*\}}, ([\d.]+)\)'


def chapter_starts(index_html):
    return {m.group(1): float(m.group(2)) for m in
            re.finditer(r'id="host-(ch\d+)"[^>]*?data-start="([\d.]+)"', index_html)}


def beat_specs(beats_dir, ch):
    f = Path(beats_dir) / f"{ch}.json"
    return json.loads(f.read_text(encoding="utf-8")).get("beats", []) if f.exists() else []


def shot_plan(html, bid, g0, g1, spec):
    sec = html[html.index(f'<section id="{bid}"'):]
    img = re.search(r'src="(assets/shots/[^"]+)"', sec[:4000])
    times = {int(i): float(t) for i, t in re.findall(MARK_RE.format(bid=re.escape(bid)), html)}
    marks = []
    for i, m in enumerate(spec.get("marks", [])):
        if i in times:
            marks.append({"t": round(g0 + times[i], 3), "box": m["box"], "label": m.get("label", "")})
    return {"id": bid, "t0": g0, "t1": g1, "img": img.group(1) if img else None, "marks": marks}


def plan_chapter(path, start, beats_dir, plan):
    html = path.read_text(encoding="utf-8")
    ch = path.stem
    specs = beat_specs(beats_dir, ch)
    for bid, kind, s, d in SECTION_RE.findall(html):
        g0, g1 = round(start + float(s), 3), round(start + float(s) + float(d), 3)
        plan["beats"].append([bid, kind, g0, g1])
        idx = int(bid.split("-b")[1])
        spec = specs[idx] if idx < len(specs) else {}
        if kind == "shot":
            shot = shot_plan(html, bid, g0, g1, spec)
            if shot["img"]:
                plan["shots"].append(shot)
        if kind == "say" and NIGHT_WORDS.search(spec.get("text", "")):
            plan["nights"].append([round(g0 + NIGHT_PAD_IN, 3), round(g1 - NIGHT_PAD_OUT, 3)])
    for sel, t in SAY_RE.findall(html):
        plan["says"].append({"file": path.name, "sel": f"{sel} .say", "local": float(t), "t": round(start + float(t), 3)})
    for kb, bid, t0, dur in KEN_RE.findall(html):
        tilt = STORY_TILT if len(plan["stories"]) % 2 else -STORY_TILT
        plan["stories"].append({"file": path.name, "beat": f"#{bid}", "kb": kb, "local": float(t0), "dur": float(dur),
                                "rays": dict(STORY_LIGHT, tilt=tilt)})


def build_plan(clip, beats_dir):
    clip = Path(clip)
    index = (clip / "index.html").read_text(encoding="utf-8")
    starts = chapter_starts(index)
    total = float(re.search(r'data-composition-id="main"[^>]*data-duration="([\d.]+)"', index).group(1))
    plan = {"total": total, "bounds": sorted(v for v in starts.values() if v > 0),
            "beats": [], "says": [], "stories": [], "shots": [], "nights": []}
    for ch, start in sorted(starts.items(), key=lambda kv: kv[1]):
        plan_chapter(clip / "compositions" / f"{ch}.html", start, beats_dir, plan)
    plan["beats"].sort(key=lambda b: b[2])
    plan["opener"] = opener(clip, plan)
    return plan


def opener(clip, plan):
    """The opening title card with the lesson's own illustration (engine: has-open). None = the lesson lacks one."""
    first = min(plan["beats"], key=lambda b: b[2]) if plan["beats"] else None
    if not first:
        return None
    ch = first[0].split("-b")[0]
    html = (clip / "compositions" / f"{ch}.html").read_text(encoding="utf-8")
    sec = html[html.index(f'<section id="{first[0]}"'):][:3000]
    return {"id": first[0], "t0": first[2], "t1": first[3]} if "has-open" in sec else None


if __name__ == "__main__":
    p = build_plan(sys.argv[1], sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f'beats={len(p["beats"])} says={len(p["says"])} stories={len(p["stories"])} '
          f'shots={len(p["shots"])} marks={sum(len(s["marks"]) for s in p["shots"])} nights={len(p["nights"])}')
