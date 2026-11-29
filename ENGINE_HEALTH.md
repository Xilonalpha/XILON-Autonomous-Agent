# Engine health

/engine-health and /dashboard expose persistent cycle failure counters and last successful cycle. Failed cycles back off independently. A successful cycle is not proof of external connectivity. Cycles remain sequential; slow network requests can still delay Telegram. Explicit slash commands are not automatically deferred on AI failure except read-only draft operations.
