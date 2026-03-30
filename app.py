"""
Minimal OpenAI-compatible Chat Completions proxy with **streaming** (SSE).
Useful for 2026 agent UIs: browser/EventSource, Vercel AI SDK–style consumers, or local tools
that expect `text/event-stream` from a stable local URL.
"""
from __future__ import annotations

import os
from typing import Any, AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

DEFAULT_BASE = "https://api.openai.com/v1"

app = FastAPI(
    title="OpenAI-compatible SSE stream proxy",
    version="0.1.0",
    description="Forwards POST /v1/chat/completions with stream=true as SSE.",
)


def _upstream_url() -> str:
    return os.environ.get("OPENAI_BASE_URL", DEFAULT_BASE).rstrip("/")


def _api_key() -> str:
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        raise HTTPException(
            status_code=500,
            detail="OPENAI_API_KEY is not set (see .env.example)",
        )
    return key


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/chat/completions", response_model=None)
async def chat_completions(request: Request) -> StreamingResponse | JSONResponse:
    body: dict[str, Any] = await request.json()
    stream = bool(body.get("stream", False))

    headers = {
        "Authorization": f"Bearer {_api_key()}",
        "Content-Type": "application/json",
    }

    url = f"{_upstream_url()}/chat/completions"

    if not stream:
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(url, headers=headers, json=body)
        if r.status_code >= 400:
            raise HTTPException(status_code=r.status_code, detail=r.text[:2000])
        return JSONResponse(content=r.json(), status_code=r.status_code)

    client = httpx.AsyncClient(timeout=120.0)
    req = client.build_request("POST", url, headers=headers, json=body)
    resp = await client.send(req, stream=True)
    if resp.status_code >= 400:
        err = await resp.aread()
        await resp.aclose()
        await client.aclose()
        raise HTTPException(
            status_code=resp.status_code,
            detail=err.decode("utf-8", errors="replace")[:2000],
        )

    async def event_stream() -> AsyncIterator[bytes]:
        try:
            async for chunk in resp.aiter_bytes():
                yield chunk
        finally:
            await resp.aclose()
            await client.aclose()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/v1/models")
async def list_models() -> JSONResponse:
    """Optional passthrough for clients that probe /v1/models."""
    url = f"{_upstream_url()}/models"
    headers = {"Authorization": f"Bearer {_api_key()}"}
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, headers=headers)
    if r.status_code >= 400:
        raise HTTPException(status_code=r.status_code, detail=r.text[:2000])
    return JSONResponse(content=r.json(), status_code=r.status_code)
