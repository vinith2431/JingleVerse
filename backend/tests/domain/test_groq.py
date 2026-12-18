import io
import json
from unittest.mock import Mock
import domain_harness
from domain import groq_provider as groq
from domain.catalog import load_catalog
from domain.planner import deterministic_plan


def test_groq_game(monkeypatch):
    monkeypatch.delenv("GROQ_PARAMETER", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(domain_harness, "FakePlannerProvider", lambda **kw: groq)
    opener = Mock()
    monkeypatch.setattr(groq.urllib.request, "build_opener", lambda *a: opener)
    plan = deterministic_plan({"cozy": 2, "competitive": 0, "playful": 1}, "short", load_catalog())
    response = {"choices": [{"message": {"content": json.dumps(plan)}}]}
    opener.open.return_value = io.BytesIO(json.dumps(response).encode())
    result = domain_harness.run_scenario(duration="short", simulate_provider_failure=False)
    assert result["plan"]["source"] == "groq"
    assert result["phase"] == "COMPLETE"
    req = opener.open.call_args.args[0]
    assert req.get_header("Authorization") == "Bearer test-key"
    assert b"test-key" not in req.data
    opener.open.side_effect = TimeoutError()
    result = domain_harness.run_scenario(duration="short", simulate_provider_failure=False)
    assert result["plan"]["source"] == "fallback"


def test_lambda_parameter(monkeypatch):
    import boto3
    client = Mock()
    client.get_parameter.return_value = {"Parameter": {"Value": "secret"}}
    monkeypatch.setattr(boto3, "client", lambda *a, **kw: client)
    monkeypatch.setenv("GROQ_PARAMETER", "/test")
    assert groq.api_key() == "secret"
    client.get_parameter.assert_called_once_with(Name="/test", WithDecryption=True)
