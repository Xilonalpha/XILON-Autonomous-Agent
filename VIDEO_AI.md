# Video and AI providers

/campaign-video ID renders an eight-second silent vertical video from an existing campaign PNG using local FFmpeg. Requires libx264 and XILON_MEDIA_DIR. No automatic upload. Cerebras and OpenRouter are optional OpenAI-compatible adapters, disabled unless explicitly enabled, included in XILON_FREE_PROVIDERS and XILON_PROVIDER_ORDER, and configured with API keys and model IDs. OpenRouter requires :free suffix for every task model. Provider quotas and actual billing must be independently verified; local limits are not a billing guarantee.
