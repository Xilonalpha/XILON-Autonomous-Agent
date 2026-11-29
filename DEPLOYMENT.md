# XILON deployment

Run one worker on a trusted Docker host. Do not run the legacy marketing script simultaneously.

Create a local .env (never commit it) with TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, GEMINI_API_KEY, XILON_GITHUB_TOKEN, XILON_REPOSITORIES, XILON_WORKFLOWS, XILON_PACKAGES and optionally XILON_GMAIL_CREDENTIALS and XILON_PLAY_CREDENTIALS. JSON credentials must be valid single-line JSON. Grant only required permissions. Use a private Telegram chat with the bot.

Run:

```sh
chmod 600 .env
docker compose up -d --build
docker compose logs --tail=100 worker
```

SQLite persists in the xilon-data volume. Do not delete the volume. Stop the worker before taking a filesystem backup. Do not scale the worker to multiple replicas. Configure a trusted artifact mount separately before using AAB commands.

Test /pipeline-status only with an existing pipeline ID. Verify external credentials and permissions before authorizing writes. No automatic production release is implemented. Deployment does not guarantee uptime or successful external API access. Monitor container health and disk usage. Rotate compromised credentials immediately.
