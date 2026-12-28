import json

import pytest
from botocore.exceptions import ClientError, NoCredentialsError

from app.config import Settings
from app.generation import GenerationError, generate_bedrock_reply, safe_bedrock_error_message
from app.models import Draft
from app.schemas import Length, Tone


def draft():
    return Draft(
        subject="Meeting request",
        email_body="Can we meet Thursday?",
        instructions="Ask for a time.",
        tone=Tone.PROFESSIONAL,
        length=Length.SHORT,
    )


def settings(**overrides):
    return Settings(database_url="postgresql+psycopg://localhost/test", use_aws_bedrock=True, _env_file=None, **overrides)


def test_default_provider_is_ollama_without_flag():
    config = Settings(database_url="postgresql+psycopg://localhost/test", _env_file=None)
    assert config.use_aws_bedrock is None
    assert config.ai_provider == "ollama"


def test_bedrock_uses_configured_region_model_credentials_and_shared_validation(monkeypatch):
    reply = {"subject": "Re: Meeting request", "body": "What time works on Thursday?", "warnings": []}

    class FakeClient:
        def converse(self, **kwargs):
            assert kwargs["modelId"] == "amazon.nova-micro-v1:0"
            assert kwargs["inferenceConfig"]["maxTokens"] == 700
            assert "Can we meet Thursday?" in kwargs["messages"][0]["content"][0]["text"]
            return {"output": {"message": {"content": [{"text": json.dumps(reply)}]}}}

    class FakeSession:
        def __init__(self, **kwargs):
            assert kwargs["region_name"] == "us-east-1"
            assert kwargs["aws_access_key_id"] == "test-access"
            assert kwargs["aws_secret_access_key"] == "test-secret"

        def client(self, service, config):
            assert service == "bedrock-runtime"
            assert config.retries["total_max_attempts"] == 1
            return FakeClient()

    monkeypatch.setattr("app.generation.boto3.Session", FakeSession)
    result = generate_bedrock_reply(draft(), settings(aws_access_key_id="test-access", aws_secret_access_key="test-secret"))
    assert result.body == reply["body"]

    reply["body"] = "Let's meet at 3:00 on Thursday."
    with pytest.raises(GenerationError, match="number absent"):
        generate_bedrock_reply(draft(), settings(aws_access_key_id="test-access", aws_secret_access_key="test-secret"))


def test_profile_and_model_id_can_be_selected_in_settings(monkeypatch):
    class FakeClient:
        def converse(self, **kwargs):
            assert kwargs["modelId"] == "amazon.nova-lite-v1:0"
            return {"output": {"message": {"content": [{"text": json.dumps({
                "subject": "Re: Meeting request",
                "body": "What time works on Thursday?",
                "warnings": [],
            })}]}}}

    class FakeSession:
        def __init__(self, **kwargs):
            assert kwargs["profile_name"] == "email-assistant"
            assert kwargs["region_name"] == "us-east-1"
            assert "aws_access_key_id" not in kwargs

        def client(self, service, config):
            return FakeClient()

    monkeypatch.setattr("app.generation.boto3.Session", FakeSession)
    result = generate_bedrock_reply(draft(), settings(aws_profile="email-assistant", bedrock_model_id="amazon.nova-lite-v1:0"))
    assert result.body == "What time works on Thursday?"


def test_partial_explicit_credentials_do_not_use_another_aws_identity(monkeypatch):
    def unexpected_session(**kwargs):
        raise AssertionError("AWS credential search must not start")

    monkeypatch.setattr("app.generation.boto3.Session", unexpected_session)
    with pytest.raises(GenerationError, match="Set both AWS_ACCESS_KEY_ID") as raised:
        generate_bedrock_reply(draft(), settings(aws_access_key_id="test-access"))
    assert raised.value.status_code == 503


@pytest.mark.parametrize(
    ("failure", "status"),
    [
        (NoCredentialsError(), 503),
        (ClientError({"Error": {"Code": "AccessDeniedException", "Message": "secret"}}, "Converse"), 503),
        (ClientError({"Error": {"Code": "ThrottlingException", "Message": "secret"}}, "Converse"), 429),
    ],
)
def test_bedrock_failures_are_safe_and_do_not_retry(monkeypatch, failure, status):
    calls = 0

    class FakeClient:
        def converse(self, **kwargs):
            nonlocal calls
            calls += 1
            raise failure

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        def client(self, service, config):
            return FakeClient()

    monkeypatch.setattr("app.generation.boto3.Session", FakeSession)
    with pytest.raises(GenerationError) as raised:
        generate_bedrock_reply(draft(), settings())
    assert raised.value.status_code == status
    assert "secret" not in str(raised.value)
    assert calls == 1


def test_bedrock_logs_safe_aws_diagnostics_without_email_or_credentials(monkeypatch, caplog):
    failure = ClientError({
        "Error": {
            "Code": "ValidationException",
            "Message": "Invocation with on-demand throughput is not supported. Can we meet Thursday? test-secret",
        },
        "ResponseMetadata": {"RequestId": "12345678-abcd-1234-abcd-123456789abc"},
    }, "Converse")

    class FakeClient:
        def converse(self, **kwargs):
            raise failure

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        def client(self, service, config):
            return FakeClient()

    monkeypatch.setattr("app.generation.boto3.Session", FakeSession)
    with pytest.raises(GenerationError, match="Bedrock rejected the request"):
        generate_bedrock_reply(draft(), settings(aws_access_key_id="test-access", aws_secret_access_key="test-secret"))
    assert "code=ValidationException" in caplog.text
    assert "On-demand throughput is not supported" in caplog.text
    assert "request_id=12345678-abcd-1234-abcd-123456789abc" in caplog.text
    assert "Can we meet Thursday?" not in caplog.text
    assert "test-secret" not in caplog.text
    assert "test-access" not in caplog.text


def test_unrecognized_aws_message_is_not_logged_verbatim():
    safe = safe_bedrock_error_message("Private email and token abc123")
    assert "Private email" not in safe
    assert "abc123" not in safe
