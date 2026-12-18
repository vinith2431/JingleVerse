from copy import deepcopy
import json
from pathlib import Path
from typing import Any

from domain_port import DomainError


DEFAULT_CATALOG_PATH = Path(__file__).with_name("catalog.json")
ALLOWED_TONES = ("cozy", "playful", "competitive")
ALLOWED_ORNAMENT_COLORS = ("gold", "red", "green", "blue", "silver")
MIN_PACK_QUESTIONS = 2


def _fail(message: str) -> DomainError:
    return DomainError("INVALID_INPUT", message, 400)


def _require_non_empty_str(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _fail(f"{label} must be a non-empty string")
    return value


def _validate_options(options: Any, label: str) -> None:
    if not isinstance(options, list) or len(options) < 2:
        raise _fail(f"{label} must contain at least 2 options")
    normalized: set[str] = set()
    for idx, option in enumerate(options):
        text = _require_non_empty_str(option, f"{label}[{idx}]").strip().casefold()
        if text in normalized:
            raise _fail(f"{label} contains duplicate option")
        normalized.add(text)


def _validate_unique_id(seen: set[str], raw_id: Any, label: str) -> str:
    item_id = _require_non_empty_str(raw_id, label)
    if item_id in seen:
        raise _fail(f"Duplicate {label}: {item_id}")
    seen.add(item_id)
    return item_id


def validate_catalog(data: Any) -> dict[str, Any]:
    """Validate structure, uniqueness, tone enums, and question keys."""
    if not isinstance(data, dict):
        raise _fail("Catalog must be a JSON object")

    tones = data.get("tones")
    if not isinstance(tones, list) or set(tones) != set(ALLOWED_TONES):
        raise _fail("Catalog tones must match allowed tones")

    colors = data.get("ornamentColors")
    if not isinstance(colors, list) or set(colors) != set(ALLOWED_ORNAMENT_COLORS):
        raise _fail("Catalog ornamentColors must match allowed colors")

    warmups = data.get("warmups")
    if not isinstance(warmups, list) or not warmups:
        raise _fail("Catalog warmups must be a non-empty list")

    warmup_ids: set[str] = set()
    for idx, warmup in enumerate(warmups):
        if not isinstance(warmup, dict):
            raise _fail(f"warmups[{idx}] must be an object")
        _validate_unique_id(warmup_ids, warmup.get("id"), "warmup id")
        _require_non_empty_str(warmup.get("title"), "warmup title")
        _require_non_empty_str(warmup.get("description"), "warmup description")
        _require_non_empty_str(warmup.get("prompt"), "warmup prompt")
        if warmup.get("tone") not in ALLOWED_TONES:
            raise _fail(f"Invalid tone for warmup {warmup.get('id')}")
        _validate_options(warmup.get("options"), f"warmups[{idx}].options")

    quiz_packs = data.get("quizPacks")
    if not isinstance(quiz_packs, list) or not quiz_packs:
        raise _fail("Catalog quizPacks must be a non-empty list")

    pack_ids: set[str] = set()
    question_ids: set[str] = set()
    for p_idx, pack in enumerate(quiz_packs):
        if not isinstance(pack, dict):
            raise _fail(f"quizPacks[{p_idx}] must be an object")
        pack_id = _validate_unique_id(pack_ids, pack.get("id"), "quiz pack id")
        _require_non_empty_str(pack.get("title"), "quiz pack title")
        _require_non_empty_str(pack.get("category"), "quiz pack category")
        _require_non_empty_str(pack.get("difficulty"), "quiz pack difficulty")
        _require_non_empty_str(pack.get("description"), "quiz pack description")
        if pack.get("tone") not in ALLOWED_TONES:
            raise _fail(f"Invalid tone for quiz pack {pack_id}")

        questions = pack.get("questions")
        if not isinstance(questions, list) or len(questions) < MIN_PACK_QUESTIONS:
            raise _fail(
                f"Quiz pack {pack_id} must contain at least {MIN_PACK_QUESTIONS} questions"
            )

        for q_idx, question in enumerate(questions):
            if not isinstance(question, dict):
                raise _fail(f"quizPacks[{p_idx}].questions[{q_idx}] must be an object")
            _validate_unique_id(question_ids, question.get("id"), "question id")
            _require_non_empty_str(question.get("prompt"), "question prompt")
            _require_non_empty_str(question.get("explanation"), "question explanation")
            _validate_options(
                question.get("options"),
                f"quizPacks[{p_idx}].questions[{q_idx}].options",
            )
            correct_index = question.get("correctIndex")
            if type(correct_index) is not int:
                raise _fail("question correctIndex must be an integer")
            if correct_index < 0 or correct_index >= len(question["options"]):
                raise _fail("question correctIndex is out of range")

    ornament_prompts = data.get("ornamentPrompts")
    if not isinstance(ornament_prompts, list) or not ornament_prompts:
        raise _fail("Catalog ornamentPrompts must be a non-empty list")

    ornament_ids: set[str] = set()
    for idx, item in enumerate(ornament_prompts):
        if not isinstance(item, dict):
            raise _fail(f"ornamentPrompts[{idx}] must be an object")
        _validate_unique_id(ornament_ids, item.get("id"), "ornament prompt id")
        _require_non_empty_str(item.get("prompt"), "ornament prompt")
        _require_non_empty_str(item.get("description"), "ornament description")
        if item.get("tone") not in ALLOWED_TONES:
            raise _fail(f"Invalid tone for ornament prompt {item.get('id')}")

    spin_prompts = data.get("spinPrompts", [])
    if not isinstance(spin_prompts, list):
        raise _fail("Catalog spinPrompts must be a list when provided")
    spin_ids: set[str] = set()
    for idx, item in enumerate(spin_prompts):
        if not isinstance(item, dict):
            raise _fail(f"spinPrompts[{idx}] must be an object")
        _validate_unique_id(spin_ids, item.get("id"), "spin prompt id")
        if item.get("category") not in ("truth", "dare", "challenge"):
            raise _fail(f"Invalid category for spin prompt {item.get('id')}")
        _require_non_empty_str(item.get("prompt"), "spin prompt")

    return deepcopy(data)


def load_catalog(path: str | Path | None = None) -> dict[str, Any]:
    """Load and validate the curated activity catalog from JSON."""
    target = Path(path) if path is not None else DEFAULT_CATALOG_PATH
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise _fail(f"Failed to load catalog: {exc}") from exc
    return validate_catalog(raw)


def resolve_warmup(catalog: dict[str, Any], warmup_id: str) -> dict[str, Any]:
    """Return a validated copy of the requested warm-up poll."""
    for item in catalog.get("warmups", []):
        if item["id"] == warmup_id:
            return deepcopy(item)
    raise _fail(f"Unknown warmupId: {warmup_id}")


def resolve_pack(catalog: dict[str, Any], pack_id: str, count: int) -> dict[str, Any]:
    """Return a quiz/emoji pack copy sliced to `count` questions."""
    if type(count) is not int or count < 1:
        raise _fail("Question count must be a positive integer")

    for pack in catalog.get("quizPacks", []):
        if pack["id"] == pack_id:
            if len(pack["questions"]) < count:
                raise _fail(
                    f"Quiz pack {pack_id} has {len(pack['questions'])} questions, need {count}"
                )
            resolved = deepcopy(pack)
            resolved["questions"] = resolved["questions"][:count]
            return resolved

    raise _fail(f"Unknown quizPackId: {pack_id}")


def resolve_ornament_prompt(catalog: dict[str, Any], prompt_id: str) -> dict[str, Any]:
    """Return a validated copy of the requested ornament prompt."""
    for item in catalog.get("ornamentPrompts", []):
        if item["id"] == prompt_id:
            return deepcopy(item)
    raise _fail(f"Unknown ornamentPromptId: {prompt_id}")


def resolve_spin_prompt(catalog: dict[str, Any], prompt_id: str) -> dict[str, Any]:
    """Return a validated copy of the requested Spin the Bottle prompt."""
    for item in catalog.get("spinPrompts", []):
        if item["id"] == prompt_id:
            return deepcopy(item)
    raise _fail(f"Unknown spinPromptId: {prompt_id}")


def catalog_summary_for_planner(catalog: dict[str, Any]) -> dict[str, Any]:
    """Build a key-free catalog summary safe to send to the AI planner."""
    return {
        "tones": list(catalog["tones"]),
        "warmups": [
            {
                "id": w["id"],
                "title": w["title"],
                "tone": w["tone"],
                "description": w["description"],
            }
            for w in catalog["warmups"]
        ],
        "quizPacks": [
            {
                "id": p["id"],
                "title": p["title"],
                "category": p["category"],
                "difficulty": p["difficulty"],
                "tone": p["tone"],
                "questionCount": len(p["questions"]),
                "description": p["description"],
            }
            for p in catalog["quizPacks"]
        ],
        "ornamentPrompts": [
            {
                "id": o["id"],
                "tone": o["tone"],
                "prompt": o["prompt"],
                "description": o["description"],
            }
            for o in catalog["ornamentPrompts"]
        ],
    }
