# Remediation queue

Configure XILON_REMEDIATION_TARGETS as JSON mapping each allowed package to an object with workflow and artifact strings. The workflow must also be explicitly allowed in XILON_WORKFLOWS. /remediation-queue derives candidates from stored incidents, never invents incidents or artifact names. /remediation-start INCIDENT PACKAGE explicitly starts one eligible flow using the existing persistent remediation engine. Unsupported or account obligations remain blocked. Readiness does not prove policy compliance or authorize publication.
