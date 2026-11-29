# Release staging

Requires Java JDK tools jarsigner/keytool, a signed AAB from the authorized CI workflow, XILON_ARTIFACT_DIR, and XILON_UPLOAD_CERT_SHA256 (JSON mapping package to verified upload certificate SHA256). No signing keys are stored in this repository.

Commands: /ci-artifacts PIPELINE, /ci-download PIPELINE ARTIFACT_ID, /publish-prepare PACKAGE FILENAME internal, /publish-validate ID, /publish-submit ID, /publish-status ID.

Submission commits a draft release on an authorized testing track only; it does not activate rollout or guarantee Google approval. Existing releases are preserved; API may reject incompatible track states. Temporary edits can conflict with other console activity. Reconcile ambiguous failures manually. No production publication or local signing is implemented.
