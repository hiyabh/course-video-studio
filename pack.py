# -*- coding: utf-8 -*-
"""Pack the skills under skill/ into course-video-studio.tar.gz (deterministic: sorted, fixed mtime/owner).
Each skill becomes a top-level folder in the archive: course-video-studio/ and course-cinematic/.

    python pack.py
"""
import gzip
import io
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "course-video-studio"
SKILLS = ("course-video-studio", "course-cinematic")
SRC = ROOT / "skill"
OUT = ROOT / f"{NAME}.tar.gz"
SKIP = {"__pycache__", ".DS_Store"}
MTIME = 1_700_000_000
TEXT = {".py", ".sh", ".md", ".js", ".css", ".json", ".txt", ".html", ""}   # "" = VERSION
CRLF, LF = b"\r\n", b"\n"


def files():
    return sorted(p for s in SKILLS for p in (SRC / s).rglob("*") if p.is_file() and not SKIP & set(p.parts))


def add(tar, path):
    info = tarfile.TarInfo(path.relative_to(SRC).as_posix())
    data = path.read_bytes()
    if path.suffix in TEXT:   # LF everywhere, whatever line endings git checked out on this machine
        data = data.replace(CRLF, LF)
    info.size, info.mtime, info.mode = len(data), MTIME, 0o644
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    tar.addfile(info, io.BytesIO(data))


def main():
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for p in files():
            add(tar, p)
    with gzip.GzipFile(OUT, "wb", mtime=MTIME) as gz:
        gz.write(buf.getvalue())
    print(f"{OUT.name}: {len(files())} files, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
