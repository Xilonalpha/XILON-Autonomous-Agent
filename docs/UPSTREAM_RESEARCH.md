# Upstream integration research

Candidate projects (README-level research, not audited dependencies):

- https://github.com/devsemih/appstore-review-skill — rejection diagnosis, binary inspection, policy references; reported MIT. First priority: evaluate checks and fixtures.
- https://github.com/mjmirza/app-store-compliance — rejection patterns, preventive checks and deadlines. Verify licenses and source provenance before reuse.
- https://github.com/deonmenezes/mobile-app-skill — release orchestration. Verify individual component licenses before reuse.
- https://github.com/dudynets/AI-Review-Responder-Bot — review polling and reply workflow; reported MIT.

Official authority: https://support.google.com/googleplay/android-developer/answer/9842754

Integration gates: pin upstream commit, verify license, inspect source, port tests, sandbox execution, distinguish notice evidence from verified policy, never claim approval from static checks. No external code imported by this commit.
