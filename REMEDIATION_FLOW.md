# Autonomous remediation flow

/ remediate-flow (without the space after slash) takes INCIDENT PACKAGE WORKFLOW ARTIFACT_NAME. It queues policy source repair, isolated CI, bounded retries, artifact download and temporary Play validation. /remediate-status ID shows persistent state. Explicit owner initiation is required. No production release or approval claim. Interrupted launching/downloading/validating states require manual reconciliation. Only supported policy repair categories work.
