"""xAI / Grok provider, speech-to-text, and the no-OpenAI companion path.

Every request is httpx.MockTransport. No key here is real, and none leaves the process.
"""

import json
from unittest.mock import patch

import httpx
import pytest

from freefall.audio import stt as stt_mod
from freefall.cli import STOCK_OPENAI_DECIDER, STOCK_OPENAI_STT, _config_from_args, build_parser, serve_notes
from freefall.config import Config
from freefall.providers import get_provider
from freefall.providers.base import Message, ProviderError
from freefall.providers.xai import DEFAULT_MODEL, XAIProvider
from freefall.types import Frame, ToolSpec

FRAME = Frame(b"jpg-bytes", 8, 4, 0.0)
MSGS = [Message("system", "sys"), Message("user", "click the search field")]


class _Bytes(httpx.AsyncByteStream):
    def __init__(self, data: bytes):
        self._data = data

    async def __aiter__(self):
        yield self._data


def _sse(events: list[dict]) -> bytes:
    parts = []
    for event in events:
        parts.append(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n")
    return "".join(parts).encode()


def _client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def _collect(provider, images=(FRAME,)):
    import asyncio

    async def go():
        return [
            chunk async for chunk in provider.stream(MSGS, images=images, tools=(ToolSpec("noop", "n"),), max_tokens=40)
        ]

    return asyncio.run(go())


def test_stock_defaults_match_config():
    """The xAI swap keys off these two strings. If a default moves, update both."""
    fresh = Config()
    assert fresh.decider == STOCK_OPENAI_DECIDER
    assert fresh.stt == STOCK_OPENAI_STT
    assert DEFAULT_MODEL == "grok-4.7"


def test_registry_default_model_base_url_and_alias(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "xai-test-key")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-must-not-be-used")
    monkeypatch.delenv("FREEFALL_XAI_REASONING", raising=False)
    p = get_provider("xai:grok-4.7", Config())
    assert p.name == "xai:grok-4.7"
    assert p.api_key == "xai-test-key"
    assert p.base_url == "https://api.x.ai/v1"
    assert p.supports_images is True
    assert p.reasoning == "low"
    alias = get_provider("grok:grok-4.6", Config())
    assert alias.name == "xai:grok-4.6" and alias.model == "grok-4.6"
    plain = get_provider("xai:grok-4.20-0309-non-reasoning", Config())
    assert plain.reasoning is None
    monkeypatch.setenv("FREEFALL_XAI_REASONING", "high")
    assert get_provider("xai:grok-4.5", Config()).reasoning == "high"


def test_missing_xai_key_does_not_read_openai(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-must-not-be-used")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    provider = get_provider("xai:grok-4.7", Config())
    assert provider.api_key is None
    with patch("httpx.AsyncClient") as client:
        with pytest.raises(ProviderError, match="XAI_API_KEY"):
            _collect(provider, images=())
        client.assert_not_called()


def test_responses_stream_sends_vision_and_skips_reasoning(monkeypatch):
    monkeypatch.delenv("FREEFALL_XAI_REASONING", raising=False)
    seen = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body = _sse(
            [
                {"type": "response.created", "response": {"id": "r", "status": "in_progress"}},
                {"type": "response.reasoning_summary_text.delta", "delta": "thinking about the button"},
                {"type": "response.output_text.delta", "delta": "click 10 "},
                {"type": "response.output_text.delta", "delta": "20\n"},
                {
                    "type": "response.completed",
                    "response": {"status": "completed", "usage": {"input_tokens": 11, "output_tokens": 4}},
                },
            ]
        )
        return httpx.Response(200, stream=_Bytes(body), headers={"content-type": "text/event-stream"})

    provider = XAIProvider("grok-4.7", api_key="xai-test-key", base_url="https://api.x.ai/v1")
    with patch("httpx.AsyncClient", return_value=_client(handle)):
        text = "".join(_collect(provider))
    assert text == "click 10 20\n"
    assert "thinking" not in text
    request = seen[0]
    assert request.url == "https://api.x.ai/v1/responses"
    assert request.headers["authorization"] == "Bearer xai-test-key"
    body = json.loads(request.content)
    assert body["model"] == "grok-4.7"
    assert body["stream"] is True
    assert body["max_output_tokens"] == 40
    assert body["reasoning"] == {"effort": "low"}
    assert body["tools"][0]["name"] == "noop"
    parts = body["input"][-1]["content"]
    assert parts[0]["type"] == "input_image"
    assert parts[0]["detail"] == "high"
    assert parts[0]["image_url"].startswith("data:image/jpeg;base64,")
    assert parts[1] == {"type": "input_text", "text": "click the search field"}
    assert provider.timing.input_tokens == 11
    assert provider.timing.output_tokens == 4
    assert provider.timing.first_token_at is not None


def test_non_reasoning_model_omits_the_reasoning_field():
    seen = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body = _sse(
            [
                {"type": "response.output_text.delta", "delta": "done\n"},
                {"type": "response.completed", "response": {"usage": {}}},
            ]
        )
        return httpx.Response(200, stream=_Bytes(body))

    provider = XAIProvider("grok-4.20-0309-non-reasoning", api_key="xai-test-key")
    with patch("httpx.AsyncClient", return_value=_client(handle)):
        assert _collect(provider, images=()) == ["done\n"]
    assert "reasoning" not in json.loads(seen[0].content)


def test_http_error_and_failed_event_are_provider_errors():
    provider = XAIProvider("grok-4.7", api_key="xai-test-key")
    with patch("httpx.AsyncClient", return_value=_client(lambda _: httpx.Response(401))):
        with pytest.raises(ProviderError, match="HTTP 401") as exc:
            _collect(provider, images=())
    assert "xai-test-key" not in str(exc.value)

    def failed(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_Bytes(_sse([{"type": "response.failed"}])))

    with patch("httpx.AsyncClient", return_value=_client(failed)):
        with pytest.raises(ProviderError, match="response.failed"):
            _collect(provider, images=())


def test_xai_stt_posts_wav_to_the_stt_endpoint(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "xai-test-key")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-must-not-be-used")
    seen = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"text": " abre o navegador ", "language": "pt", "duration": 0.4})

    import asyncio

    async def run():
        async with _client(handle) as client:
            with patch.object(stt_mod, "client", return_value=client):
                rec = stt_mod.make_stt("xai:", Config(stt_language="pt-BR"))
                assert rec.name == "xai:grok-voice-transcribe-2.0"
                return await rec.transcribe(b"\x00\x00" * 160, 16000)

    assert asyncio.run(run()) == "abre o navegador"
    assert str(seen[0].url) == "https://api.x.ai/v1/stt"
    assert seen[0].headers["authorization"] == "Bearer xai-test-key"
    raw = seen[0].content
    assert b'name="model"' in raw and b"grok-voice-transcribe-2.0" in raw
    assert b'name="language"' in raw and b"pt" in raw
    assert b'name="file"' in raw and b"RIFF" in raw
    assert b"sk-openai" not in raw


def test_xai_stt_alias_and_missing_key(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-must-not-be-used")
    rec = stt_mod.make_stt("grok:grok-voice-transcribe-2.0", Config())
    assert rec.name == "xai:grok-voice-transcribe-2.0"
    import asyncio

    with pytest.raises(stt_mod.MissingSTTKey) as exc:
        asyncio.run(rec.transcribe(b"\x00\x00" * 16, 16000))
    assert exc.value.vendor_label == "xAI"


def test_xai_planner_does_not_call_openai_for_safety_or_speech(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-must-not-be-used")
    monkeypatch.setenv("XAI_API_KEY", "xai-test-key")
    cfg = Config(provider="xai:grok-4.7")
    notes = "\n".join(serve_notes(cfg))
    assert cfg.decider == "structured:xai:grok-4.7"
    assert cfg.stt == "xai:grok-voice-transcribe-2.0"
    assert "does not call OpenAI" in notes
    assert "sk-openai" not in notes and "xai-test-key" not in notes
    # A second pass (serve after _config_from_args) must not repeat the swap.
    cfg.xai_align_notes = []
    again = "\n".join(serve_notes(cfg))
    assert "does not call OpenAI" not in again
    assert cfg.decider == "structured:xai:grok-4.7"
    assert "uses XAI_API_KEY" in again


def test_xai_keeps_explicit_checker_and_on_device_speech(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "xai-test-key")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-must-not-be-used")
    cfg = Config(provider="xai:grok-4.6", decider="local", stt="whisper-local")
    serve_notes(cfg)
    assert cfg.decider == "local"
    assert cfg.stt == "whisper-local"
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test-key")
    kept = Config(provider="grok:grok-4.3", decider="structured:gemini:gemini-3.1-flash-lite", stt="parakeet:v3")
    serve_notes(kept)
    assert kept.decider == "structured:gemini:gemini-3.1-flash-lite"
    assert kept.stt == "parakeet:v3"


def test_xai_without_a_key_uses_the_offline_checker_not_openai(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cfg = Config(provider="xai:grok-4.6")
    notes = "\n".join(serve_notes(cfg))
    assert cfg.decider == "local"
    assert cfg.stt == "xai:grok-voice-transcribe-2.0"
    assert "offline" in notes
    assert "openai:" not in cfg.decider and not cfg.stt.startswith("openai")


def test_cli_run_aligns_xai_and_honours_explicit_flags(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-must-not-be-used")
    monkeypatch.setenv("XAI_API_KEY", "xai-test-key")
    args = build_parser().parse_args(["run", "--provider", "xai:grok-4.5", "--text", "hi"])
    cfg = _config_from_args(args)
    assert cfg.decider == "structured:xai:grok-4.5"
    assert cfg.stt == "xai:grok-voice-transcribe-2.0"
    # serve prints the stashed notes once.
    assert any("structured:xai:grok-4.5" in n for n in serve_notes(cfg))
    explicit = build_parser().parse_args(
        [
            "run",
            "--provider",
            "xai:grok-4.20-0309-reasoning",
            "--decider",
            "local",
            "--stt",
            "parakeet:v3",
            "--text",
            "hi",
        ]
    )
    cfg = _config_from_args(explicit)
    assert cfg.provider == "xai:grok-4.20-0309-reasoning"
    assert cfg.decider == "local" and cfg.stt == "parakeet:v3"
