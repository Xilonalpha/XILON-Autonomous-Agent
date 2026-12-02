#!/usr/bin/env bash
set -euo pipefail
umask 077
# Stage and test a candidate without changing the running installation.
cd "$(git rev-parse --show-toplevel)"
git fetch origin main
candidate="$(git rev-parse origin/main)"
stage="$(mktemp -d)"
root="$PWD"
cleanup() { git -C "$root" worktree remove --force "$stage/source" 2>/dev/null || true; rm -rf -- "$stage"; }
trap cleanup EXIT
mkdir -p "$stage/test-home/backups" "$stage/test-home/artifacts" "$stage/test-home/media" "$stage/test-tmp"
git worktree add --detach "$stage/source" "$candidate"
python3 -m venv "$stage/venv"
"$stage/venv/bin/python" -m pip install -r "$stage/source/requirements-core.txt" -r "$stage/source/requirements-work.txt"
"$stage/venv/bin/python" -m pip check
cd "$stage/source"
"$stage/venv/bin/python" -m compileall -q xilon tests
env -i PATH=/usr/bin:/bin HOME="$stage/test-home" TMPDIR="$stage/test-tmp" XILON_DB="$stage/test-home/test.sqlite" XILON_BACKUP_DIR="$stage/test-home/backups" XILON_ARTIFACT_DIR="$stage/test-home/artifacts" XILON_MEDIA_DIR="$stage/test-home/media" "$stage/venv/bin/python" -m unittest discover -s tests -v
printf 'Candidate tested: %s\nRunning service unchanged.\n' "$candidate"
