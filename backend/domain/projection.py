from typing import Any

from domain_port import DomainError

from domain.catalog import resolve_ornament_prompt
from domain.engine import QUIZ_REVEAL_MIN_MS


def _option_counts(
    option_count: int,
    answers: dict[str, int],
    eligible_ids: list[str],
) -> list[int]:
    counts = [0] * option_count
    for member_id in eligible_ids:
        choice = answers.get(member_id)
        if type(choice) is int and 0 <= choice < option_count:
            counts[choice] += 1
    return counts


def rank_scores(room: dict[str, Any]) -> list[dict[str, Any]]:
    """Return scores sorted descending with stable memberId tie ordering."""
    members = room.get("members", {})
    scores_map = room.get("scoreByMemberId", {})
    entries = [
        {
            "memberId": member_id,
            "displayName": member["displayName"],
            "points": scores_map.get(member_id, 0),
        }
        for member_id, member in members.items()
    ]
    entries.sort(key=lambda item: (-item["points"], item["memberId"]))
    return entries


def project_question(room: dict[str, Any]) -> dict[str, Any] | None:
    """Return the safe public representation of the current prompt without answer keys."""
    phase = room.get("phase")
    if phase == "WARMUP":
        warmup = room.get("warmup")
        if not warmup:
            return None
        return {
            "promptId": warmup["id"],
            "prompt": warmup["prompt"],
            "options": list(warmup["options"]),
        }

    if phase in ("QUIZ_QUESTION", "QUIZ_REVEAL"):
        questions = room.get("questions", [])
        idx = room.get("currentQuestionIndex")
        if idx is None or not (0 <= idx < len(questions)):
            return None
        question = questions[idx]
        return {
            "promptId": question["id"],
            "prompt": question["prompt"],
            "options": list(question["options"]),
            "number": idx + 1,
            "total": len(questions),
        }

    return None


def allowed_actions(
    room: dict[str, Any],
    actor_id: str,
    now_ms: int,
    my_answer: int | None,
    answered_count: int,
    my_ornament_submitted: bool,
) -> dict[str, bool]:
    """Compute time- and role-dependent UI action flags matching engine rules."""
    phase = room.get("phase")
    members = room.get("members", {})
    eligible = room.get("eligibleMemberIds", [])
    is_host = actor_id == room.get("hostId")
    is_eligible = actor_id in eligible
    ends_at = room.get("phaseEndsAtMs")

    can_start = is_host and phase == "LOBBY" and 2 <= len(members) <= 6

    can_respond = (
        is_eligible
        and phase in ("WARMUP", "QUIZ_QUESTION")
        and ends_at is not None
        and now_ms < ends_at
        and my_answer is None
    )

    can_advance = False
    if is_eligible:
        if phase == "PLANNING":
            deadline = (room.get("generation") or {}).get("deadlineMs")
            can_advance = deadline is not None and now_ms >= deadline
        elif phase in ("WARMUP", "QUIZ_QUESTION"):
            all_answered = len(eligible) > 0 and answered_count == len(eligible)
            deadline_passed = ends_at is not None and now_ms >= ends_at
            can_advance = (is_host and all_answered) or deadline_passed
        elif phase == "QUIZ_REVEAL":
            started_at = room.get("phaseStartedAtMs", 0)
            host_ready = is_host and now_ms >= started_at + QUIZ_REVEAL_MIN_MS
            deadline_passed = ends_at is not None and now_ms >= ends_at
            can_advance = host_ready or deadline_passed
        elif phase == "ORNAMENTS":
            all_ornaments = len(eligible) > 0 and len(room.get("ornaments", {})) == len(eligible)
            deadline_passed = ends_at is not None and now_ms >= ends_at
            can_advance = (is_host and all_ornaments) or deadline_passed

    can_add_ornament = (
        is_eligible
        and phase == "ORNAMENTS"
        and ends_at is not None
        and now_ms < ends_at
        and not my_ornament_submitted
    )

    return {
        "canStart": can_start,
        "canRespond": can_respond,
        "canAdvance": can_advance,
        "canAddOrnament": can_add_ornament,
    }


def _project_plan(room: dict[str, Any], catalog: dict[str, Any] | None) -> dict[str, Any] | None:
    plan = room.get("plan")
    if not plan or room.get("phase") in ("LOBBY", "PLANNING"):
        return None

    warmup = room.get("warmup") or {}
    questions = room.get("questions") or []
    ornament_prompt = "Share a warm holiday wish"
    if catalog is not None:
        ornament_prompt = resolve_ornament_prompt(catalog, plan["ornamentPromptId"])["prompt"]

    return {
        "source": plan["source"],
        "tone": plan["tone"],
        "warmupTitle": warmup.get("title", "Festive choices"),
        "quizTitle": questions[0]["title"] if questions else "Holiday Quiz",
        "questionCount": plan["questionCount"],
        "ornamentPrompt": ornament_prompt,
    }


def project_room(
    room: dict[str, Any],
    actor_id: str,
    now_ms: int,
    catalog: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Project an allowlisted, privacy-safe RoomView for a single authorized actor."""
    members_map = room.get("members", {})
    if actor_id not in members_map:
        raise DomainError("FORBIDDEN", "You are not a member of this room", 403)

    phase = room["phase"]
    eligible = room.get("eligibleMemberIds", [])
    members = [
        {
            "id": member_id,
            "displayName": members_map[member_id]["displayName"],
            "vibe": members_map[member_id].get("vibe"),
        }
        for member_id in sorted(members_map.keys())
    ]

    current = project_question(room)
    my_answer: int | None = None
    answered_count = 0
    reveal: dict[str, Any] | None = None

    if phase in ("WARMUP", "QUIZ_QUESTION"):
        answers = room.get("roundAnswers", {}).get(str(room["phaseId"]), {})
        if actor_id in eligible:
            my_answer = answers.get(actor_id)
        answered_count = sum(1 for member_id in eligible if member_id in answers)

        if phase == "WARMUP" and my_answer is not None and current is not None:
            reveal = {
                "counts": _option_counts(len(current["options"]), answers, eligible),
            }

    elif phase == "QUIZ_REVEAL" and current is not None:
        question_phase_key = str(room["phaseId"] - 1)
        answers = room.get("roundAnswers", {}).get(question_phase_key, {})
        if actor_id in eligible:
            my_answer = answers.get(actor_id)
        answered_count = sum(1 for member_id in eligible if member_id in answers)

        question = room["questions"][room["currentQuestionIndex"]]
        reveal = {
            "correctIndex": question["correctIndex"],
            "explanation": question["explanation"],
            "counts": _option_counts(len(current["options"]), answers, eligible),
        }

    ornaments_map = room.get("ornaments", {})
    ornaments = [
        {
            "memberId": member_id,
            "displayName": members_map[member_id]["displayName"],
            "color": ornaments_map[member_id]["color"],
            "sharedText": (
                ornaments_map[member_id].get("sharedText")
                if ornaments_map[member_id].get("shareText")
                else None
            ),
        }
        for member_id in sorted(ornaments_map.keys())
        if member_id in members_map
    ]
    my_ornament_submitted = actor_id in ornaments_map

    flags = allowed_actions(
        room=room,
        actor_id=actor_id,
        now_ms=now_ms,
        my_answer=my_answer,
        answered_count=answered_count,
        my_ornament_submitted=my_ornament_submitted,
    )

    return {
        "roomId": room["roomId"],
        "name": room["name"],
        "version": room["version"],
        "selfId": actor_id,
        "hostId": room["hostId"],
        "serverNowMs": now_ms,
        "phase": phase,
        "phaseId": room["phaseId"],
        "phaseEndsAtMs": room.get("phaseEndsAtMs"),
        "members": members,
        "eligibleCount": len(eligible),
        "myVibe": members_map[actor_id].get("vibe"),
        "plan": _project_plan(room, catalog),
        "current": current,
        "myAnswer": my_answer,
        "answeredCount": answered_count,
        "reveal": reveal,
        "scores": rank_scores(room),
        "ornaments": ornaments,
        "myOrnamentSubmitted": my_ornament_submitted,
        **flags,
    }