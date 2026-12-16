"""Stream text commands from the xAI Responses API (Grok).

xAI's current text API is OpenAI-compatible Responses at
``https://api.x.ai/v1/responses`` (Chat Completions still exists and is
marked legacy). Vision input is an ``input_image`` part whose ``image_url``
is a JPEG data URL; ``detail: high`` keeps small UI targets readable.
Streaming events match the Responses SSE shape: answer text arrives as
``response.output_text.delta``. Reasoning summaries
(``response.reasoning_summary_text.delta``) are ignored so they are never
parsed as commands.

Grok 4.7 (the default) takes text and images and reasons at ``high`` effort
unless told otherwise. High effort can spend the planner's token budget
before a command line is written, so this adapter asks for ``low`` effort
(xAI's setting for latency-sensitive agents). ``FREEFALL_XAI_REASONING``
overrides it (``low``, ``medium``, ``high``, ``xhigh``; ``none`` only on
models that accept it, such as grok-4.3). Models whose id contains
``non-reasoning`` are sent no reasoning field.

The key is ``XAI_API_KEY`` only. An ``OPENAI_API_KEY`` in the environment is
never read and never sent.
"""

from __future__ import annotations

import base64
import json
import os
from dataclasses import asdict

import httpx

from .base import Frame, Message, ProviderError, StreamTiming

DEFAULT_MODEL = "grok-4.7"
DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_REASONING = "low"
# grok-4.7 / 4.6 accept these; grok-4.3 also accepts "none". Sent as-is.
_EFFORTS = {"none", "low", "medium", "high", "xhigh"}


def image_part(frame: Frame) -> dict:
    data = base64.b64encode(frame.jpeg).decode("ascii")
    return {
        "type": "input_image",
        "image_url": "data:image/jpeg;base64," + data,
        "detail": "high",
    }


def inputs(messages, images) -> list[dict]:
    items = [{"role": m.role, "content": m.content} for m in messages]
    if images:
        if not items or items[-1]["role"] != "user":
            items.append({"role": "user", "content": ""})
        text = items[-1]["content"]
        parts = [image_part(f) for f in images]
        if text:
            parts.append({"type": "input_text", "text": text})
        items[-1]["content"] = parts
    return items


def reasoning_effort(model: str, requested: str | None = None) -> str | None:
    """Effort to send, or None when this model must not be given one.

    Non-reasoning model ids reject a reasoning field. Anything else gets the
    requested effort, or ``low`` when it is missing or not a known level.
    """
    if "non-reasoning" in model.lower():
        return None
    effort = (requested if requested is not None else os.environ.get("FREEFALL_XAI_REASONING", "")).strip().lower()
    if effort not in _EFFORTS:
        effort = DEFAULT_REASONING
    return effort


class XAIProvider:
    supports_images = True
    supports_audio_in = False
    vendor = "xai"

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        api_key: str | None = None,
        base_url: str = DEFAULT_BASE_URL,
        reasoning: str | None = None,
    ):
        self.model = model or DEFAULT_MODEL
        self.name = f"xai:{self.model}"
        self.api_key = api_key
        self.base_url = (base_url or DEFAULT_BASE_URL).rstrip("/")
        self.reasoning = reasoning_effort(self.model, reasoning)
        self.timing = StreamTiming()

    async def stream(self, messages: list[Message], *, images=(), tools=(), max_tokens=800):
        self.timing = StreamTiming()
        key = self.api_key
        if not key:
            raise ProviderError("no xAI API key (set XAI_API_KEY)")
        body: dict = {
            "model": self.model,
            "input": inputs(messages, images),
            "stream": True,
            "max_output_tokens": max_tokens,
        }
        if self.reasoning:
            body["reasoning"] = {"effort": self.reasoning}
        if tools:
            body["tools"] = [{"type": "function", **asdict(t)} for t in tools]
        # Reasoning models can pause before the first answer token. The read
        # timeout is per chunk, not a cap on the whole reply.
        timeout = httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/responses",
                headers={"Authorization": f"Bearer {key}", "content-type": "application/json"},
                json=body,
            ) as response:
                self.timing.mark_headers()
                if not response.is_success:
                    raise ProviderError(f"xAI Responses: HTTP {response.status_code}")
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if not data:
                        continue
                    if data == "[DONE]":
                        self.timing.mark_done()
                        return
                    try:
                        event = json.loads(data)
                    except json.JSONDecodeError as exc:
                        raise ProviderError("xAI Responses: response was not JSON") from exc
                    kind = event.get("type")
                    if kind == "response.output_text.delta":
                        text = event.get("delta") or ""
                        if text:
                            self.timing.mark_token()
                            yield text
                    elif kind == "response.completed":
                        self.timing.mark_done()
                        usage = (event.get("response") or {}).get("usage") or {}
                        self.timing.input_tokens = usage.get("input_tokens")
                        self.timing.output_tokens = usage.get("output_tokens")
                        return
                    elif kind in (
                        "error",
                        "response.failed",
                        "response.incomplete",
                        "response.refusal.done",
                    ):
                        raise ProviderError(f"xAI Responses: {kind}")
                raise ProviderError("xAI Responses stream ended prematurely")


def create(model, config):
    return XAIProvider(
        model or DEFAULT_MODEL,
        api_key=config.api_key("xai"),
        base_url=config.base_url("xai") or DEFAULT_BASE_URL,
    )
