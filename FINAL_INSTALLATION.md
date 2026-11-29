# Final installation checklist

Keep the existing systemd worker running during staging. Do not paste credentials into chat or commit them.

1. Fetch origin/main and run the candidate check script from the reviewed revision.
2. Ensure the private service environment is available to the activation command, with absolute XILON_DB and XILON_BACKUP_DIR matching the live installation. Never source an untrusted file. Verify service configuration separately.
3. Provision private writable backup, artifact and media directories. Install ffmpeg and Java tools if required.
4. The activation script now runs the local deployment gate before stopping the worker. Resolve reported blockers; do not bypass the gate.
5. After controlled activation, verify /dashboard, /readiness, /connectivity, /database-check and /reconciliation in the private Telegram chat.
6. Configure Gmail read access, Play service account and explicit package/repository/workflow mappings. Test a real incident through draft repair, CI, signed artifact and temporary Play validation. Do not submit automatically.
7. Enable social platforms individually only after checking account identity, scopes and cost. Test drafts before authorized publication.

Local gate success is not external authentication or proof of free API use. The shell environment must match the systemd service environment; this is an operator responsibility. No server activation is performed by this commit.
