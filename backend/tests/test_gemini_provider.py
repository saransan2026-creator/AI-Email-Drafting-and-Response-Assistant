import json

import httpx
import pytest

from app.generation import GenerationError, generate_gemini_reply
from app.config import Settings
from app.main import select_provider
from app.models import Draft
from app.schemas import Length, Tone


def draft():
    return Draft(
        subject="Meeting request",
        email_body="Can we meet Thursday?",
        instructions="Ask what time works.",
        tone=Tone.PROFESSIONAL,
        length=Length.SHORT,
    )


@pytest.mark.parametrize(("provider", "gemini_flag", "bedrock_flag", "selected"), [
    ("ollama", True, False, "gemini"),
    ("gemini", False, False, "ollama"),
    ("gemini", None, None, "gemini"),
    ("ollama", False, None, "ollama"),
    ("ollama", False, True, "bedrock"),
    ("openai", False, None, "openai"),
])
def test_gemini_flag_preserves_existing_provider_selection(provider, gemini_flag, bedrock_flag, selected):
    config = Settings(
        database_url="postgresql+psycopg://localhost/test", ai_provider=provider,
        use_gemini=gemini_flag, use_aws_bedrock=bedrock_flag, _env_file=None,
    )
    assert select_provider(config) == selected


def test_conflicting_provider_flags_fail_before_any_request():
    with pytest.raises(ValueError, match="only one of USE_GEMINI and USE_AWS_BEDROCK"):
        Settings(
            database_url="postgresql+psycopg://localhost/test", use_gemini=True,
            use_aws_bedrock=True, _env_file=None,
        )


def test_gemini_uses_configured_model_and_shared_validation(monkeypatch):
    reply = {"subject": "Re: Meeting request", "body": "What time works on Thursday?", "warnings": []}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1beta/models/gemini-3.5-flash-lite:generateContent"
        assert request.headers["x-goog-api-key"] == "test-key"
        assert "test-key" not in str(request.url)
        payload = json.loads(request.content)
        assert "Can we meet Thursday?" in payload["contents"][0]["parts"][0]["text"]
        assert "Never invent" in payload["systemInstruction"]["parts"][0]["text"]
        assert payload["generationConfig"]["responseMimeType"] == "application/json"
        assert "tools" not in payload
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(reply)}]}}]})

    original_client = httpx.Client
    monkeypatch.setattr("app.generation.httpx.Client", lambda **kwargs: original_client(transport=httpx.MockTransport(handler)))
    assert generate_gemini_reply(draft(), "test-key", "gemini-3.5-flash-lite").body == reply["body"]

    reply["body"] = "Let's meet at 3:00 on Thursday."
    with pytest.raises(GenerationError, match="number absent"):
        generate_gemini_reply(draft(), "test-key", "gemini-3.5-flash-lite")


@pytest.mark.parametrize(("status", "expected"), [
    (401, "access was denied"),
    (403, "access was denied"),
    (404, "model is unavailable"),
    (429, "request limit reached"),
    (500, "could not generate"),
])
def test_gemini_errors_are_safe_and_do_not_retry(monkeypatch, status, expected):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status, json={"error": {"message": "Private email test-key"}})

    original_client = httpx.Client
    monkeypatch.setattr("app.generation.httpx.Client", lambda **kwargs: original_client(transport=httpx.MockTransport(handler)))
    with pytest.raises(GenerationError, match=expected) as raised:
        generate_gemini_reply(draft(), "test-key", "gemini-3.5-flash-lite")
    assert "Private email" not in str(raised.value)
    assert "test-key" not in str(raised.value)
    assert calls == 1


def test_invalid_gemini_model_makes_no_request(monkeypatch):
    monkeypatch.setattr("app.generation.httpx.Client", lambda **kwargs: pytest.fail("No request expected"))
    with pytest.raises(GenerationError, match="model ID is invalid"):
        generate_gemini_reply(draft(), "test-key", "https://example.com")


def test_gemini_incomplete_response_is_safe(monkeypatch):
    original_client = httpx.Client
    monkeypatch.setattr("app.generation.httpx.Client", lambda **kwargs: original_client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"candidates": []})),
    ))
    with pytest.raises(GenerationError, match="incomplete reply"):
        generate_gemini_reply(draft(), "test-key", "gemini-3.5-flash-lite")
