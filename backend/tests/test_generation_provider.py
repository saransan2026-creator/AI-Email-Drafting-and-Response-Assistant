import json

import httpx
import pytest

from app.generation import GenerationError, generate_ollama_reply, generate_reply
from app.models import Draft
from app.schemas import Length, Tone


def test_provider_response_and_unsupported_number(monkeypatch):
    draft = Draft(subject="Meeting", email_body="Can we meet Thursday?", instructions="Ask for a time.", tone=Tone.PROFESSIONAL, length=Length.SHORT)
    output = {"subject": "Re: Meeting", "body": "What time works on Thursday?", "warnings": []}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer example-key"
        assert request.url.path == "/v1/responses"
        payload = json.loads(request.content)
        assert payload["model"] == "test-model"
        assert "Can we meet Thursday?" in payload["input"]
        return httpx.Response(200, json={"output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(output)}]}]})

    original_client = httpx.Client
    monkeypatch.setattr("app.generation.httpx.Client", lambda **kwargs: original_client(transport=httpx.MockTransport(handler)))
    assert generate_reply(draft, "example-key", "test-model").body == output["body"]

    output["body"] = "Let's meet at 3:00 on Thursday."
    with pytest.raises(GenerationError, match="number absent"):
        generate_reply(draft, "example-key", "test-model")


def test_ollama_chat_response_and_missing_model(monkeypatch):
    draft = Draft(subject="Meeting", email_body="Can we meet Thursday?", instructions="Ask for a time.", tone=Tone.PROFESSIONAL, length=Length.SHORT)
    missing = False

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "http://127.0.0.1:11434/api/chat"
        payload = json.loads(request.content)
        assert payload["model"] == "gemma3:4b"
        assert payload["stream"] is False
        assert payload["format"] == "json"
        if missing:
            return httpx.Response(404, json={"error": "model not found"})
        reply = {"subject": "Re: Meeting", "body": "What time works on Thursday?", "warnings": []}
        return httpx.Response(200, json={"message": {"content": json.dumps(reply)}})

    original_client = httpx.Client
    monkeypatch.setattr("app.generation.httpx.Client", lambda **kwargs: original_client(transport=httpx.MockTransport(handler)))
    assert generate_ollama_reply(draft, "http://127.0.0.1:11434", "gemma3:4b").body == "What time works on Thursday?"
    missing = True
    with pytest.raises(GenerationError, match="ollama pull"):
        generate_ollama_reply(draft, "http://127.0.0.1:11434", "gemma3:4b")


def test_placeholder_signature_is_removed():
    from app.generation import validate_reply

    raw = json.dumps({"subject": "Re: Meeting", "body": "Hello Sam,\n\nThanks,\n[Your Name]", "warnings": []})
    assert validate_reply(raw, "Meeting").body == "Hello Sam,\n\nThanks,"
