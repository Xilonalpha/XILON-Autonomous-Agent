# Worker persistence

Linux workers acquire a nonblocking exclusive advisory lock beside the canonical database path before recovery. The lock is held for the process lifetime; do not delete its file while running. New worker files use umask 077 and Store uses SQLite FULL synchronous mode. Existing file permissions are not changed. This protects cooperating workers on a local filesystem, not unrelated processes or distributed deployments. Test on the actual server before deployment.
