"""Inject the cinematic effects into a COPY of a lesson's HyperFrames project, driven by plan.json.

python effects.py <clip_copy_dir> <plan.json> [--grain film|light]
Level 1: film grain, deep vignette, breathing camera + background parallax, push/blur + light-leak at
chapter boundaries, local GSAP. Level 2 on top: dolly-in opening with an anamorphic streak, light rays /
rack focus / 3D tilt on illustrations, kinetic type on "say" beats, day-to-night where the narration
talks about sleep, and every screenshot beat moved onto a 3D MacBook (assets/macbook.js).
"""
import argparse
import json
import random
import re
import shutil
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
GSAP_CDN = re.compile(r'https://cdn\.jsdelivr\.net/npm/gsap@[\d.]+/dist/gsap\.min\.js')
GRAIN_FPS = {"film": 12, "light": 0}      # light = one slow drift, far smaller files
GRAIN_JITTER = 100
CAM_PUSH, CAM_DRIFT, BG_DRIFT = 1.035, 14, 22
OUT_T, IN_T, T_OUT_S, T_IN_S, T_BLUR = 0.35, 0.6, 1.07, 0.95, 6
STARS = [(7, 12), (15, 30), (23, 9), (31, 22), (44, 7), (52, 18), (61, 11), (68, 27), (77, 8), (85, 19),
         (92, 13), (11, 44), (38, 36), (58, 40), (81, 38), (96, 33), (27, 52), (70, 50)]

CSS = """<style id="cine">
  #stage, #cam { position: absolute; inset: 0; transform-origin: 50% 50%; }
  #fgrain { position: absolute; inset: -120px; z-index: 32; pointer-events: none;
    background: url("assets/img/grain.png"); opacity: 0.11; mix-blend-mode: overlay; }
  #cvig { position: absolute; inset: 0; z-index: 33; pointer-events: none;
    background: radial-gradient(ellipse 72% 78% at 50% 47%, rgba(0,0,0,0) 52%, rgba(3,4,8,0.58) 100%); }
  #leak { position: absolute; z-index: 34; pointer-events: none; mix-blend-mode: screen; opacity: 0;
    width: 1500px; height: 1000px; top: 40px; left: -1700px; filter: blur(40px);
    background: radial-gradient(ellipse at center, rgba(255,196,150,0.75) 0%, rgba(255,150,100,0.32) 38%, rgba(255,120,80,0) 70%); }
  #streak { position: absolute; z-index: 35; left: 0; top: 470px; width: 1920px; height: 60px; pointer-events: none;
    mix-blend-mode: screen; opacity: 0; filter: blur(2px);
    background: radial-gradient(ellipse 30% 50% at 50% 50%, rgba(255,236,214,0.95) 0%, rgba(255,190,140,0.35) 30%, rgba(255,160,110,0) 70%); }
  #flare { position: absolute; z-index: 36; left: 0; top: 440px; width: 120px; height: 120px; margin-left: -60px;
    border-radius: 50%; pointer-events: none; mix-blend-mode: screen; opacity: 0;
    background: radial-gradient(circle, rgba(255,250,240,1) 0%, rgba(255,210,170,0.5) 25%, rgba(255,180,130,0) 70%); }
  #night { position: absolute; inset: 0; opacity: 0; background: linear-gradient(180deg, #04071a 0%, #0a1130 55%, #151b36 100%); }
  #moon { position: absolute; left: 160px; top: 110px; width: 180px; height: 180px; border-radius: 50%; opacity: 0;
    background: radial-gradient(circle at 40% 40%, #fdf6e3 0%, #f3e7c4 45%, rgba(243,231,196,0) 72%);
    box-shadow: 0 0 120px 40px rgba(220,215,255,0.18); }
  #night .star { position: absolute; width: 4px; height: 4px; border-radius: 50%; background: #fff; box-shadow: 0 0 8px #cfe0ff; }
  #mb { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; display: block; }
  .kw2 { display: inline-block; }
  .cine-rays { position: absolute; inset: -20%; pointer-events: none; mix-blend-mode: screen;
    background: repeating-conic-gradient(from 200deg at var(--rx) var(--ry), rgba(255,226,180,0.34) 0deg 3deg, rgba(255,226,180,0) 3deg 9deg);
    -webkit-mask: radial-gradient(ellipse 70% 70% at var(--rx) var(--ry), #000 0%, rgba(0,0,0,0.5) 40%, transparent 75%);
            mask: radial-gradient(ellipse 70% 70% at var(--rx) var(--ry), #000 0%, rgba(0,0,0,0.5) 40%, transparent 75%); }
__HIDE__
</style>
<script type="importmap">
  { "imports": { "three": "./assets/vendor/three.module.js", "three/addons/": "./assets/vendor/jsm/" } }
</script>
<script src="assets/cine.js"></script>
"""


def wrap_hosts(html):
    hosts = re.findall(r'\s*<div id="host-ch\d+"[^>]*></div>', html)
    for h in hosts:
        html = html.replace(h, "", 1)
    block = '<div id="stage"><div id="cam"><canvas id="mb"></canvas>' + "".join(hosts) + "\n      </div></div>"
    return html.replace('<div id="vignette">', block + '\n      <div id="vignette">', 1)


def grain_js(total, mode):
    fps = GRAIN_FPS[mode]
    if not fps:
        return f'tl.fromTo("#fgrain", {{x: 0, y: 0}}, {{x: -90, y: -60, duration: {total}, ease: "none"}}, 0);'
    rnd = random.Random(7)
    pts = [[round(i / fps, 3), rnd.randint(-GRAIN_JITTER, GRAIN_JITTER), rnd.randint(-GRAIN_JITTER, GRAIN_JITTER)]
           for i in range(int(total * fps))]
    return f'const GR = {json.dumps(pts)}; GR.forEach(([t,x,y]) => tl.set("#fgrain", {{x, y}}, t));'


def camera_js(beats):
    out = []
    for i, (_, _, s, e) in enumerate(beats):
        d, dur = (1 if i % 2 else -1), round(e - s, 3)
        out.append(f'tl.fromTo("#cam", {{scale: 1, x: {-d * CAM_DRIFT}}}, {{scale: {CAM_PUSH}, x: {d * CAM_DRIFT}, '
                   f'duration: {dur}, ease: "sine.inOut", immediateRender: false}}, {s});')
        out.append(f'tl.fromTo("#bg", {{x: {d * BG_DRIFT}}}, {{x: {-d * BG_DRIFT}, duration: {dur}, ease: "sine.inOut", '
                   f'immediateRender: false}}, {s});')
    return out


def transition_js(b):
    return [
        f'tl.to("#stage", {{scale: {T_OUT_S}, filter: "blur({T_BLUR}px)", duration: {OUT_T}, ease: "power2.in"}}, {round(b - OUT_T, 3)});',
        f'tl.fromTo("#stage", {{scale: {T_IN_S}, filter: "blur({T_BLUR}px)"}}, {{scale: 1, filter: "blur(0px)", duration: {IN_T}, '
        f'ease: "power3.out", immediateRender: false}}, {b});',
        f'tl.fromTo("#leak", {{x: 0}}, {{x: 3600, duration: 1.6, ease: "power1.inOut", immediateRender: false}}, {round(b - 0.7, 3)});',
        f'tl.fromTo("#leak", {{opacity: 0}}, {{opacity: 0.9, duration: 0.5, ease: "power1.out", immediateRender: false}}, {round(b - 0.7, 3)});',
        f'tl.to("#leak", {{opacity: 0, duration: 0.9, ease: "power1.in"}}, {round(b - 0.2, 3)});',
    ]


def opening_js():
    return [
        # frame 0 is the preview image: sharp, only a gentle dolly-in (a blur here made every preview soft)
        'tl.fromTo("#stage", {scale: 1.08}, {scale: 1, duration: 2.2, ease: "power3.out"}, 0);',
        'tl.fromTo("#streak", {x: -1500, opacity: 0}, {x: 1500, duration: 1.5, ease: "power2.inOut"}, 0.45);',
        'tl.to("#streak", {opacity: 1, duration: 0.35, ease: "power1.out"}, 0.45);',
        'tl.to("#streak", {opacity: 0, duration: 0.5, ease: "power1.in"}, 1.5);',
        'tl.fromTo("#flare", {x: 300, opacity: 0, scale: 0.6}, {x: 1620, duration: 1.5, ease: "power2.inOut"}, 0.45);',
        'tl.to("#flare", {opacity: 0.9, scale: 1.2, duration: 0.6, ease: "power1.out"}, 0.6);',
        'tl.to("#flare", {opacity: 0, duration: 0.5, ease: "power1.in"}, 1.4);',
    ]


def night_js(a, b):
    return [
        f'tl.to("#night", {{opacity: 1, duration: 1.3, ease: "sine.inOut"}}, {a});',
        f'tl.to("#night", {{opacity: 0, duration: 0.8, ease: "sine.inOut"}}, {b});',
        f'tl.fromTo("#moon", {{y: 40, opacity: 0}}, {{y: 0, opacity: 1, duration: 2.2, ease: "power2.out", immediateRender: false}}, {a + 0.2});',
        f'tl.to("#moon", {{opacity: 0, duration: 0.6}}, {b});',
        f'document.querySelectorAll("#night .star").forEach((s, k) => tl.fromTo(s, {{opacity: 0.15}}, {{opacity: 1, '
        f'duration: 0.6 + (k % 4) * 0.25, ease: "sine.inOut", yoyo: true, repeat: 3, immediateRender: false}}, {a + 0.3} + (k % 6) * 0.15));',
    ]


def shot_js(s):
    return [f'tl.fromTo("#mb", {{opacity: 0}}, {{opacity: 1, duration: 0.5, ease: "power1.out", immediateRender: false}}, {s["t0"]});',
            f'tl.to("#mb", {{opacity: 0, duration: 0.35, ease: "power1.in"}}, {round(s["t1"] - 0.35, 3)});']


def main_timeline_js(plan, grain):
    js = [grain_js(plan["total"], grain)] + camera_js(plan["beats"])
    for b in plan["bounds"]:
        js += transition_js(b)
    js += opening_js()
    for a, b in plan["nights"]:
        js += night_js(a, b)
    for s in plan["shots"]:
        js += shot_js(s)
    return "\n      ".join(js)


def patch_index(proj, plan, grain):
    idx = proj / "index.html"
    html = GSAP_CDN.sub("assets/vendor/gsap.min.js", idx.read_text(encoding="utf-8"))
    hide = "\n".join(f'  #{s["id"]} > .in {{ visibility: hidden !important; }}' for s in plan["shots"])
    html = html.replace("</head>", CSS.replace("__HIDE__", hide) + "  </head>", 1)
    html = wrap_hosts(html)
    stars = "".join(f'<i class="star" style="left:{x}%;top:{y}%"></i>' for x, y in STARS)
    html = html.replace('<div id="ghostgrain"></div>', f'<div id="ghostgrain"></div><div id="night"><div id="moon"></div>{stars}</div>', 1)
    html = html.replace('<div id="vignette">', '<div id="streak"></div><div id="flare"></div><div id="fgrain"></div>'
                        '<div id="cvig"></div><div id="leak"></div><div id="vignette">', 1)
    html = html.replace('window.__timelines["main"] = tl;', main_timeline_js(plan, grain) + '\n      window.__timelines["main"] = tl;', 1)
    if plan["shots"]:
        shots = [{"id": s["id"], "t0": s["t0"], "t1": s["t1"], "img": s["img"], "marks": s["marks"]} for s in plan["shots"]]
        mb = (ASSETS / "macbook.js").read_text(encoding="utf-8").replace("__SHOTS__", json.dumps(shots, ensure_ascii=False))
        html = html.replace("</body>", f'<script type="module">\n{mb}\n</script>\n</body>', 1)
    idx.write_text(html, encoding="utf-8")


def patch_chapters(proj, plan):
    by_file = {}
    for s in plan["says"]:
        by_file.setdefault(s["file"], {"says": [], "stories": []})["says"].append(s)
    for s in plan["stories"]:
        by_file.setdefault(s["file"], {"says": [], "stories": []})["stories"].append(s)
    for name, items in by_file.items():
        f = proj / "compositions" / name
        src = f.read_text(encoding="utf-8")
        for s in items["says"]:
            sel = re.escape(s["sel"])
            src = re.sub(r'K\.in\(tl, R, "' + sel + r'", [\d.]+, \{[^}]*\}\);', f'CINE.slam(tl, R, "{s["sel"]}", {s["local"]});', src, count=1)
        for s in items["stories"]:
            m = re.search(r'K\.ken\(tl, R, "' + re.escape(s["kb"]) + r'"[^\n]*\n', src)
            call = f'          CINE.depth(tl, R, "{s["beat"]}", "{s["kb"]}", {s["local"]}, {s["dur"]}, {json.dumps(s["rays"])});\n'
            src = src[:m.end()] + call + src[m.end():]
        f.write_text(src, encoding="utf-8")


def apply(proj, plan, grain="film"):
    proj = Path(proj)
    shutil.copytree(ASSETS / "vendor", proj / "assets" / "vendor", dirs_exist_ok=True)
    shutil.copy(ASSETS / "cine.js", proj / "assets" / "cine.js")
    if plan["shots"]:
        shutil.copy(ASSETS / "macbook-pro-16.glb", proj / "assets" / "macbook-pro-16.glb")
    patch_index(proj, plan, grain)
    patch_chapters(proj, plan)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("proj")
    ap.add_argument("plan")
    ap.add_argument("--grain", choices=list(GRAIN_FPS), default="film")
    a = ap.parse_args()
    apply(a.proj, json.loads(Path(a.plan).read_text(encoding="utf-8")), a.grain)
    print("effects applied")
