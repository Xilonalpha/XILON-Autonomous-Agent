# Play compliance workflow

Configure authorized packages, repository mapping, Gmail read-only OAuth and Android Publisher service account on the server. Never commit credentials.

1. /play-scan and /play-incidents
2. /play-account or /play-portfolio
3. /play-plan INCIDENT and /play-diagnose INCIDENT
4. /play-sources INCIDENT PACKAGE; /privacy-audit REPO; /billing-audit PACKAGE
5. /play-repair INCIDENT PACKAGE creates an unverified Kotlin/Java draft. Use its job ID with /pipeline-start ID WORKFLOW to create an isolated draft PR and run CI.
6. /pipeline-status ID checks the matching commit. CI success is not policy approval.
7. For listing text changes, /listing-prepare PACKAGE LANGUAGE JSON, /listing-validate ID, /listing-submit ID.

Limitations: no automatic legal declarations, visual attachment analysis, device checkout test, review-status API, or production release approval. Static privacy signals do not establish actual data handling. Temporary Play edits may conflict with console edits. Test on a dedicated app before enabling writes.
