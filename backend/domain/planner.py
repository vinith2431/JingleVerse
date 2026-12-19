from copy import deepcopy
import json
from typing import Any

from domain.catalog import (
    resolve_ornament_prompt,
    resolve_pack,
    resolve_warmup,
)
from domain_port import DomainError


TONE_TIE_ORDER = ("cozy", "playful", "competitive")
ALLOWED_DURATIONS = ("short", "standard", "long")
ALLOWED_PLAN_KEYS = frozenset(
    {
        "warmupId",
        "quizPackId",
        "questionCount",
        "ornamentPromptId",
        "tone",
    }
)

TONE_DEFAULTS = {
    "cozy": ("festive_traditions_poll", "winter_easy", "wish_for_friends"),
    "playful": ("playful_party_poll", "emoji_decode_christmas", "favorite_memory_wish"),
    "competitive": ("competitive_warm_poll", "christmas_trivia_medium", "celebrate_group"),
}


def _validate_duration(duration: str) -> None:
    if duration not in ALLOWED_DURATIONS:
        raise DomainError("INVALID_INPUT", f"Unsupported duration: {duration}", 400)


def aggregate_vibes(members: dict[str, dict[str, Any]]) -> dict[str, int]:
    """Count cozy, playful, and competitive preferences; missing vibes count as neutral."""
    counts = {tone: 0 for tone in TONE_TIE_ORDER}
    for member in members.values():
        vibe = member.get("vibe")
        if vibe in counts:
            counts[vibe] += 1
    return counts


def _pick_majority_tone(aggregate: dict[str, Any]) -> str:
    best_tone = "cozy"
    best_count = 0
    for tone in TONE_TIE_ORDER:
        value = aggregate.get(tone, 0)
        if type(value) is not int or value < 0:
            raise DomainError("INVALID_INPUT", f"Invalid vibe count for {tone}", 400)
        if value > best_count:
            best_count = value
            best_tone = tone
    return best_tone


def deterministic_plan(
    aggregate: dict[str, Any],
    duration: str,
    catalog: dict[str, Any],
) -> dict[str, Any]:
    """Select a valid deterministic plan from majority vibe and duration."""
    _validate_duration(duration)
    tone = _pick_majority_tone(aggregate)
    question_count = {"short":1,"standard":2,"long":4}[duration]
    warmup_id, pack_id, ornament_id = TONE_DEFAULTS[tone]

    # Verify all selected IDs and pack capacity against the loaded catalog.
    resolve_warmup(catalog, warmup_id)
    resolve_pack(catalog, pack_id, question_count)
    resolve_ornament_prompt(catalog, ornament_id)

    return {
        "warmupId": warmup_id,
        "quizPackId": pack_id,
        "questionCount": question_count,
        "ornamentPromptId": ornament_id,
        "tone": tone,
    }


def validate_plan(
    raw: Any,
    catalog: dict[str, Any],
    duration: str,
) -> dict[str, Any]:
    """Strictly validate a provider plan against schema, duration, and catalog."""
    _validate_duration(duration)

    parsed = raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except ValueError as exc:
            raise DomainError("UNAVAILABLE", "Planner returned invalid JSON", 503) from exc

    if not isinstance(parsed, dict):
        raise DomainError("UNAVAILABLE", "Planner output must be a JSON object", 503)

    if set(parsed.keys()) != ALLOWED_PLAN_KEYS:
        raise DomainError("UNAVAILABLE", "Planner output keys do not match schema", 503)

    question_count = parsed["questionCount"]
    if type(question_count) is not int:
        raise DomainError("UNAVAILABLE", "Planner questionCount must be an integer", 503)

    if duration == "long" and question_count != 4:
        raise DomainError("UNAVAILABLE", "Long duration requires 4 questions", 503)
    if duration == "short" and question_count != 1:
        raise DomainError("UNAVAILABLE", "Short duration requires 1 question", 503)
    if duration == "standard" and question_count not in (1, 2):
        raise DomainError("UNAVAILABLE", "Standard duration requires 1 or 2 questions", 503)

    tone = parsed["tone"]
    if tone not in catalog["tones"]:
        raise DomainError("UNAVAILABLE", "Planner returned unsupported tone", 503)

    warmup_id = parsed["warmupId"]
    pack_id = parsed["quizPackId"]
    ornament_id = parsed["ornamentPromptId"]
    if not all(isinstance(v, str) and v for v in (warmup_id, pack_id, ornament_id)):
        raise DomainError("UNAVAILABLE", "Planner IDs must be non-empty strings", 503)

    try:
        resolve_warmup(catalog, warmup_id)
        resolve_pack(catalog, pack_id, question_count)
        resolve_ornament_prompt(catalog, ornament_id)
    except DomainError as exc:
        raise DomainError("UNAVAILABLE", "Planner referenced unsupported catalog item", 503) from exc

    return deepcopy(
        {
            "warmupId": warmup_id,
            "quizPackId": pack_id,
            "questionCount": question_count,
            "ornamentPromptId": ornament_id,
            "tone": tone,
        }
    )


def generate_plan(
    aggregate: dict[str, Any],
    duration: str,
    catalog: dict[str, Any],
    provider: Any,
) -> dict[str, Any]:
    """Invoke the injected AI provider with key-free inputs and validate output."""
    if provider is None:
        raise DomainError("UNAVAILABLE", "Planner provider is not configured", 503)

    request = provider.build_request(aggregate, duration, catalog)
    raw = provider.invoke_plan(request)
    return validate_plan(raw, catalog, duration)
