# openai-sse-stream-proxy

Tiny **FastAPI** service that forwards **OpenAI-compatible** `POST /v1/chat/completions` to your provider and preserves **`stream: true`** as **server-sent events** (`text/event-stream`). Fits modern **2026 agent** and **chat UI** patterns where the browser or a local SDK consumes chunked SSE instead of buffering full JSON.

Also exposes `GET /v1/models` and `GET /health`.

## Why use it

- Point a local app at `http://127.0.0.1:8787` instead of hitting the vendor API directly from the browser.
- Swap providers by changing `OPENAI_BASE_URL` (OpenAI, Azure OpenAI, or other OpenAI-compatible gateways).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...
# optional: export OPENAI_BASE_URL=https://api.openai.com/v1
uvicorn app:app --host 127.0.0.1 --port 8787
```

## Usage

**Non-streaming** — returns normal JSON from the upstream API.

**Streaming** — send `stream: true`; the response is proxied as SSE chunks (same wire format as OpenAI streaming).

Example:

```bash
curl -N http://127.0.0.1:8787/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4o-mini",
    "stream": true,
    "messages": [{"role": "user", "content": "Say hello in one short sentence."}]
  }'
```

## Security

- Run on **localhost** only unless you add TLS and auth.
- Never commit `.env`; use `.env.example` as a template.

## License

MIT
