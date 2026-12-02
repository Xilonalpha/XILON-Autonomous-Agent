#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(git rev-parse --show-toplevel)"
root="$PWD"
service=xilon-agent
candidate="$1"
[[ "$candidate" =~ ^[0-9a-f]{40}$ ]]
[[ -z "$(git status --porcelain --untracked-files=no)" ]]
exec 9>"$(git rev-parse --git-path xilon-update.lock)"
flock -n 9
old="$(git rev-parse HEAD)"
git fetch origin main
[[ "$candidate" == "$(git rev-parse origin/main)" ]]
git merge-base --is-ancestor "$old" "$candidate"
[[ "$XILON_DB" = /* && "$XILON_BACKUP_DIR" = /* ]]
[[ -x .venv/bin/python ]]
[[ "$(sudo systemctl show -p WorkingDirectory --value "$service")" == "$root" ]]
sudo systemctl is-active --quiet "$service"
stage="$(mktemp -d)"
next=""
keep_candidate=0
cleanup() {
    git -C "$root" worktree remove --force "$stage/source" 2>/dev/null || true
    rm -rf -- "$stage"
    if [[ "$keep_candidate" == 0 && -n "$next" ]]; then
        rm -rf -- "$next"
    fi
}
trap 'exit 130' INT
trap 'exit 143' TERM
trap cleanup EXIT
mkdir -p "$stage/test-home/backups" "$stage/test-home/artifacts" "$stage/test-home/media" "$stage/test-tmp"
git worktree add --detach "$stage/source" "$candidate"
candidate_env="$root/.venv-candidate-$candidate"
[[ ! -e "$candidate_env" && ! -L "$candidate_env" ]]
next="$candidate_env"
python3 -m venv "$next"
"$next/bin/python" -m pip install -r "$stage/source/requirements-core.txt" -r "$stage/source/requirements-work.txt"
"$next/bin/python" -m pip check
(cd "$stage/source"; "$next/bin/python" -m compileall -q xilon tests; env -i PATH=/usr/bin:/bin HOME="$stage/test-home" TMPDIR="$stage/test-tmp" XILON_DB="$stage/test-home/test.sqlite" XILON_BACKUP_DIR="$stage/test-home/backups" XILON_ARTIFACT_DIR="$stage/test-home/artifacts" XILON_MEDIA_DIR="$stage/test-home/media" "$next/bin/python" -m unittest discover -s tests -v)
(cd "$stage/source"; "$next/bin/python" -m xilon.deployment_gate)
previous="$root/.venv-previous-$(date +%s)"
[[ ! -e "$previous" ]]
[[ "$(git rev-parse HEAD)" == "$old" ]]
[[ -z "$(git status --porcelain --untracked-files=no)" ]]
live_pid="$(sudo systemctl show -p MainPID --value "$service")"
(cd "$stage/source"; "$next/bin/python" -m xilon.live_database_check "$live_pid")
[[ "$live_pid" == "$(sudo systemctl show -p MainPID --value "$service")" ]]
keep_candidate=1
sudo systemctl stop "$service"
if ! (cd "$stage/source"; "$next/bin/python" -m xilon.update_backup); then
    sudo systemctl start "$service"
    keep_candidate=0
    exit 1
fi
if ! git merge --ff-only "$candidate"; then
    sudo systemctl start "$service"
    exit 1
fi
if ! mv .venv "$previous"; then
    git checkout --detach "$old"
    sudo systemctl start "$service"
    exit 1
fi
if ! ln -s "$next" .venv; then
    mv "$previous" .venv
    git checkout --detach "$old"
    sudo systemctl start "$service"
    exit 1
fi
printf 'Previous commit %s; previous environment %s\n' "$old" "$previous"
if ! sudo systemctl start "$service"; then
    sudo systemctl stop "$service" || true
    echo 'Activation failed; reconcile before rollback.' >&2
    exit 1
fi
pid="$(sudo systemctl show -p MainPID --value "$service")"
sleep 10
if ! sudo systemctl is-active --quiet "$service" || [[ "$pid" == 0 || "$pid" != "$(sudo systemctl show -p MainPID --value "$service")" ]]; then
    sudo systemctl stop "$service" || true
    echo 'Health check failed; reconcile before rollback.' >&2
    exit 1
fi
printf 'Activated %s\n' "$candidate"
