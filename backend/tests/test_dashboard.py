import os
from datetime import datetime, timezone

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
    app = create_app(Settings(database_url=url, use_aws_bedrock=False, _env_file=None))
    with TestClient(app) as test_client:
        yield test_client


def test_dashboard_counts_statuses_trend_and_draft_list(client, monkeypatch):
    before = client.get("/api/v1/dashboard").json()
    pending = client.post("/api/v1/drafts", json={"subject": "Pending item", "email_body": "Hello", "instructions": "Reply"}).json()
    completed = client.post("/api/v1/drafts", json={"subject": "Completed item", "email_body": "Hello", "instructions": "Reply"}).json()

    monkeypatch.setattr("app.main.generate_ollama_reply", lambda *args: GeneratedReply(
        subject="Re: Completed item", body="Hello again", warnings=[],
    ))
    generated = client.post(f"/api/v1/drafts/{completed['id']}/generate")
    assert generated.status_code == 201
    assert generated.json()["provider"] == "ollama"

    after = client.get("/api/v1/dashboard").json()
    assert after["total_emails"] == before["total_emails"] + 2
    assert after["total_replies"] == before["total_replies"] + 1
    assert after["successful_generations"] == after["total_replies"]
    assert after["pending_drafts"] == before["pending_drafts"] + 1
    assert after["completed_drafts"] == before["completed_drafts"] + 1
    assert after["provider_usage"]["ollama"] == before["provider_usage"]["ollama"] + 1
    assert after["today_replies"] == before["today_replies"] + 1
    assert sum(point["count"] for point in after["trend"]) >= 1
    assert any(item["id"] == pending["id"] and item["status"] == "pending" for item in after["recent_drafts"])
    assert any(item["draft_id"] == completed["id"] for item in after["recent_replies"])

    pending_list = client.get("/api/v1/drafts", params={"status": "pending", "limit": 100}).json()
    assert any(item["id"] == pending["id"] for item in pending_list["items"])
    assert all(item["status"] == "pending" for item in pending_list["items"])
    completed_list = client.get("/api/v1/drafts", params={"status": "completed", "limit": 100}).json()
    assert any(item["id"] == completed["id"] for item in completed_list["items"])


def test_failure_is_recorded_without_a_reply_and_range_is_validated(client, monkeypatch):
    before = client.get("/api/v1/dashboard").json()
    draft = client.post("/api/v1/drafts", json={"email_body": "Hello", "instructions": "Reply"}).json()

    def fail(*args):
        raise GenerationError("Ollama did not return a valid reply.")

    monkeypatch.setattr("app.main.generate_ollama_reply", fail)
    response = client.post(f"/api/v1/drafts/{draft['id']}/generate")
    assert response.status_code == 502
    assert client.get(f"/api/v1/drafts/{draft['id']}/generations").json() == []
    after = client.get("/api/v1/dashboard").json()
    assert after["failed_generations"] == before["failed_generations"] + 1
    assert after["total_replies"] == before["total_replies"]

    today = datetime.now(timezone.utc).date().isoformat()
    assert client.get("/api/v1/dashboard", params={"from": today, "to": today}).status_code == 200
    assert client.get("/api/v1/dashboard", params={"from": "2025-01-02", "to": "2025-01-01"}).status_code == 422


def test_bedrock_usage_is_counted_with_a_mocked_reply(client, monkeypatch):
    before = client.get("/api/v1/dashboard").json()["provider_usage"]["bedrock"]
    draft = client.post("/api/v1/drafts", json={"email_body": "Hello", "instructions": "Reply"}).json()
    app = create_app(Settings(database_url=os.environ["TEST_DATABASE_URL"], use_aws_bedrock=True, _env_file=None))
    monkeypatch.setattr("app.main.generate_bedrock_reply", lambda *args: GeneratedReply(
        subject="Re: Hello", body="Thanks for writing.", warnings=[],
    ))
    with TestClient(app) as bedrock_client:
        response = bedrock_client.post(f"/api/v1/drafts/{draft['id']}/generate")
    assert response.status_code == 201
    assert response.json()["provider"] == "bedrock"
    assert client.get("/api/v1/dashboard").json()["provider_usage"]["bedrock"] == before + 1


def test_gemini_usage_is_counted_with_a_mocked_reply(client, monkeypatch):
    before = client.get("/api/v1/dashboard").json()["provider_usage"]["gemini"]
    draft = client.post("/api/v1/drafts", json={"email_body": "Hello", "instructions": "Reply"}).json()
    app = create_app(Settings(
        database_url=os.environ["TEST_DATABASE_URL"], ai_provider="gemini",
        use_aws_bedrock=None, gemini_api_key="test-key", _env_file=None,
    ))
    monkeypatch.setattr("app.main.generate_gemini_reply", lambda *args: GeneratedReply(
        subject="Re: Hello", body="Thanks for writing.", warnings=[],
    ))
    with TestClient(app) as gemini_client:
        response = gemini_client.post(f"/api/v1/drafts/{draft['id']}/generate")
    assert response.status_code == 201
    assert response.json()["provider"] == "gemini"
    assert client.get("/api/v1/dashboard").json()["provider_usage"]["gemini"] == before + 1
