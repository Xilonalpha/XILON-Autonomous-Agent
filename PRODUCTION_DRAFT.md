# Production draft staging

XILON_PRODUCTION_DRAFT_PACKAGES explicitly allowlists packages for production draft preparation. Existing provenance, signature, validation and explicit submit requirements remain. Commit uses changesNotSentForReview=True; no rollout or review submission is performed. /publish-reconcile ID reads remote track state without retrying uncertain writes. Console review and rollout remain separate owner actions. Live API behavior is untested.
