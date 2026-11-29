# Operational configuration

Use config/agent.env.example as an inventory, not as a replacement for the working private systemd environment. Keep its permissions 0600. Preserve existing credentials; rotate any previously exposed credentials.

Configure Telegram and GitHub first, then Gmail read-only OAuth and Android Publisher service-account credentials. JSON values must be single-line and correctly quoted for systemd EnvironmentFile syntax. Confirm package IDs, repository names, workflow filenames and artifact names against actual sources before populating mappings. Do not invent targets or certificate fingerprints.

Set absolute storage paths matching the live database and private writable directories. Run the deployment gate and candidate tests before activation. After activation use /readiness and /connectivity. Read access does not establish write permissions. Enable Play monitoring only after Gmail is verified. Start one eligible remediation with /remediation-queue and /remediation-start INCIDENT PACKAGE. Review the resulting CI and signed artifact before temporary Play validation.

Social adapters remain disabled by default. Configure each platform separately and attest no-cost access only after checking its actual account terms. No credentials, account identifiers or production permissions are supplied by this template.
