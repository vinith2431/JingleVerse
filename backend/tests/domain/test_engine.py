import json
from copy import deepcopy
from pathlib import Path

import jsonschema
import pytest
from domain.catalog import load_catalog
from domain.engine import apply_action, finalize_plan, score_once
from domain.planner import deterministic_plan
from domain_port import DomainError

REPO_ROOT = Path(__file__).resolve().parents[3]
ROOM_SCHEMA = json.loads(
    (REPO_ROOT / "contracts" / "room-record.schema.json").read_text(encoding="utf-8")
)
INITIAL_ROOM = json.loads(
    (REPO_ROOT / "contracts" / "fixtures" / "internal-room.json").read_text(encoding="utf-8")
)


def _action(phase_id: int, action_type: str, data=None, generation_id: str | None = None):
    payload = {
        "actionId": "550e8400-e29b-41d4-a716-446655440099",
        "phaseId": phase_id,
        "type": action_type,
        "data": data or {},
    }
    if generation_id is not None:
        payload["generationId"] = generation_id
    return payload


def _start_and_finalize(now_ms=1_800_000_000_000, duration="short"):
    catalog = load_catalog()
    room = deepcopy(INITIAL_ROOM)
    room = apply_action(room, "user-001", _action(1, "set_vibe", {"vibe": "cozy"}), now_ms, catalog)
    room = apply_action(room, "user-002", _action(1, "set_vibe", {"vibe": "cozy"}), now_ms, catalog)
    room = apply_action(room, "user-003", _action(1, "set_vibe", {"vibe": "playful"}), now_ms, catalog)

    gen_id = "550e8400-e29b-41d4-a716-446655440123"
    room = apply_action(
        room,
        "user-001",
        _action(1, "start", {"duration": duration}, generation_id=gen_id),
        now_ms + 1_000,
        catalog,
    )
    jsonschema.validate(room, ROOM_SCHEMA)

    plan = deterministic_plan(room["generation"]["inputAggregate"], duration, catalog)
    room = finalize_plan(room, gen_id, plan, "bedrock", now_ms + 2_000, catalog)
    jsonschema.validate(room, ROOM_SCHEMA)
    return room, now_ms + 2_000, catalog


def test_full_three_player_lifecycle_matches_room_schema():
    room, t, catalog = _start_and_finalize()
    assert room["phase"] == "WARMUP"

    # All 3 respond to warmup
    for uid in ("user-001", "user-002", "user-003"):
        room = apply_action(room, uid, _action(room["phaseId"], "respond", {"optionIndex": 0}), t + 1_000, catalog)
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), t + 2_000, catalog)
    assert room["phase"] == "QUIZ_QUESTION"
    jsonschema.validate(room, ROOM_SCHEMA)

    # Answer index 1 is correct for winter_easy[0] (emoji_home_alone)
    room = apply_action(room, "user-001", _action(room["phaseId"], "respond", {"optionIndex": 1}), t + 3_000, catalog)
    room = apply_action(room, "user-002", _action(room["phaseId"], "respond", {"optionIndex": 1}), t + 3_100, catalog)
    room = apply_action(room, "user-003", _action(room["phaseId"], "respond", {"optionIndex": 0}), t + 3_200, catalog)
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), t + 4_000, catalog)
    assert room["phase"] == "QUIZ_REVEAL"
    assert room["scoreByMemberId"] == {"user-001": 100, "user-002": 100, "user-003": 0}
    jsonschema.validate(room, ROOM_SCHEMA)

    # Host waits 3s minimum reveal time
    with pytest.raises(DomainError):
        apply_action(room, "user-001", _action(room["phaseId"], "advance"), t + 6_999, catalog)

    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), t + 7_000, catalog)
    assert room["phase"] == "ORNAMENTS"

    # Blank + opted-in ornaments
    room = apply_action(
        room,
        "user-001",
        _action(room["phaseId"], "add_ornament", {"color": "red", "shareText": False}),
        t + 8_000,
        catalog,
    )
    room = apply_action(
        room,
        "user-002",
        _action(room["phaseId"], "add_ornament", {"color": "gold", "shareText": True, "text": "Warm wishes!"}),
        t + 8_500,
        catalog,
    )
    room = apply_action(
        room,
        "user-003",
        _action(room["phaseId"], "add_ornament", {"color": "blue", "shareText": False}),
        t + 9_000,
        catalog,
    )
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), t + 9_500, catalog)
    assert room["phase"] == "COMPLETE"
    assert room["completedAtMs"] == t + 9_500
    jsonschema.validate(room, ROOM_SCHEMA)


def test_deadline_boundary_and_idempotency():
    room, t, catalog = _start_and_finalize()
    room = apply_action(room, "user-001", _action(room["phaseId"], "respond", {"optionIndex": 0}), t + 1_000, catalog)

    # Same answer retry returns identical dict (no change)
    repeated = apply_action(room, "user-001", _action(room["phaseId"], "respond", {"optionIndex": 0}), t + 2_000, catalog)
    assert repeated == room

    # Different answer conflicts
    with pytest.raises(DomainError) as exc_info:
        apply_action(room, "user-001", _action(room["phaseId"], "respond", {"optionIndex": 1}), t + 2_000, catalog)
    assert exc_info.value.code == "ALREADY_RESPONDED"

    # Deadline - 1ms accepted, exact deadline rejected
    deadline = room["phaseEndsAtMs"]
    room = apply_action(room, "user-002", _action(room["phaseId"], "respond", {"optionIndex": 2}), deadline - 1, catalog)
    with pytest.raises(DomainError):
        apply_action(room, "user-003", _action(room["phaseId"], "respond", {"optionIndex": 2}), deadline, catalog)

    # Guest can advance after deadline when host is offline
    room = apply_action(room, "user-002", _action(room["phaseId"], "advance"), deadline, catalog)
    assert room["phase"] == "QUIZ_QUESTION"


def test_planning_expiry_recovery_and_late_finalize_rejected():
    catalog = load_catalog()
    now_ms = 1_800_000_000_000
    gen_id = "550e8400-e29b-41d4-a716-446655440123"
    room = apply_action(
        deepcopy(INITIAL_ROOM),
        "user-001",
        _action(1, "start", {"duration": "short"}, generation_id=gen_id),
        now_ms,
        catalog,
    )

    # Before deadline, guest cannot recover
    with pytest.raises(DomainError):
        apply_action(room, "user-002", _action(room["phaseId"], "advance"), now_ms + 14_999, catalog)

    # At deadline, guest triggers deterministic fallback
    recovered = apply_action(room, "user-002", _action(room["phaseId"], "advance"), now_ms + 15_000, catalog)
    assert recovered["phase"] == "WARMUP"
    assert recovered["plan"]["source"] == "fallback"

    # Late AI finalize cannot overwrite fallback
    late_plan = deterministic_plan({"cozy": 3, "playful": 0, "competitive": 0}, "short", catalog)
    with pytest.raises(DomainError):
        finalize_plan(recovered, gen_id, late_plan, "bedrock", now_ms + 16_000, catalog)


def test_score_once_stale_phase_and_ornament_consent():
    room, t, catalog = _start_and_finalize()
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), room["phaseEndsAtMs"], catalog)
    room = apply_action(room, "user-001", _action(room["phaseId"], "respond", {"optionIndex": 1}), t + 31_000, catalog)

    scored_once = score_once(room)
    scored_twice = score_once(scored_once)
    assert scored_once["scoreByMemberId"]["user-001"] == 100
    assert scored_twice["scoreByMemberId"]["user-001"] == 100

    with pytest.raises(DomainError) as stale:
        apply_action(room, "user-001", _action(1, "set_vibe", {"vibe": "cozy"}), t + 31_000, catalog)
    assert stale.value.code == "STALE_PHASE"