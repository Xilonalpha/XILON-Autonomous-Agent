# Durable job delivery

Terminal Telegram-originated jobs are reconciled into the existing deduplicated outbox. Interrupted jobs produce a warning, not a replay. Historical terminal jobs may be queued on first migration if no matching outbox entry exists. Telegram delivery remains at-least-once, not exactly-once. Invalid oversized input no longer blocks the update cursor.
