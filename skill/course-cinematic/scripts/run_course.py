"""Make cinematic copies of every lesson of a course-video-studio course, one command, resumable.

python run_course.py [lesson ids|all] [--course DIR] [--force] [--check-only] [--grain film|light]

For each lesson: copy its built HyperFrames project -> plan the effects -> inject them -> runtime check ->
render (crf 20) -> lay SFX over the delivered audio -> QC against the original -> deliver to
"<course>/סרטונים קולנועיים/<module>/<same name>.mp4". The original lesson files are never written.
A lesson whose output exists is skipped (resume), unless --force.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from effects import apply
from mix_audio import mix
from plan import build_plan
from qc import check_first_frame, check_runtime, compare_frames, contact_sheet, probe, thumbnail

NIGHTLY_FFMPEG = "yt-dlp.FFmpeg"
LOG_ERR_CHARS = 400   # a failed ffmpeg call otherwise dumps its whole argv into run.log
OUT_NAME = "סרטונים קולנועיים"
QC_DIR = "_בקרה"
WORK_ROOT = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "course-cinematic"   # ASCII: headless render breaks on Hebrew paths
DURATION_TOL = 0.15


def find_build(start):
    for d in [Path(start).resolve(), *Path(start).resolve().parents]:
        for cand in (d / "build", d):
            if (cand / "course.py").exists() and (cand / "render_video.py").exists():
                return cand
    raise SystemExit("course.py / render_video.py not found here or above - run from the course folder or pass --course")


def ensure_ffmpeg():
    """winget upgrades leave stale FFmpeg PATH entries (seen 19.11.2026): find a live ffmpeg.exe if needed."""
    found = shutil.which("ffmpeg")
    if found and shutil.which("ffprobe") and NIGHTLY_FFMPEG not in found:
        return
    pkgs = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    # yt-dlp's nightly ffmpeg (N-127043) hangs forever on the 30-input amix; a release build mixes in ~3 s
    cands = sorted(pkgs.glob("*FFmpeg*/*/bin/ffmpeg.exe"), key=lambda p: (NIGHTLY_FFMPEG in str(p), str(p)))
    for exe in cands:
        os.environ["PATH"] = str(exe.parent) + os.pathsep + os.environ["PATH"]
        return
    raise SystemExit("ffmpeg not found on PATH or under WinGet packages - install it (winget install Gyan.FFmpeg)")


def log(qc_dir, msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    with open(qc_dir / "run.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def prepare(rv, lid, work, grain):
    clip = rv.VIDEOS / lid / "clip"
    proj = work / "proj"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(clip, proj, ignore=shutil.ignore_patterns("renders", "render.log", "snapshots"))
    plan = build_plan(clip, rv.VIDEOS / lid / "build" / "beats")
    if not plan["opener"]:   # every course lesson starts on a beautiful opening image
        raise RuntimeError(f"no opening image for {lid}: run gen_openers.py {lid}, then build_video.py {lid}, and run again")
    (work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    apply(proj, plan, grain)
    return proj, plan


def render(rv, proj, silent):
    cmd = f'npx --yes {rv.HF} render -o "{silent}" --fps 30 --crf 20'
    r = subprocess.run(cmd, cwd=str(proj), shell=True, capture_output=True, text=True, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    (proj.parent / "render.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    if r.returncode or not Path(silent).exists():
        raise RuntimeError(f"render failed - see {proj.parent / 'render.log'}")


def verify(src, out, plan, sheet, frames=True):
    a, b = probe(src), probe(out)
    if abs(a["duration"] - b["duration"]) > DURATION_TOL or not b["audio"]:
        raise RuntimeError(f"bad output: duration {b['duration']} vs {a['duration']}, audio={b['audio']}")
    drift = compare_frames(src, out, plan) if frames else 0.0
    contact_sheet(out, plan, sheet)
    return drift


def reference_audio(rv, lid, work):
    """--cinematic-only: the regular edition's soundtrack (narration + the engine's soft SFX), without rendering
    its picture. Same mix as render_video.mux, so the cinematic audio is identical to a two-edition run."""
    audio = rv.VIDEOS / lid / "clip" / "assets" / "audio" / "lesson.m4a"
    (rv.VIDEOS / lid / "clip" / "renders").mkdir(exist_ok=True)   # sfx_track writes its WAV there; absent without a regular render
    fx = rv.sfx_track(lid, audio)
    ref = work / "reference.m4a"
    cmd = ["ffmpeg", "-y", "-nostdin", "-v", "error", "-i", str(audio)]
    if fx:
        cmd += ["-i", str(fx), "-filter_complex",
                "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.8:level=false[a]", "-map", "[a]"]
    else:
        cmd += ["-map", "0:a"]
    subprocess.run(cmd + ["-c:a", "aac", "-b:a", "160k", str(ref)], check=True, stdin=subprocess.DEVNULL)
    return ref


def do_lesson(rv, lid, args, out_root, qc_dir):
    src = rv.out_paths(lid)[0]
    if not src.exists() and not args.cinematic_only:
        return log(qc_dir, f"[{lid}] SKIP: original lesson not delivered yet ({src.name})") or "skip"
    if args.cinematic_only and not (rv.VIDEOS / lid / "build" / "BUILD_OK").exists():
        return log(qc_dir, f"[{lid}] SKIP: not built (run build_video.py {lid})") or "skip"
    dest = out_root / src.relative_to(rv.OUT)
    if dest.exists() and not args.force:
        return log(qc_dir, f"[{lid}] already done: {dest.name}") or "done"
    work = WORK_ROOT / rv.OUT.parent.name.encode("utf-8").hex()[:16] / lid
    t0 = time.time()
    proj, plan = prepare(rv, lid, work, args.grain)
    check_runtime(rv.HF, proj)
    log(qc_dir, f'[{lid}] planned: says={len(plan["says"])} stories={len(plan["stories"])} shots={len(plan["shots"])} nights={len(plan["nights"])}')
    if args.check_only:
        contact_sheet(None, plan, qc_dir / f"{dest.stem}.check.jpg", proj=proj, hf=rv.HF)
        shutil.rmtree(work, ignore_errors=True)
        return log(qc_dir, f"[{lid}] check-only OK: {qc_dir / (dest.stem + '.check.jpg')}") or "checked"
    render(rv, proj, work / "silent.mp4")
    mixed = work / "lesson.mp4"
    if args.cinematic_only:   # no regular edition: its soundtrack is mixed here, frames are checked by eye on the sheet
        src = reference_audio(rv, lid, work)
    n = mix(plan, src, work / "silent.mp4", mixed)
    drift = verify(src, mixed, plan, qc_dir / f"{dest.stem}.jpg", frames=not args.cinematic_only)
    check_first_frame(mixed)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(mixed, dest)
    thumbnail(mixed, plan, dest.with_suffix(".jpg"))
    shutil.rmtree(work, ignore_errors=True)
    log(qc_dir, f"[{lid}] DONE in {(time.time() - t0) / 60:.1f} min, {n} sfx, frame drift {drift:.3f} -> {dest}")
    return "made"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lessons", nargs="*", default=["all"])
    ap.add_argument("--course", default=".")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--check-only", action="store_true", help="plan + inject + runtime check + snapshots, no render")
    ap.add_argument("--grain", choices=["film", "light"], default="film")
    ap.add_argument("--cinematic-only", action="store_true",
                    help="no regular edition: render only the cinematic one, from the built project + narration")
    ap.add_argument("--out", help=f'output folder (default: <course>/{OUT_NAME})')
    args = ap.parse_args()
    build = find_build(args.course)
    sys.path.insert(0, str(build))
    import render_video as rv  # the course's own paths, titles and pinned HyperFrames version
    ensure_ffmpeg()
    out_root = Path(args.out) if args.out else rv.OUT.parent / OUT_NAME
    qc_dir = out_root / QC_DIR
    qc_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    for lid in rv.lesson_ids(args.lessons):
        try:
            results[lid] = do_lesson(rv, lid, args, out_root, qc_dir)
        except Exception as e:  # one broken lesson must not stop the other 37
            results[lid] = "FAILED"
            log(qc_dir, f"[{lid}] FAILED: {type(e).__name__}: {str(e)[:LOG_ERR_CHARS]}")
    failed = [k for k, v in results.items() if v == "FAILED"]
    log(qc_dir, f"summary: {sum(v == 'made' for v in results.values())} made, "
                f"{sum(v == 'done' for v in results.values())} already done, failed: {failed or 'none'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
