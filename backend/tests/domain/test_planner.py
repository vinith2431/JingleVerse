import json

import pytest

from domain.catalog import load_catalog
from domain.planner import (
    aggregate_vibes,
    deterministic_plan,
    generate_plan,
    validate_plan,
)
from domain_port import DomainError


class StubProvider:
    def __init__(self, response):
        self.response = response
        self.requests = []

    def build_request(self, aggregate, duration, catalog):
        return {
            "aggregate": dict(aggregate),
            "duration": duration,
            "packIds": [p["id"] for p in catalog["quizPacks"]],
        }

    def invoke_plan(self, request):
        self.requests.append(request)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def test_aggregate_vibes_handles_missing_and_mixed():
    members = {
        "a": {"displayName": "Ash", "vibe": "cozy"},
        "b": {"displayName": "Bea", "vibe": None},
        "c": {"displayName": "Cam", "vibe": "playful"},
        "d": {"displayName": "Dan", "vibe": "playful"},
    }
    assert aggregate_vibes(members) == {"cozy": 1, "playful": 2, "competitive": 0}


def test_deterministic_plan_neutral_ties_and_majorities():
    catalog = load_catalog()

    # All neutral defaults to cozy + 1 question for short
    neutral = deterministic_plan({"cozy": 0, "playful": 0, "competitive": 0}, "short", catalog)
    assert neutral == {
        "warmupId": "festive_traditions_poll",
        "quizPackId": "winter_easy",
        "questionCount": 1,
        "ornamentPromptId": "wish_for_friends",
        "tone": "cozy",
    }

    # Fixed tie order prefers cozy over playful/competitive
    tied = deterministic_plan({"cozy": 1, "playful": 1, "competitive": 1}, "standard", catalog)
    assert tied["tone"] == "cozy"
    assert tied["questionCount"] == 2

    # Playful majority picks emoji_decode_christmas
    playful = deterministic_plan({"cozy": 1, "playful": 2, "competitive": 0}, "standard", catalog)
    assert playful["tone"] == "playful"
    assert playful["quizPackId"] == "emoji_decode_christmas"
    assert playful["questionCount"] == 2

    # Competitive majority picks christmas_trivia_medium
    competitive = deterministic_plan({"cozy": 0, "playful": 1, "competitive": 2}, "short", catalog)
    assert competitive["tone"] == "competitive"
    assert competitive["quizPackId"] == "christmas_trivia_medium"
    assert competitive["questionCount"] == 1


def test_validate_plan_accepts_json_string_and_dict():
    catalog = load_catalog()
    raw = json.dumps(
        {
            "warmupId": "playful_party_poll",
            "quizPackId": "christmas_trivia_basic",
            "questionCount": 2,
            "ornamentPromptId": "wish_for_friends",
            "tone": "cozy",
        }
    )
    validated = validate_plan(raw, catalog, "standard")
    assert validated["quizPackId"] == "christmas_trivia_basic"
    assert validated["questionCount"] == 2


@pytest.mark.parametrize(
    "bad_raw,duration",
    [
        ("not-json{", "short"),
        (["not", "an", "object"], "short"),
        (
            {
                "warmupId": "festive_traditions_poll",
                "quizPackId": "winter_easy",
                "questionCount": 1,
                "ornamentPromptId": "wish_for_friends",
                "tone": "cozy",
                "extraField": "nope",
            },
            "short",
        ),
        (
            {
                "warmupId": "unknown_warmup",
                "quizPackId": "winter_easy",
                "questionCount": 1,
                "ornamentPromptId": "wish_for_friends",
                "tone": "cozy",
            },
            "short",
        ),
        (
            {
                "warmupId": "festive_traditions_poll",
                "quizPackId": "invented_pack",
                "questionCount": 1,
                "ornamentPromptId": "wish_for_friends",
                "tone": "cozy",
            },
            "short",
        ),
        (
            {
                "warmupId": "festive_traditions_poll",
                "quizPackId": "winter_easy",
                "questionCount": 2,
                "ornamentPromptId": "wish_for_friends",
                "tone": "cozy",
            },
            "short",
        ),
        (
            {
                "warmupId": "festive_traditions_poll",
                "quizPackId": "winter_easy",
                "questionCount": True,
                "ornamentPromptId": "wish_for_friends",
                "tone": "cozy",
            },
            "short",
        ),
        (
            {
                "warmupId": "festive_traditions_poll",
                "quizPackId": "winter_easy",
                "questionCount": 1,
                "ornamentPromptId": "wish_for_friends",
                "tone": "chaotic",
            },
            "short",
        ),
    ],
)
def test_validate_plan_rejects_invalid_model_outputs(bad_raw, duration):
    catalog = load_catalog()
    with pytest.raises(DomainError) as exc_info:
        validate_plan(bad_raw, catalog, duration)
    assert exc_info.value.status == 503


def test_generate_plan_uses_provider_and_propagates_failure():
    catalog = load_catalog()
    ok_provider = StubProvider(
        {
            "warmupId": "festive_traditions_poll",
            "quizPackId": "christmas_trivia_basic",
            "questionCount": 1,
            "ornamentPromptId": "wish_for_friends",
            "tone": "cozy",
        }
    )
    plan = generate_plan({"cozy": 2, "playful": 1, "competitive": 0}, "short", catalog, ok_provider)
    assert plan["quizPackId"] == "christmas_trivia_basic"
    assert len(ok_provider.requests) == 1

    failing_provider = StubProvider(TimeoutError("Bedrock timed out"))
    with pytest.raises(TimeoutError):
        generate_plan({"cozy": 2, "playful": 1, "competitive": 0}, "short", catalog, failing_provider)
