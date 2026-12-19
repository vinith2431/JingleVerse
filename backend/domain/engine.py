from copy import deepcopy
from typing import Any

from domain_port import DomainError

from domain.catalog import resolve_ornament_prompt, resolve_pack, resolve_warmup
from domain.planner import aggregate_vibes, deterministic_plan

MIN_PLAYERS = 2
MAX_PLAYERS = 6

PLANNING_MS = 15_000
WARMUP_MS = 30_000
QUIZ_QUESTION_MS = 30_000
QUIZ_REVEAL_MS = 8_000
QUIZ_REVEAL_MIN_MS = 3_000
ORNAMENTS_MS = 60_000

CORRECT_POINTS = 100
ALLOWED_VIBES = ("cozy", "playful", "competitive")
ALLOWED_DURATIONS = ("short", "standard", "long")
ALLOWED_COLORS = ("gold", "red", "green", "blue", "silver")


def _require_member(room: dict[str, Any], actor_id: str) -> None:
    if actor_id not in room.get("members", {}):
        raise DomainError("FORBIDDEN", "You are not a member of this room", 403)


def _require_eligible(room: dict[str, Any], actor_id: str) -> None:
    _require_member(room, actor_id)
    if actor_id not in room.get("eligibleMemberIds", []):
        raise DomainError("FORBIDDEN", "You are not eligible for this session", 403)


def _answered_eligible_count(room: dict[str, Any]) -> int:
    phase_key = str(room["phaseId"])
    answers = room.get("roundAnswers", {}).get(phase_key, {})
    return sum(1 for member_id in room.get("eligibleMemberIds", []) if member_id in answers)


def _all_eligible_answered(room: dict[str, Any]) -> bool:
    eligible = room.get("eligibleMemberIds", [])
    return len(eligible) > 0 and _answered_eligible_count(room) == len(eligible)


def _enter_warmup(
    room: dict[str, Any],
    plan: dict[str, Any],
    source: str,
    now_ms: int,
    catalog: dict[str, Any],
) -> dict[str, Any]:
    warmup = resolve_warmup(catalog, plan["warmupId"])
    pack = resolve_pack(catalog, plan["quizPackId"], plan["questionCount"])
    resolve_ornament_prompt(catalog, plan["ornamentPromptId"])

    updated = deepcopy(room)
    updated["plan"] = {
        "warmupId": plan["warmupId"],
        "quizPackId": plan["quizPackId"],
        "questionCount": plan["questionCount"],
        "ornamentPromptId": plan["ornamentPromptId"],
        "tone": plan["tone"],
        "source": source,
    }
    updated["warmup"] = {
        "id": warmup["id"],
        "title": warmup["title"],
        "prompt": warmup["prompt"],
        "options": list(warmup["options"]),
    }
    updated["questions"] = [
        {
            "id": q["id"],
            "title": pack["title"],
            "category": pack["category"],
            "prompt": q["prompt"],
            "options": list(q["options"]),
            "correctIndex": q["correctIndex"],
            "explanation": q["explanation"],
        }
        for q in pack["questions"]
    ]
    updated["currentQuestionIndex"] = None
    updated["generation"] = None
    updated["phase"] = "WARMUP"
    updated["phaseId"] += 1
    updated["phaseStartedAtMs"] = now_ms
    updated["phaseEndsAtMs"] = now_ms + WARMUP_MS
    return updated


def finalize_plan(
    room: dict[str, Any],
    generation_id: str,
    plan: dict[str, Any],
    source: str,
    now_ms: int,
    catalog: dict[str, Any],
) -> dict[str, Any]:
    """Commit a validated plan for a matching, unexpired PLANNING generation."""
    if source not in ("bedrock", "groq", "fallback"):
        raise DomainError("INVALID_INPUT", f"Invalid plan source: {source}", 400)

    generation = room.get("generation") or {}
    if (
        room.get("phase") != "PLANNING"
        or generation.get("id") != generation_id
        or now_ms >= generation.get("deadlineMs", 0)
    ):
        raise DomainError("CONFLICT", "Generation is no longer active", 409)

    return _enter_warmup(room, plan, source, now_ms, catalog)


def score_once(room: dict[str, Any]) -> dict[str, Any]:
    """Award points at most once for the current QUIZ_QUESTION phase."""
    updated = deepcopy(room)
    phase_id = updated["phaseId"]
    if phase_id in updated["scoredPhaseIds"]:
        return updated

    idx = updated["currentQuestionIndex"]
    question = updated["questions"][idx]
    correct_index = question["correctIndex"]
    answers = updated.get("roundAnswers", {}).get(str(phase_id), {})

    for member_id in updated["eligibleMemberIds"]:
        if answers.get(member_id) == correct_index:
            updated["scoreByMemberId"][member_id] = (
                updated["scoreByMemberId"].get(member_id, 0) + CORRECT_POINTS
            )

    updated["scoredPhaseIds"].append(phase_id)
    return updated


def _handle_set_vibe(
    room: dict[str, Any],
    actor_id: str,
    data: dict[str, Any],
) -> dict[str, Any]:
    if room["phase"] != "LOBBY":
        raise DomainError("CONFLICT", "Vibes can only change in the lobby", 409)

    vibe = data.get("vibe")
    if vibe not in ALLOWED_VIBES:
        raise DomainError("INVALID_INPUT", "Invalid vibe preference", 400)

    if room["members"][actor_id].get("vibe") == vibe:
        return deepcopy(room)

    updated = deepcopy(room)
    updated["members"][actor_id]["vibe"] = vibe
    return updated


def _handle_start(
    room: dict[str, Any],
    actor_id: str,
    action: dict[str, Any],
    now_ms: int,
) -> dict[str, Any]:
    if actor_id != room["hostId"]:
        raise DomainError("FORBIDDEN", "Only the host can start the party", 403)

    if room["phase"] != "LOBBY":
        raise DomainError("CONFLICT", "Party already started", 409)

    member_count = len(room["members"])
    if member_count < MIN_PLAYERS:
        raise DomainError("NOT_ENOUGH_PLAYERS", "At least two players are required", 409)
    if member_count > MAX_PLAYERS:
        raise DomainError("ROOM_FULL", "Too many players in room", 409)

    duration = action["data"].get("duration")
    if duration not in ALLOWED_DURATIONS:
        raise DomainError("INVALID_INPUT", "Invalid party duration", 400)

    generation_id = action.get("generationId")
    if not isinstance(generation_id, str) or not generation_id:
        raise DomainError("UNAVAILABLE", "Missing server generation identifier", 503)

    updated = deepcopy(room)
    updated["eligibleMemberIds"] = sorted(updated["members"].keys())
    updated["duration"] = duration
    updated["generation"] = {
        "id": generation_id,
        "deadlineMs": now_ms + PLANNING_MS,
        "inputAggregate": aggregate_vibes(updated["members"]),
    }
    updated["phase"] = "PLANNING"
    updated["phaseId"] += 1
    updated["phaseStartedAtMs"] = now_ms
    updated["phaseEndsAtMs"] = now_ms + PLANNING_MS
    return updated


def _handle_respond(
    room: dict[str, Any],
    actor_id: str,
    data: dict[str, Any],
    now_ms: int,
) -> dict[str, Any]:
    _require_eligible(room, actor_id)

    phase = room["phase"]
    if phase not in ("WARMUP", "QUIZ_QUESTION"):
        raise DomainError("CONFLICT", "Responses are not open in this phase", 409)

    if now_ms >= room["phaseEndsAtMs"]:
        raise DomainError("CONFLICT", "Response deadline has passed", 409)

    options = (
        room["warmup"]["options"]
        if phase == "WARMUP"
        else room["questions"][room["currentQuestionIndex"]]["options"]
    )

    option_index = data.get("optionIndex")
    if type(option_index) is not int or option_index < 0 or option_index >= len(options):
        raise DomainError("INVALID_INPUT", "Invalid optionIndex", 400)

    phase_key = str(room["phaseId"])
    existing_answers = room.get("roundAnswers", {}).get(phase_key, {})

    if actor_id in existing_answers:
        if existing_answers[actor_id] == option_index:
            return deepcopy(room)
        raise DomainError("ALREADY_RESPONDED", "Answer already submitted", 409)

    updated = deepcopy(room)
    updated.setdefault("roundAnswers", {}).setdefault(phase_key, {})[actor_id] = option_index
    return updated


def _handle_advance(
    room: dict[str, Any],
    actor_id: str,
    now_ms: int,
    catalog: dict[str, Any],
) -> dict[str, Any]:
    _require_eligible(room, actor_id)

    phase = room["phase"]
    is_host = actor_id == room["hostId"]

    if phase == "PLANNING":
        generation = room.get("generation") or {}
        if now_ms < generation.get("deadlineMs", 0):
            raise DomainError("CONFLICT", "Planning is still in progress", 409)
        plan = deterministic_plan(generation["inputAggregate"], room["duration"], catalog)
        return _enter_warmup(room, plan, "fallback", now_ms, catalog)

    if phase == "WARMUP":
        if not ((is_host and _all_eligible_answered(room)) or now_ms >= room["phaseEndsAtMs"]):
            raise DomainError("CONFLICT", "Cannot advance warm-up yet", 409)
        updated = deepcopy(room)
        updated["phase"] = "QUIZ_QUESTION"
        updated["phaseId"] += 1
        updated["currentQuestionIndex"] = 0
        updated["phaseStartedAtMs"] = now_ms
        updated["phaseEndsAtMs"] = now_ms + QUIZ_QUESTION_MS
        return updated

    if phase == "QUIZ_QUESTION":
        if not ((is_host and _all_eligible_answered(room)) or now_ms >= room["phaseEndsAtMs"]):
            raise DomainError("CONFLICT", "Cannot reveal answer yet", 409)
        updated = score_once(room)
        updated["phase"] = "QUIZ_REVEAL"
        updated["phaseId"] += 1
        updated["phaseStartedAtMs"] = now_ms
        updated["phaseEndsAtMs"] = now_ms + QUIZ_REVEAL_MS
        return updated

    if phase == "QUIZ_REVEAL":
        host_ready = is_host and now_ms >= room["phaseStartedAtMs"] + QUIZ_REVEAL_MIN_MS
        deadline_ready = now_ms >= room["phaseEndsAtMs"]
        if not (host_ready or deadline_ready):
            raise DomainError("CONFLICT", "Reveal display minimum has not elapsed", 409)

        updated = deepcopy(room)
        next_index = updated["currentQuestionIndex"] + 1
        updated["phaseId"] += 1
        updated["phaseStartedAtMs"] = now_ms

        if next_index < len(updated["questions"]):
            updated["currentQuestionIndex"] = next_index
            updated["phase"] = "QUIZ_QUESTION"
            updated["phaseEndsAtMs"] = now_ms + QUIZ_QUESTION_MS
        else:
            updated["currentQuestionIndex"] = None
            updated["phase"] = "ORNAMENTS"
            updated["phaseEndsAtMs"] = now_ms + ORNAMENTS_MS
        return updated

    if phase == "ORNAMENTS":
        all_done = len(room["ornaments"]) == len(room["eligibleMemberIds"])
        if not ((is_host and all_done) or now_ms >= room["phaseEndsAtMs"]):
            raise DomainError("CONFLICT", "Cannot complete tree yet", 409)
        updated = deepcopy(room)
        updated["phase"] = "COMPLETE"
        updated["phaseId"] += 1
        updated["phaseStartedAtMs"] = now_ms
        updated["phaseEndsAtMs"] = None
        updated["completedAtMs"] = now_ms
        return updated

    raise DomainError("CONFLICT", "Cannot advance from this phase", 409)


def _handle_add_ornament(
    room: dict[str, Any],
    actor_id: str,
    data: dict[str, Any],
    now_ms: int,
) -> dict[str, Any]:
    _require_eligible(room, actor_id)

    if room["phase"] != "ORNAMENTS":
        raise DomainError("CONFLICT", "Ornaments can only be added during ORNAMENTS", 409)

    if now_ms >= room["phaseEndsAtMs"]:
        raise DomainError("CONFLICT", "Ornament deadline has passed", 409)

    color = data.get("color")
    if color not in ALLOWED_COLORS:
        raise DomainError("INVALID_INPUT", "Invalid ornament color", 400)

    share_text = data.get("shareText")
    if type(share_text) is not bool:
        raise DomainError("INVALID_INPUT", "shareText must be a boolean", 400)

    raw_text = data.get("text")
    if not share_text and raw_text is not None:
        raise DomainError("INVALID_INPUT", "Text requires sharing consent", 400)

    shared_text: str | None = None
    if share_text and raw_text is not None:
        if not isinstance(raw_text, str) or len(raw_text) > 100 or "<" in raw_text or ">" in raw_text:
            raise DomainError("INVALID_INPUT", "Invalid ornament wish text", 400)
        cleaned = raw_text.strip()
        shared_text = cleaned or None

    entry = {
        "color": color,
        "shareText": share_text,
        "sharedText": shared_text,
    }

    existing = room["ornaments"].get(actor_id)
    if existing is not None:
        if existing == entry:
            return deepcopy(room)
        raise DomainError("CONFLICT", "Ornament already submitted", 409)

    updated = deepcopy(room)
    updated["ornaments"][actor_id] = entry
    return updated


def apply_action(
    room: dict[str, Any],
    actor_id: str,
    action: dict[str, Any],
    now_ms: int,
    catalog: dict[str, Any],
) -> dict[str, Any]:
    """Apply a pure domain action and return an independent candidate room record."""
    _require_member(room, actor_id)

    phase_id = action.get("phaseId")
    if type(phase_id) is not int or phase_id != room["phaseId"]:
        raise DomainError("STALE_PHASE", "Room phase has changed", 409)

    action_type = action.get("type")
    data = action.get("data", {})

    if action_type == "set_vibe":
        return _handle_set_vibe(room, actor_id, data)
    if action_type == "start":
        return _handle_start(room, actor_id, action, now_ms)
    if action_type == "respond":
        return _handle_respond(room, actor_id, data, now_ms)
    if action_type == "advance":
        return _handle_advance(room, actor_id, now_ms, catalog)
    if action_type == "add_ornament":
        return _handle_add_ornament(room, actor_id, data, now_ms)

    raise DomainError("INVALID_INPUT", f"Unknown action type: {action_type}", 400)