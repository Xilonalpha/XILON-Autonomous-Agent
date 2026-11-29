# Publication conflict gate

Publication plans reject the same package and artifact hash across active or submitted plans, including different tracks. Executing or unreconciled plans block other artifacts for that package. Checks repeat inside an immediate SQLite transaction before insertion or execution. This is a conservative local guard; it does not verify remote version availability across all tracks. Existing duplicate plans require manual reconciliation. No automatic cancellation or release rollout is introduced.
