# Communication hardening

Shared best-effort redaction covers CI excerpts and Telegram result delivery, including configured secret values, bearer tokens and PEM private keys. Developer API and Telegram requests reject redirects and non-2xx responses. GitHub log downloads retain their existing redirect behavior because the endpoint uses signed download URLs. This is not comprehensive data-loss prevention: encoded, fragmented or unknown secrets and stored job payloads require further review.
