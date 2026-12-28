import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.generation import GenerationError
from app.main import create_app
from app.schemas import GeneratedReply


@pytest.fixture
def client():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("Set TEST_DATABASE_URL to a dedicated, migrated PostgreSQL test database.")
    app = create_app(Settings(database_url=url, ai_provider="openai", openai_api_key="test-key", _env_file=None))
    with TestClient(app) as test_client:
        yield test_client


def new_draft(client: TestClient) -> str:
    response = client.post("/api/v1/drafts", json={
        "subject": "Meeting request",
        "email_body": "Can we meet Thursday?",
        "instructions": "Ask what time works on Thursday.",
    })
    assert response.status_code == 201
    return response.json()["id"]


def test_generation_persists_and_lists(client, monkeypatch):
    draft_id = new_draft(client)

    def fake_generate(draft, api_key, model):
        assert draft.id.hex == draft_id.replace("-", "")
        assert api_key == "test-key"
        return GeneratedReply(subject="Re: Meeting request", body="What time works for you on Thursday?", warnings=[])

    monkeypatch.setattr("app.main.generate_reply", fake_generate)
    result = client.post(f"/api/v1/drafts/{draft_id}/generate")
    assert result.status_code == 201
    generation = result.json()
    assert generation["body"] == "What time works for you on Thursday?"
    assert generation["draft_id"] == draft_id

    history = client.get(f"/api/v1/drafts/{draft_id}/generations")
    assert history.status_code == 200
    assert generation in history.json()

    edited = client.patch(f"/api/v1/drafts/{draft_id}/generations/{generation['id']}", json={
        "subject": "New subject", "body": "Could we meet Thursday afternoon?",
    })
    assert edited.status_code == 200
    assert edited.json()["edited_body"] == "Could we meet Thursday afternoon?"
    assert edited.json()["body"] == generation["body"]
    assert client.get(f"/api/v1/drafts/{draft_id}/generations").json()[0]["edited_subject"] == "New subject"


def test_missing_draft(client):
    draft_id = uuid4()
    assert client.post(f"/api/v1/drafts/{draft_id}/generate").status_code == 404
    assert client.get(f"/api/v1/drafts/{draft_id}/generations").status_code == 404


def test_provider_failure_does_not_save_generation(client, monkeypatch):
    draft_id = new_draft(client)

    def fail(*args):
        raise GenerationError("provider failed")

    monkeypatch.setattr("app.main.generate_reply", fail)
    assert client.post(f"/api/v1/drafts/{draft_id}/generate").status_code == 502
    assert client.get(f"/api/v1/drafts/{draft_id}/generations").json() == []


def test_missing_key_returns_clear_error(client):
    draft_id = new_draft(client)
    app = create_app(Settings(database_url=os.environ["TEST_DATABASE_URL"], ai_provider="openai", openai_api_key=None, _env_file=None))
    with TestClient(app) as keyless_client:
        response = keyless_client.post(f"/api/v1/drafts/{draft_id}/generate")
    assert response.status_code == 503


def test_ollama_generation_without_openai_key(client, monkeypatch):
    draft_id = new_draft(client)
    app = create_app(Settings(database_url=os.environ["TEST_DATABASE_URL"], ai_provider="ollama", openai_api_key=None, _env_file=None))

    def fake_ollama(draft, base_url, model):
        assert draft.id.hex == draft_id.replace("-", "")
        assert base_url == "http://127.0.0.1:11434"
        return GeneratedReply(subject="Re: Meeting request", body="What time works for you on Thursday?", warnings=[])

    monkeypatch.setattr("app.main.generate_ollama_reply", fake_ollama)
    with TestClient(app) as local_client:
        response = local_client.post(f"/api/v1/drafts/{draft_id}/generate")
    assert response.status_code == 201
    assert response.json()["model_name"] == "gemma3:4b"


def test_gemini_selection_uses_only_gemini(client, monkeypatch):
    draft_id = new_draft(client)
    app = create_app(Settings(
        database_url=os.environ["TEST_DATABASE_URL"], ai_provider="gemini",
        use_gemini=True, use_aws_bedrock=False, gemini_api_key="test-key", gemini_model="gemini-3.5-flash-lite",
        _env_file=None,
    ))

    def fake_gemini(draft, api_key, model):
        assert api_key == "test-key"
        assert model == "gemini-3.5-flash-lite"
        return GeneratedReply(subject="Re: Meeting request", body="What time works on Thursday?", warnings=[])

    monkeypatch.setattr("app.main.generate_gemini_reply", fake_gemini)
    monkeypatch.setattr("app.main.generate_ollama_reply", lambda *args: pytest.fail("Ollama must not be called"))
    monkeypatch.setattr("app.main.generate_bedrock_reply", lambda *args: pytest.fail("Bedrock must not be called"))
    with TestClient(app) as gemini_client:
        response = gemini_client.post(f"/api/v1/drafts/{draft_id}/generate")
    assert response.status_code == 201
    assert response.json()["provider"] == "gemini"
    assert response.json()["model_name"] == "gemini-3.5-flash-lite"


def test_gemini_without_key_makes_no_provider_call(client, monkeypatch):
    draft_id = new_draft(client)
    app = create_app(Settings(
        database_url=os.environ["TEST_DATABASE_URL"], ai_provider="gemini",
        use_aws_bedrock=None, gemini_api_key=None, _env_file=None,
    ))
    monkeypatch.setattr("app.main.generate_gemini_reply", lambda *args: pytest.fail("No request expected"))
    with TestClient(app) as gemini_client:
        response = gemini_client.post(f"/api/v1/drafts/{draft_id}/generate")
    assert response.status_code == 503
    assert "Gemini API key" in response.json()["detail"]


def test_bedrock_false_still_selects_ollama_when_gemini_is_configured(client, monkeypatch):
    draft_id = new_draft(client)
    app = create_app(Settings(
        database_url=os.environ["TEST_DATABASE_URL"], ai_provider="gemini",
        use_gemini=False, use_aws_bedrock=False, gemini_api_key="test-key", _env_file=None,
    ))
    monkeypatch.setattr("app.main.generate_ollama_reply", lambda *args: GeneratedReply(
        subject="Re: Meeting request", body="What time works on Thursday?", warnings=[],
    ))
    monkeypatch.setattr("app.main.generate_gemini_reply", lambda *args: pytest.fail("Gemini must not be called"))
    with TestClient(app) as local_client:
        response = local_client.post(f"/api/v1/drafts/{draft_id}/generate")
    assert response.status_code == 201
    assert response.json()["provider"] == "ollama"


@pytest.mark.parametrize("flag", [False, None])
def test_ollama_remains_default_and_never_calls_bedrock(client, monkeypatch, flag):
    draft_id = new_draft(client)
    app = create_app(Settings(
        database_url=os.environ["TEST_DATABASE_URL"],
        ai_provider="openai" if flag is False else "ollama",
        use_aws_bedrock=flag,
        _env_file=None,
    ))

    def fake_ollama(*args):
        return GeneratedReply(subject="Re: Meeting request", body="What time works on Thursday?", warnings=[])

    def forbidden_bedrock(*args):
        pytest.fail("Bedrock must not be called when the flag is disabled")

    monkeypatch.setattr("app.main.generate_ollama_reply", fake_ollama)
    monkeypatch.setattr("app.main.generate_bedrock_reply", forbidden_bedrock)
    with TestClient(app) as local_client:
        response = local_client.post(f"/api/v1/drafts/{draft_id}/generate")
    assert response.status_code == 201
    assert response.json()["model_name"] == "gemma3:4b"


def test_bedrock_flag_uses_only_bedrock(client, monkeypatch):
    draft_id = new_draft(client)
    app = create_app(Settings(
        database_url=os.environ["TEST_DATABASE_URL"],
        ai_provider="ollama",
        use_aws_bedrock=True,
        aws_region="us-east-1",
        bedrock_model_id="amazon.nova-micro-v1:0",
        _env_file=None,
    ))

    def fake_bedrock(draft, config):
        assert draft.id.hex == draft_id.replace("-", "")
        assert config.aws_region == "us-east-1"
        return GeneratedReply(subject="Re: Meeting request", body="What time works on Thursday?", warnings=[])

    def forbidden_ollama(*args):
        pytest.fail("Ollama must not be called when Bedrock is selected")

    monkeypatch.setattr("app.main.generate_bedrock_reply", fake_bedrock)
    monkeypatch.setattr("app.main.generate_ollama_reply", forbidden_ollama)
    with TestClient(app) as bedrock_client:
        response = bedrock_client.post(f"/api/v1/drafts/{draft_id}/generate")
        history = bedrock_client.get(f"/api/v1/drafts/{draft_id}/generations")
    assert response.status_code == 201
    assert response.json()["model_name"] == "amazon.nova-micro-v1:0"
    assert response.json() in history.json()


def test_bedrock_failure_never_falls_back_or_saves(client, monkeypatch):
    draft_id = new_draft(client)
    app = create_app(Settings(database_url=os.environ["TEST_DATABASE_URL"], use_aws_bedrock=True, _env_file=None))

    def fail_bedrock(*args):
        raise GenerationError("Bedrock request limit reached. Try again later.", 429)

    def forbidden_ollama(*args):
        pytest.fail("Bedrock failure must not trigger an Ollama call")

    monkeypatch.setattr("app.main.generate_bedrock_reply", fail_bedrock)
    monkeypatch.setattr("app.main.generate_ollama_reply", forbidden_ollama)
    with TestClient(app) as bedrock_client:
        response = bedrock_client.post(f"/api/v1/drafts/{draft_id}/generate")
        history = bedrock_client.get(f"/api/v1/drafts/{draft_id}/generations")
    assert response.status_code == 429
    assert history.json() == []
