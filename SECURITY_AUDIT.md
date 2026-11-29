# Local security audit

/security-audit checks configured allowlists, mappings, quota syntax, cost attestations and permissions of configured database/environment paths without returning secret values. XILON_ENV_FILE is optional and must point to the actual service environment file to inspect it. Findings are advisory; remote scopes, billing and account permissions require live verification. No credentials are changed. Dashboard includes the audit and new bridge states.
