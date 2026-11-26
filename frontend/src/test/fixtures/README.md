# Captured SSE samples

These are raw `text/event-stream` bodies captured from the running backend through Nginx on 2026-11-26 for the tool-count, document-question and unknown-fact prompts in the integration brief. Each request returned HTTP 200 and an `error` event because the local `.env` has no real Groq or Gemini API key. They are genuine transport samples for parser/error handling, not successful model answers. The same unavailable-provider event was verified through the Vite proxy.

Add successful live-provider samples here when a valid local provider key is configured; do not replace these failure samples.
