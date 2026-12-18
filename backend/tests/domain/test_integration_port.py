import json

from domain.adapter import build_domain
from domain.catalog import load_catalog
from domain.provider import FakePlannerProvider, build_request
from domain_harness import run_scenario
from generation_service import GenerationService
from local.fakes import InMemoryRepository
from rooms import RoomService


def test_provider_request_excludes_pii_and_answer_keys():
    catalog = load_catalog()
    req = build_request({"cozy": 2, "playful": 1, "competitive": 0}, "short", catalog)
    serialized = json.dumps(req)
    assert req["roomSize"] == 3
    assert "correctIndex" not in serialized
    assert "explanation" not in serialized
    assert "displayName" not in serialized
    assert "sharedText" not in serialized


def test_full_three_player_harness_bedrock_and_fallback():
    ok = run_scenario(duration="short", simulate_provider_failure=False)
    assert ok["outsiderBlocked"] is True
    assert ok["phase"] == "COMPLETE"
    assert ok["plan"]["source"] == "bedrock"
    assert ok["scores"] == [
        {"memberId": "A", "displayName": "Ash", "points": 100},
        {"memberId": "B", "displayName": "Bea", "points": 100},
        {"memberId": "C", "displayName": "Cam", "points": 0},
    ]
    assert ok["ornamentsA"] == ok["ornamentsB"]
    assert len(ok["ornamentsA"]) == 3

    fb = run_scenario(duration="standard", simulate_provider_failure=True)
    assert fb["phase"] == "COMPLETE"
    assert fb["plan"]["source"] == "fallback"
    assert fb["plan"]["questionCount"] == 2
    assert fb["scores"] == [
        {"memberId": "A", "displayName": "Ash", "points": 200},
        {"memberId": "B", "displayName": "Bea", "points": 200},
        {"memberId": "C", "displayName": "Cam", "points": 0},
    ]


def test_invalid_ai_output_falls_back_cleanly_in_generation_service():
    now_ms = 1_800_000_000_000
    repo = InMemoryRepository()
    bad_provider = FakePlannerProvider(
        response={
            "warmupId": "hallucinated_id",
            "quizPackId": "winter_easy",
            "questionCount": 1,
            "ornamentPromptId": "wish_for_friends",
            "tone": "cozy",
        }
    )
    domain = build_domain(provider=bad_provider, catalog=load_catalog())
    generation = GenerationService(repo, domain, clock_ms=lambda: now_ms, sleep=lambda _: None, enabled=True)
    rooms = RoomService(repo, domain, clock_ms=lambda: now_ms, sleep=lambda _: None, on_reserved=generation.run_reserved_plan)

    created = rooms.create_room("A", {"name": "Cozy Cabin", "displayName": "Ash"})
    rid = created["room"]["roomId"]
    rooms.join_room(rid, "B", {"displayName": "Bea", "inviteToken": created["inviteToken"]})
    view = rooms.mutate_room(
        rid,
        "A",
        {
            "actionId": "550e8400-e29b-41d4-a716-446655440001",
            "phaseId": 1,
            "type": "start",
            "data": {"duration": "short"},
        },
    )

    assert view["phase"] == "WARMUP"
    assert view["plan"]["source"] == "fallback"
    assert len(bad_provider.requests) == 1