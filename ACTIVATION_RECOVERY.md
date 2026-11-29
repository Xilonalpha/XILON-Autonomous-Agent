# Activation recovery

Failed staging removes only the newly allocated candidate environment, allowing a retry. Existing candidate paths (including symlinks) are rejected and preserved. Once maintenance begins, the candidate environment is retained for investigation, except after backup failure and successful restart of the old service. Interruptions during maintenance still require manual reconciliation; no automatic database rollback is attempted. This change does not exercise systemd or the live server.
