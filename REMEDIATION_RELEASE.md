# Remediation release bridge

Use /remediate-release ID TRACK after validated remediation. This prepares a publication plan only. Existing explicit validation and submission commands remain required. The submitted version must match the validated version; version evidence is persisted before the remote commit. Concurrent active or unresolved remediation flows for one package are rejected. AI retries are bounded. No policy approval is inferred from CI or upload validation.
