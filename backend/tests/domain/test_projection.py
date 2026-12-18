import json
from copy import deepcopy
from pathlib import Path

import pytest
from domain.catalog import load_catalog
from domain.engine import apply_action, finalize_plan
from domain.planner import deterministic_plan
from domain.projection import project_room
from domain_port import DomainError

REPO_ROOT = Path(__file__).resolve().parents[3]
INITIAL_ROOM = json.loads(
    (REPO_ROOT / "contracts" / "fixtures" / "internal-room.json").read_text(encoding="utf-8")
)
EXPECTED_KEYS = set(
    json.loads((REPO_ROOT / "contracts" / "fixtures" / "quiz-question.json").read_text(encoding="utf-8")).keys()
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


def _to_quiz_question(now_ms=1_800_000_000_000):
    catalog = load_catalog()
    room = deepcopy(INITIAL_ROOM)
    gen_id = "550e8400-e29b-41d4-a716-446655440123"
    room = apply_action(
        room,
        "user-001",
        _action(1, "start", {"duration": "standard"}, generation_id=gen_id),
        now_ms,
        catalog,
    )
    plan = deterministic_plan(room["generation"]["inputAggregate"], "standard", catalog)
    room = finalize_plan(room, gen_id, plan, "bedrock", now_ms + 1_000, catalog)
    return room, now_ms + 1_000, catalog


def test_outsider_cannot_project_room():
    catalog = load_catalog()
    with pytest.raises(DomainError) as exc_info:
        project_room(INITIAL_ROOM, "intruder", 1_800_000_000_000, catalog)
    assert exc_info.value.status == 403


def test_warmup_reveal_appears_only_after_viewer_responds():
    room, t, catalog = _to_quiz_question()

    # user-001 responds, user-002 has not responded yet
    room = apply_action(room, "user-001", _action(room["phaseId"], "respond", {"optionIndex": 2}), t + 500, catalog)

    host_view = project_room(room, "user-001", t + 1_000, catalog)
    guest_view = project_room(room, "user-002", t + 1_000, catalog)

    assert set(host_view.keys()) == EXPECTED_KEYS
    assert host_view["reveal"] == {"counts": [0, 0, 1, 0]}
    assert "correctIndex" not in json.dumps(host_view)
    assert guest_view["reveal"] is None
    assert guest_view["myAnswer"] is None
    assert guest_view["answeredCount"] == 1


def test_quiz_question_redacts_secrets_and_other_answers_for_host_and_guest():
    room, _, catalog = _to_quiz_question()
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), room["phaseEndsAtMs"], catalog)
    t_q = room["phaseStartedAtMs"]

    # user-001 answers option 1; user-002 has not answered
    room = apply_action(room, "user-001", _action(room["phaseId"], "respond", {"optionIndex": 1}), t_q + 500, catalog)

    for actor in ("user-001", "user-002"):
        view = project_room(room, actor, t_q + 1_000, catalog)
        raw_text = json.dumps(view)
        assert set(view.keys()) == EXPECTED_KEYS
        assert view["reveal"] is None
        assert "inviteHash" not in raw_text
        assert "generation" not in raw_text
        assert "correctIndex" not in raw_text
        assert "explanation" not in raw_text
        assert "questions" not in raw_text

    guest_view = project_room(room, "user-002", t_q + 1_000, catalog)
    assert guest_view["myAnswer"] is None
    assert guest_view["answeredCount"] == 1
    assert guest_view["canRespond"] is True


def test_quiz_reveal_time_permissions_and_tie_score_order():
    room, _, catalog = _to_quiz_question()
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), room["phaseEndsAtMs"], catalog)
    t_q = room["phaseStartedAtMs"]

    room = apply_action(room, "user-001", _action(room["phaseId"], "respond", {"optionIndex": 1}), t_q + 500, catalog)
    room = apply_action(room, "user-002", _action(room["phaseId"], "respond", {"optionIndex": 1}), t_q + 600, catalog)
    room = apply_action(room, "user-003", _action(room["phaseId"], "respond", {"optionIndex": 0}), t_q + 700, catalog)
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), t_q + 1_000, catalog)

    t_rev = room["phaseStartedAtMs"]
    # Before 3s: host cannot advance yet
    early_host = project_room(room, "user-001", t_rev + 2_999, catalog)
    assert early_host["canAdvance"] is False
    assert early_host["reveal"]["correctIndex"] == 1
    assert early_host["reveal"]["counts"] == [1, 2, 0, 0]
    assert [s["memberId"] for s in early_host["scores"]] == ["user-001", "user-002", "user-003"]

    # At 3s: host can advance, guest still waits for 8s deadline
    ready_host = project_room(room, "user-001", t_rev + 3_000, catalog)
    guest_before_deadline = project_room(room, "user-002", t_rev + 3_000, catalog)
    guest_at_deadline = project_room(room, "user-002", room["phaseEndsAtMs"], catalog)
    assert ready_host["canAdvance"] is True
    assert guest_before_deadline["canAdvance"] is False
    assert guest_at_deadline["canAdvance"] is True


def test_ornaments_projection_respects_consent():
    room, _, catalog = _to_quiz_question()
    # Jump quickly via deadlines through warmup and 2 standard questions
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), room["phaseEndsAtMs"], catalog)
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), room["phaseEndsAtMs"], catalog)
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), room["phaseEndsAtMs"], catalog)
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), room["phaseEndsAtMs"], catalog)
    room = apply_action(room, "user-001", _action(room["phaseId"], "advance"), room["phaseEndsAtMs"], catalog)
    assert room["phase"] == "ORNAMENTS"

    t_orn = room["phaseStartedAtMs"]
    room = apply_action(
        room,
        "user-001",
        _action(room["phaseId"], "add_ornament", {"color": "red", "shareText": False}),
        t_orn + 500,
        catalog,
    )
    room = apply_action(
        room,
        "user-002",
        _action(room["phaseId"], "add_ornament", {"color": "gold", "shareText": True, "text": "Happy Holidays!"}),
        t_orn + 600,
        catalog,
    )
    # Simulate defensive check: even if stored record had unshared text, projection suppresses it
    room["ornaments"]["user-001"]["sharedText"] = "Should stay hidden"

    view = project_room(room, "user-003", t_orn + 1_000, catalog)
    assert view["canAddOrnament"] is True
    assert view["ornaments"] == [
        {"memberId": "user-001", "displayName": "Vinith", "color": "red", "sharedText": None},
        {"memberId": "user-002", "displayName": "Snowman", "color": "gold", "sharedText": "Happy Holidays!"},
    ]