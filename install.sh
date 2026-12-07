#!/usr/bin/env bash
#
# Install the course skills into ~/.claude/skills/:
#   course-video-studio  - builds the course (syllabus, animated lessons, guide)
#   course-cinematic     - the optional cinematic edition of every lesson
#
#   curl -fsSL https://hiyabh.github.io/course-video-studio/install.sh | bash
#   curl -fsSL https://hiyabh.github.io/course-video-studio/install.sh | bash -s -- --update   (replace older copies)
#
set -euo pipefail

BASE="${SKILL_BASE:-https://hiyabh.github.io/course-video-studio}"   # override only for local testing
PKG="course-video-studio"
SKILLS="course-video-studio course-cinematic"
ROOT="${SKILLS_DIR:-${HOME}/.claude/skills}"   # override only for local testing
UPDATE="no"
[ "${1:-}" = "--update" ] && UPDATE="yes"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

if command -v curl >/dev/null 2>&1; then curl -fsSL "$BASE/$PKG.tar.gz" -o "$TMP/pkg.tar.gz"
elif command -v wget >/dev/null 2>&1; then wget -q "$BASE/$PKG.tar.gz" -O "$TMP/pkg.tar.gz"
else echo "ERROR: neither curl nor wget is available." >&2; exit 1
fi

tar -xzf "$TMP/pkg.tar.gz" -C "$TMP"
mkdir -p "$ROOT"
for NAME in $SKILLS; do
  DEST="$ROOT/$NAME"
  if [ ! -d "$TMP/$NAME" ]; then
    echo "ERROR: $NAME is missing from the package. Try again in a few minutes." >&2; exit 1
  fi
  if [ -e "$DEST" ] && [ "$UPDATE" != "yes" ]; then
    echo "skip: $DEST already exists. To replace it with the latest version run again with --update"
    continue
  fi
  rm -rf "$DEST"
  cp -r "$TMP/$NAME" "$DEST"
  echo "ok: $NAME installed in $DEST ($(cat "$DEST/VERSION" 2>/dev/null || cat "$TMP/course-video-studio/VERSION"))"
done
echo "Restart Claude Code, then ask it: תבנה לי קורס וידאו על ..."
