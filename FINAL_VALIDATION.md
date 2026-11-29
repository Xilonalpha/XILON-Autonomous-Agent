# Final validation gates

- Natural compound diagnostics: up to five known Romanian read-only clauses. Unknown clauses block execution before any step.
- External writes remain explicit and use existing provenance and reconciliation gates.
- Before deployment run `python -m compileall -q xilon tests` and `python -m unittest discover -s tests -v`.
- Verify configured Google Play packages, Gmail, GitHub permissions, artifact signing and social scopes on the actual server. Test Telegram owner commands and a non-production workflow before any release.
- An installed service and passing unit tests do not prove external API access or policy approval. No deployment or live publication was performed by this commit.
