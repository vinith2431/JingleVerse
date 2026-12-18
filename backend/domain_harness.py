import json
from typing import Any
from uuid import uuid4

from domain.adapter import build_domain
from domain.catalog import load_catalog
from domain.provider import FakePlannerProvider
from domain_port import DomainError
from generation_service import GenerationService
from local.fakes import InMemoryRepository
from rooms import RoomService


class FakeClock:
    """Deterministic millisecond clock for offline simulations and tests."""

    def __init__(self, start_ms: int = 1_800_000_000_000):
        self.now_ms = start_ms

    def __call__(self) -> int:
        return self.now_ms

    def advance(self, ms: int) -> int:
        self.now_ms += ms
        return self.now_ms


def _act(phase_id: int, action_type: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "actionId": str(uuid4()),
        "phaseId": phase_id,
        "type": action_type,
        "data": data or {},
    }


def run_scenario(
    duration: str = "short",
    simulate_provider_failure: bool = False,
) -> dict[str, Any]:
    """Run an end-to-end 3-player simulated party through Vinith's RoomService."""
    clock = FakeClock()
    repo = InMemoryRepository()
    catalog = load_catalog()

    if simulate_provider_failure:
        provider = FakePlannerProvider(error=TimeoutError("Simulated Bedrock timeout"))
    else:
        provider = FakePlannerProvider(
            response={
                "warmupId": "festive_traditions_poll",
                "quizPackId": "winter_easy",
                "questionCount": 1 if duration == "short" else 2,
                "ornamentPromptId": "wish_for_friends",
                "tone": "cozy",
            }
        )

    domain = build_domain(provider=provider, catalog=catalog)
    generation = GenerationService(
        repository=repo,
        domain=domain,
        clock_ms=clock,
        sleep=lambda _: None,
        enabled=True,
    )
    rooms = RoomService(
        repository=repo,
        domain=domain,
        clock_ms=clock,
        sleep=lambda _: None,
        on_reserved=generation.run_reserved_plan,
    )

    # 1. Host creates room; B and C join; outsider D is rejected
    created = rooms.create_room("A", {"name": "Cozy Cabin", "displayName": "Ash"})
    room_id = created["room"]["roomId"]
    invite = created["inviteToken"]

    rooms.join_room(room_id, "B", {"displayName": "Bea", "inviteToken": invite})
    rooms.join_room(room_id, "C", {"displayName": "Cam", "inviteToken": invite})

    outsider_blocked = False
    try:
        rooms.read_room(room_id, "D")
    except DomainError as exc:
        outsider_blocked = exc.status == 404 and exc.code == "ROOM_NOT_FOUND"

    # 2. Pick vibes and start
    rooms.mutate_room(room_id, "A", _act(1, "set_vibe", {"vibe": "cozy"}))
    rooms.mutate_room(room_id, "B", _act(1, "set_vibe", {"vibe": "cozy"}))
    rooms.mutate_room(room_id, "C", _act(1, "set_vibe", {"vibe": "playful"}))

    view = rooms.mutate_room(room_id, "A", _act(1, "start", {"duration": duration}))
    assert view["phase"] == "WARMUP"

    # 3. Warm-up poll
    for idx, player in enumerate(("A", "B", "C")):
        rooms.mutate_room(room_id, player, _act(view["phaseId"], "respond", {"optionIndex": idx % 2}))
    view = rooms.mutate_room(room_id, "A", _act(view["phaseId"], "advance"))

    # 4. Quiz / Emoji rounds (A and B answer index 1, C answers index 0)
    while view["phase"] == "QUIZ_QUESTION":
        rooms.mutate_room(room_id, "A", _act(view["phaseId"], "respond", {"optionIndex": 1}))
        rooms.mutate_room(room_id, "B", _act(view["phaseId"], "respond", {"optionIndex": 1}))
        rooms.mutate_room(room_id, "C", _act(view["phaseId"], "respond", {"optionIndex": 0}))
        view = rooms.mutate_room(room_id, "A", _act(view["phaseId"], "advance"))
        assert view["phase"] == "QUIZ_REVEAL"

        clock.advance(3_000)
        view = rooms.mutate_room(room_id, "A", _act(view["phaseId"], "advance"))

    assert view["phase"] == "ORNAMENTS"

    # 5. Ornaments (blank + opted-in text)
    rooms.mutate_room(room_id, "A", _act(view["phaseId"], "add_ornament", {"color": "red", "shareText": False}))
    rooms.mutate_room(
        room_id,
        "B",
        _act(view["phaseId"], "add_ornament", {"color": "gold", "shareText": True, "text": "Happy Holidays!"}),
    )
    rooms.mutate_room(room_id, "C", _act(view["phaseId"], "add_ornament", {"color": "blue", "shareText": False}))

    final_a = rooms.mutate_room(room_id, "A", _act(view["phaseId"], "advance"))
    final_b = rooms.read_room(room_id, "B")["room"]

    return {
        "outsiderBlocked": outsider_blocked,
        "plan": final_a["plan"],
        "scores": final_a["scores"],
        "ornamentsA": final_a["ornaments"],
        "ornamentsB": final_b["ornaments"],
        "phase": final_a["phase"],
    }


if __name__ == "__main__":
    print("=== Bedrock Mock Run ===")
    print(json.dumps(run_scenario(duration="short", simulate_provider_failure=False), indent=2))
    print("\n=== Deterministic Fallback Run ===")
    print(json.dumps(run_scenario(duration="standard", simulate_provider_failure=True), indent=2))