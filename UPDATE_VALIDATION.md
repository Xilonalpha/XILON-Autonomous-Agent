# Candidate validation

Run `bash scripts/check-update.sh` from the existing checkout. It fetches main, creates a detached temporary worktree and separate virtual environment, installs dependencies and runs source checks and tests. It does not stop or restart systemd, migrate the production database or switch the live checkout. Requires network access and sufficient temporary disk space. Before activation, take a verified database backup and retain the old checkout and environment. Database rollback must be handled separately from code rollback; never overwrite a live database automatically.

## Pre-activation snapshot

After candidate tests pass, stop the existing worker during a planned maintenance window. Using the existing virtual environment and explicitly configured XILON_DB and XILON_BACKUP_DIR, run `python -m xilon.update_backup` from the tested candidate source. The source must exist; it is opened read-only, checked and copied using SQLite backup. Record the returned snapshot filename before activation. Do not proceed if backup fails. Keep the old code and virtual environment. Do not automatically restore a database after a new worker has processed external operations; reconcile those operations first.

## Controlled activation

Run `bash scripts/activate-update.sh EXACT_COMMIT_SHA` only in a maintenance window on the existing systemd installation with service environment loaded and absolute database/backup paths. The script tests pinned main in a separate persistent virtual environment, stops the worker, snapshots SQLite and switches code/environment. It retains the old environment and commit. Failures before startup attempt recovery; after startup failures stop the service for reconciliation rather than automatically restoring data. Ten-second systemd status is not end-to-end health validation. Review disk capacity and retain old environment. Script not yet tested on server.

Activation additionally checks the systemd working directory, acquires its lock before reading the current revision, rechecks the checkout before stopping the service and checks that the main PID remains stable during the initial observation window. These are local safeguards, not proof of application health.
