"""
Local test doubles.

Development and testing only.
Never use these adapters in the deployed backend.
"""

import json

from copy import deepcopy
from threading import Lock

from auth import require_host, require_member
from domain_port import DomainError, RoomRecord


class InMemoryRepository:

    def __init__(self):
        self._rooms = {}
        self._lock = Lock()

    def get(self, room_id: str) -> RoomRecord | None:
        """Return a copy so callers cannot mutate stored state."""

        with self._lock:
            room = self._rooms.get(room_id)
            return deepcopy(room)

    def create(self, room: RoomRecord) -> bool:
        """Insert a room only if its ID does not exist."""

        if (
            type(room.get("version")) is not int
            or room["version"] != 1
        ):
            raise ValueError(
                "New rooms must start at version 1"
            )

        with self._lock:
            room_id = room["roomId"]

            if room_id in self._rooms:
                return False

            self._rooms[room_id] = deepcopy(room)

            return True

    def replace_if_version(
        self,
        room: RoomRecord,
        expected_version: int,
        now_s: int,
    ) -> bool:
        """Simulate DynamoDB conditional writes."""

        if (
            type(expected_version) is not int
            or expected_version < 1
        ):
            raise ValueError("Invalid expected version")

        if (
            type(room.get("version")) is not int
            or room["version"] != expected_version + 1
        ):
            raise ValueError("Invalid version increment")

        with self._lock:
            current = self._rooms.get(room["roomId"])

            if current is None:
                return False

            if current["version"] != expected_version:
                return False

            if current["expiresAt"] <= now_s:
                return False

            if current["expiresAt"] != room["expiresAt"]:
                return False

            self._rooms[room["roomId"]] = deepcopy(room)

            return True


class StubDomain:
    """
    Temporary implementation of DomainPort.

    Supports enough transitions to test platform integration.
    The real gameplay logic belongs to Member 3.
    """

    def __init__(self, fail_plan: bool = False):
        self.fail_plan = fail_plan
        self.generate_calls = 0

    def deterministic_plan(
        self,
        aggregate: dict,
        duration: str,
    ) -> dict:

        return {
            "warmupId": "festive_traditions_poll",
            "quizPackId": "winter_easy",
            "questionCount": 1 if duration == "short" else 2,
            "ornamentPromptId": "wish_for_friends",
            "tone": "cozy",
        }

    def generate_plan(
        self,
        aggregate: dict,
        duration: str,
    ) -> dict:

        self.generate_calls += 1

        if self.fail_plan:
            raise DomainError(
                "UNAVAILABLE",
                "Simulated provider failure",
                503,
            )

        return self.deterministic_plan(
            aggregate,
            duration,
        )

    def apply_action(
        self,
        room: dict,
        actor_id: str,
        action: dict,
        now_ms: int,
    ) -> dict:

        require_member(room, actor_id)

        if action["phaseId"] != room["phaseId"]:
            raise DomainError(
                "STALE_PHASE",
                "Room phase has changed",
                409,
            )

        updated = deepcopy(room)
        action_type = action["type"]
        data = action["data"]

        if action_type == "set_vibe":
            if room["phase"] != "LOBBY":
                raise DomainError(
                    "CONFLICT",
                    "Vibes can only change in the lobby",
                    409,
                )

            updated["members"][actor_id]["vibe"] = data["vibe"]

            return updated

        if action_type == "start":
            require_host(room, actor_id)

            if room["phase"] != "LOBBY":
                raise DomainError(
                    "CONFLICT",
                    "Party already started",
                    409,
                )

            if len(room["members"]) < 2:
                raise DomainError(
                    "CONFLICT",
                    "At least two players are required",
                    409,
                )

            generation_id = action.get("generationId")

            if not generation_id:
                raise DomainError(
                    "UNAVAILABLE",
                    "Missing server generation identifier",
                    503,
                )

            aggregate = {
                "cozy": 0,
                "playful": 0,
                "competitive": 0,
            }

            for member in room["members"].values():
                vibe = member.get("vibe")

                if vibe in aggregate:
                    aggregate[vibe] += 1

            updated["phase"] = "PLANNING"
            updated["phaseId"] += 1
            updated["phaseStartedAtMs"] = now_ms
            updated["phaseEndsAtMs"] = now_ms + 15000
            updated["duration"] = data["duration"]

            updated["eligibleMemberIds"] = list(
                room["members"]
            )

            updated["generation"] = {
                "id": generation_id,
                "deadlineMs": now_ms + 15000,
                "inputAggregate": aggregate,
            }

            return updated

        if action_type == "advance":
            if (
                room["phase"] == "PLANNING"
                and now_ms >= room["generation"]["deadlineMs"]
            ):
                plan = self.deterministic_plan(
                    room["generation"]["inputAggregate"],
                    room["duration"],
                )

                return self._enter_warmup(
                    room,
                    plan,
                    "fallback",
                    now_ms,
                )

        raise DomainError(
            "INVALID_INPUT",
            "Action not implemented in test stub",
            400,
        )

    def _enter_warmup(
        self,
        room: dict,
        plan: dict,
        source: str,
        now_ms: int,
    ) -> dict:

        updated = deepcopy(room)

        updated["plan"] = {
            **deepcopy(plan),
            "source": source,
        }

        updated["generation"] = None
        updated["phase"] = "WARMUP"
        updated["phaseId"] += 1
        updated["phaseStartedAtMs"] = now_ms
        updated["phaseEndsAtMs"] = now_ms + 30000

        return updated

    def finalize_plan(
        self,
        room: dict,
        generation_id: str,
        plan: dict,
        source: str,
        now_ms: int,
    ) -> dict:

        generation = room.get("generation") or {}

        if (
            room["phase"] != "PLANNING"
            or generation.get("id") != generation_id
            or now_ms >= generation.get("deadlineMs", 0)
        ):
            raise DomainError(
                "CONFLICT",
                "Generation is no longer active",
                409,
            )

        return self._enter_warmup(
            room,
            plan,
            source,
            now_ms,
        )

    def project_room(
        self,
        room: dict,
        actor_id: str,
        now_ms: int,
    ) -> dict:

        require_member(room, actor_id)

        members = [
            {
                "id": member_id,
                "displayName": member["displayName"],
                "vibe": member.get("vibe"),
            }
            for member_id, member
            in room["members"].items()
        ]

        plan = room.get("plan")
        public_plan = None

        if plan:
            public_plan = {
                "source": plan["source"],
                "tone": plan["tone"],
                "warmupTitle": "Festive choices",
                "quizTitle": "Winter basics",
                "questionCount": plan["questionCount"],
                "ornamentPrompt": "Choose an ornament",
            }

        current = None

        if room["phase"] == "WARMUP":
            current = {
                "promptId": "test-warmup",
                "prompt": "Choose your favorite festive activity",
                "options": [
                    "Decorating",
                    "Playing games",
                    "Sharing gifts",
                ],
            }

        return {
            "roomId": room["roomId"],
            "name": room["name"],
            "version": room["version"],
            "hostId": room["hostId"],
            "selfId": actor_id,
            "serverNowMs": now_ms,
            "phase": room["phase"],
            "phaseId": room["phaseId"],
            "phaseEndsAtMs": room.get("phaseEndsAtMs"),
            "members": members,
            "eligibleCount": len(
                room.get("eligibleMemberIds", [])
            ),
            "myVibe": room["members"][actor_id].get("vibe"),
            "plan": public_plan,
            "current": current,
            "myAnswer": None,
            "answeredCount": 0,
            "reveal": None,
            "scores": [],
            "ornaments": [],
            "myOrnamentSubmitted": False,
            "canStart": (
                actor_id == room["hostId"]
                and room["phase"] == "LOBBY"
                and len(members) >= 2
            ),
            "canRespond": False,
            "canAdvance": (
                room["phase"] == "PLANNING"
                and now_ms >= room.get("phaseEndsAtMs", 0)
            ),
            "canAddOrnament": False,
        }


def make_event(
    actor: str,
    route: str,
    body: dict | None = None,
    *,
    client_id: str = "test-client",
    room_id: str | None = None,
    query: dict | None = None,
) -> dict:
    """Build a simulated API Gateway event for local tests."""

    return {
        "version": "2.0",
        "routeKey": route,
        "requestContext": {
            "requestId": "test-request",
            "http": {
                "method": route.split(" ")[0],
            },
            "authorizer": {
                "jwt": {
                    "claims": {
                        "sub": actor,
                        "client_id": client_id,
                        "token_use": "access",
                    }
                }
            },
        },
        "pathParameters": (
            {"roomId": room_id}
            if room_id is not None
            else {}
        ),
        "queryStringParameters": query or {},
        "body": (
            json.dumps(body)
            if body is not None
            else None
        ),
        "isBase64Encoded": False,
    }
