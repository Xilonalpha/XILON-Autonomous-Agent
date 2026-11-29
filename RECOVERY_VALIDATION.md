# Recovery matrix

The regression test covers every registered interrupted state across all eleven recovery tables, checks that recovery is idempotent and completed rows are preserved, and exercises the reconciliation report. It uses minimal isolated SQLite schemas, not live service calls. It does not prove remote operation outcomes or full schema migration compatibility.
