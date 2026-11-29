# Release handoff

/handoff-validate REMEDIERE TRACK prepares and validates a draft from an already validated remediation, using existing provenance, signing and track checks. It never commits the Play edit. /handoff-status REMEDIERE shows the durable link to the publication plan. Duplicate handoffs are blocked, including interrupted preparing/validating states; inspect manually before any further action. Submission remains a separate explicit command. Live API validation is required before deployment.
