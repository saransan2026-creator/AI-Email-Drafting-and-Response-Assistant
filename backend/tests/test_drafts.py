import os
from datetime import datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def application():
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        pytest.fail("Set TEST_DATABASE_URL to a dedicated, migrated PostgreSQL test database.")
    return create_app(Settings(database_url=database_url, _env_file=None))


@pytest.fixture
def client(application):
    with TestClient(application) as test_client:
        yield test_client


def test_create_and_get_after_application_restart(application):
    payload = {
        "subject": "Project timeline",
        "email_body": "Could you confirm the timeline?\n\nThanks, Sam",
        "instructions": "Acknowledge the request.",
        "tone": "friendly",
        "length": "short",
    }
    with TestClient(application) as client:
        created = client.post("/api/v1/drafts", json=payload)
        assert created.status_code == 201
        draft = created.json()
        UUID(draft["id"])
        assert datetime.fromisoformat(draft["created_at"]).tzinfo is not None
        assert {key: draft[key] for key in payload} == payload
        assert created.headers["Location"] == f"/api/v1/drafts/{draft['id']}"

    with TestClient(application) as client:
        retrieved = client.get(created.headers["Location"])
        assert retrieved.status_code == 200
        assert retrieved.json() == draft


def test_defaults_and_optional_subject(client):
    response = client.post("/api/v1/drafts", json={"email_body": "Hello", "instructions": "Reply"})
    assert response.status_code == 201
    draft = response.json()
    assert draft["subject"] is None
    assert draft["tone"] == "professional"
    assert draft["length"] == "medium"


def test_update_saved_draft_and_get(client):
    original = {"subject": "Project timeline", "email_body": "Hello", "instructions": "Reply"}
    created = client.post("/api/v1/drafts", json=original).json()
    replacement = {
        "subject": "Updated timeline",
        "email_body": "Could you send the revised timeline?",
        "instructions": "Ask for the next update.",
        "tone": "friendly",
        "length": "short",
    }
    updated = client.put(f"/api/v1/drafts/{created['id']}", json=replacement)
    assert updated.status_code == 200
    assert {key: updated.json()[key] for key in replacement} == replacement
    assert updated.json()["id"] == created["id"]
    assert updated.json()["created_at"] == created["created_at"]
    assert client.get(f"/api/v1/drafts/{created['id']}").json() == updated.json()
    assert client.put(f"/api/v1/drafts/{created['id']}", json={**replacement, "email_body": " "}).status_code == 422
    assert client.get(f"/api/v1/drafts/{created['id']}").json() == updated.json()


def test_update_unknown_draft(client):
    payload = {"email_body": "Hello", "instructions": "Reply"}
    assert client.put(f"/api/v1/drafts/{uuid4()}", json=payload).status_code == 404


@pytest.mark.parametrize(
    "invalid_fields",
    [
        {"email_body": "  \n"},
        {"instructions": ""},
        {"tone": "casual"},
        {"length": "huge"},
        {"email_body": "a" * 20_001},
        {"email_body": "hello\x00world"},
    ],
)
def test_invalid_draft(client, invalid_fields):
    payload = {"email_body": "Hello", "instructions": "Reply"} | invalid_fields
    assert client.post("/api/v1/drafts", json=payload).status_code == 422


def test_unknown_draft(client):
    assert client.get(f"/api/v1/drafts/{uuid4()}").status_code == 404


def test_malformed_draft_id(client):
    assert client.get("/api/v1/drafts/invalid-id").status_code == 422


def test_health_and_readiness(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}
