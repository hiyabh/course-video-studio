"""Lay the cinematic SFX (from plan.json) over the lesson's delivered audio, untouched underneath.

python mix_audio.py <plan.json> <delivered_lesson.mp4> <silent_render.mp4> <out.mp4>
All sounds are CC0 (assets/sfx/sources.json), so no credit is required.
"""
import json
import subprocess
import sys
from pathlib import Path

SFX = Path(__file__).resolve().parent.parent / "assets" / "sfx"
RISER_LEN, RISER_TAIL = 5.94, 1.6
MIX_TIMEOUT = 1800  # the mix itself is ~3 s; the slow video pass below takes a few minutes per lesson
# The moving film grain makes the HyperFrames crf-20 render ~7.5 Mbps. One slow pass at crf 22 halves it and keeps
# the grain; crf 24+ breaks the grain into blocks in dark backgrounds (VMAF + by-eye trial, 22.11.2026).
DELIVERY_VIDEO = ["-c:v", "libx264", "-preset", "slow", "-crf", "22", "-tune", "film",
                  "-profile:v", "high", "-pix_fmt", "yuv420p"]


def events(plan):
    ev = []  # (file, at, volume, trim_from, length, fade, loop)
    for b in plan["bounds"]:
        ev.append(("riser.wav", b - RISER_TAIL, 0.28, RISER_LEN - RISER_TAIL, RISER_TAIL, 0.3, False))
        ev.append(("boom.wav", b - 0.05, 0.32, 0, None, 0, False))
    ev.append(("shimmer.wav", 0.4, 0.3, 0, 2.4, 0.8, False))
    for a, b in plan["nights"]:
        ev.append(("night.wav", a + 0.1, 0.22, 0, round(b - a + 0.6, 2), 0.8, True))
    for s in plan["shots"]:
        ev.append(("swoosh.wav", s["t0"] - 0.1, 0.3, 0, None, 0, False))
        ev += [("swoosh.wav", m["t"] - 0.2, 0.2, 0, None, 0, False) for m in s["marks"]]
    ev += [("boom.wav", s["t"] + 0.2, 0.22, 0, None, 0, False) for s in plan["says"]]
    return [e for e in ev if e[1] >= 0]


def chain(i, f, at, vol, t0, length, fade, loop):
    loop_f = "aloop=loop=-1:size=2147483647," if loop else ""
    trim = f"atrim=start={t0}" + (f":duration={length}" if length else "")
    fades = f",afade=t=in:d={fade},afade=t=out:st={max(0, (length or 1) - fade)}:d={fade}" if fade else ""
    ms = int(at * 1000)
    return f"[{i}:a]{loop_f}{trim},asetpts=PTS-STARTPTS{fades},volume={vol},adelay={ms}|{ms}[e{i}]"


def mix(plan, delivered, silent, out):
    ev = events(plan)
    cmd = ["ffmpeg", "-y", "-nostdin", "-v", "error", "-i", str(silent), "-i", str(delivered)]
    chains, labels = [], ["[1:a]"]
    for i, e in enumerate(ev, start=2):
        cmd += ["-i", str(SFX / e[0])]
        chains.append(chain(i, *e))
        labels.append(f"[e{i}]")
    graph = ";".join(chains + [f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first[a]"])
    script = Path(out).with_suffix(".filter.txt")
    script.write_text(graph, encoding="utf-8")
    # ffmpeg 9 removed -filter_complex_script; -/filter_complex reads the graph from a file
    cmd += ["-/filter_complex", str(script), "-map", "0:v", "-map", "[a]", *DELIVERY_VIDEO,
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)]
    # stdin closed: under a background shell ffmpeg otherwise waits on the console forever
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL, timeout=MIX_TIMEOUT)
    script.unlink()
    return len(ev)


if __name__ == "__main__":
    p = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print("sfx events:", mix(p, *sys.argv[2:5]))
