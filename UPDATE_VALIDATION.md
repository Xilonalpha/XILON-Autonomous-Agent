# Candidate validation

Run `bash scripts/check-update.sh` from the existing checkout. It fetches main, creates a detached temporary worktree and separate virtual environment, installs dependencies and runs source checks and tests. It does not stop or restart systemd, migrate the production database or switch the live checkout. Requires network access and sufficient temporary disk space. Before activation, take a verified database backup and retain the old checkout and environment. Database rollback must be handled separately from code rollback; never overwrite a live database automatically.

## Pre-activation snapshot

After candidate tests pass, stop the existing worker during a planned maintenance window. Using the existing virtual environment and explicitly configured XILON_DB and XILON_BACKUP_DIR, run `python -m xilon.update_backup` from the tested candidate source. The source must exist; it is opened read-only, checked and copied using SQLite backup. Record the returned snapshot filename before activation. Do not proceed if backup fails. Keep the old code and virtual environment. Do not automatically restore a database after a new worker has processed external operations; reconcile those operations first.
