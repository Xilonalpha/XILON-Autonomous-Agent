# Candidate validation

Run `bash scripts/check-update.sh` from the existing checkout. It fetches main, creates a detached temporary worktree and separate virtual environment, installs dependencies and runs source checks and tests. It does not stop or restart systemd, migrate the production database or switch the live checkout. Requires network access and sufficient temporary disk space. Before activation, take a verified database backup and retain the old checkout and environment. Database rollback must be handled separately from code rollback; never overwrite a live database automatically.
