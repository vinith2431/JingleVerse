import random
import time

from copy import deepcopy
from typing import Callable
from uuid import uuid4

from auth import require_member
from domain_port import DomainPort, DomainError, RoomRecord
from invites import issue_invite, verify_invite
from repository import RoomRepository


MAX_MEMBERS = 6
ROOM_TTL_SECONDS = 86400
MAX_ATTEMPTS = 4


def system_clock_ms() -> int:
    return time.time_ns() // 1_000_000


class RoomService:

    def __init__(
        self,
        repository: RoomRepository,
        domain: DomainPort,
        clock_ms: Callable[[], int] = system_clock_ms,
        sleep: Callable[[float], None] = time.sleep,
        on_reserved: Callable[[str, str], None] | None = None,
    ):
        self.repository = repository
        self.domain = domain
        self.clock_ms = clock_ms
        self.sleep = sleep
        self.on_reserved = on_reserved

    def _pause_before_retry(self):
        self.sleep(random.uniform(0.005, 0.025))

    def _load_active(self, room_id: str) -> RoomRecord:
        room = self.repository.get(room_id)

        if (
            room is None
            or room["expiresAt"] <= self.clock_ms() // 1000
        ):
            raise DomainError(
                "ROOM_NOT_FOUND",
                "Room not found",
                404,
            )

        return room

    def _conflict(self):
        raise DomainError(
            "CONFLICT",
            "Room changed. Please try again.",
            409,
        )

    def create_room(
        self,
        actor_id: str,
        data: dict,
    ) -> dict:
        """Create a private room and return its invitation."""

        for _ in range(MAX_ATTEMPTS):
            now_ms = self.clock_ms()

            room_id = str(uuid4())
            token, digest = issue_invite()

            room = {
                "roomId": room_id,
                "name": data["name"],
                "version": 1,
                "createdAtMs": now_ms,
                "updatedAtMs": now_ms,
                "expiresAt": (
                    now_ms // 1000 + ROOM_TTL_SECONDS
                ),
                "visibility": "private",
                "hostId": actor_id,
                "inviteHash": digest,

                "members": {
                    actor_id: {
                        "displayName": data["displayName"],
                        "vibe": None,
                        "joinedAtMs": now_ms,
                    }
                },

                "eligibleMemberIds": [],

                "phase": "LOBBY",
                "phaseId": 1,
                "phaseStartedAtMs": now_ms,
                "phaseEndsAtMs": None,

                "duration": None,
                "generation": None,
                "plan": None,

                "warmup": None,
                "questions": [],
                "currentQuestionIndex": None,

                "roundAnswers": {},
                "scoreByMemberId": {
                    actor_id: 0,
                },
                "scoredPhaseIds": [],
                "ornaments": {},

                "completedAtMs": None,
            }

            if self.repository.create(room):
                return {
                    "room": self.domain.project_room(
                        room,
                        actor_id,
                        now_ms,
                    ),
                    "inviteToken": token,
                }

        self._conflict()

    def join_room(
        self,
        room_id: str,
        actor_id: str,
        data: dict,
    ) -> dict:
        """Join a room using a valid invitation."""

        for _ in range(MAX_ATTEMPTS):
            room = self._load_active(room_id)
            now_ms = self.clock_ms()

            # Existing members can resume their session.
            if actor_id in room["members"]:
                return self.domain.project_room(
                    room,
                    actor_id,
                    now_ms,
                )

            # Check the invitation before exposing room details.
            if not verify_invite(
                data["inviteToken"],
                room["inviteHash"],
            ):
                raise DomainError(
                    "ROOM_NOT_FOUND",
                    "Room not found",
                    404,
                )

            if room["phase"] != "LOBBY":
                raise DomainError(
                    "CONFLICT",
                    "The party has already started",
                    409,
                )

            if len(room["members"]) >= MAX_MEMBERS:
                raise DomainError(
                    "ROOM_FULL",
                    "Room is full",
                    409,
                )

            updated = deepcopy(room)

            updated["members"][actor_id] = {
                "displayName": data["displayName"],
                "vibe": None,
                "joinedAtMs": now_ms,
            }

            updated["scoreByMemberId"][actor_id] = 0
            updated["version"] = room["version"] + 1
            updated["updatedAtMs"] = now_ms

            if self.repository.replace_if_version(
                updated,
                room["version"],
                now_ms // 1000,
            ):
                return self.domain.project_room(
                    updated,
                    actor_id,
                    now_ms,
                )

            self._pause_before_retry()

        self._conflict()

    def read_room(
        self,
        room_id: str,
        actor_id: str,
        since_version: int | None = None,
    ) -> dict:
        """Retrieve a room only for an authorized member."""

        room = self._load_active(room_id)

        require_member(room, actor_id)

        now_ms = self.clock_ms()

        # Timed views can change permissions without any write, including
        # host-only early advancement during the reveal. Refresh on each poll.
        if since_version == room["version"] and room["phaseEndsAtMs"] is None:
            return {
                "changed": False,
                "version": room["version"],
                "serverNowMs": now_ms,
            }

        return {
            "changed": True,
            "room": self.domain.project_room(
                room,
                actor_id,
                now_ms,
            ),
        }

    def mutate_room(
        self,
        room_id: str,
        actor_id: str,
        action: dict,
    ) -> dict:
        """Apply an action using optimistic concurrency control."""

        # Server-generated identifier remains stable across retries.
        generation_id = (
            str(uuid4())
            if action["type"] == "start"
            else None
        )

        trusted_action = deepcopy(action)
        trusted_action.pop("generationId", None)

        if generation_id:
            trusted_action["generationId"] = generation_id

        for _ in range(MAX_ATTEMPTS):
            room = self._load_active(room_id)

            require_member(room, actor_id)

            now_ms = self.clock_ms()

            if action["phaseId"] != room["phaseId"]:
                raise DomainError(
                    "STALE_PHASE",
                    "Room phase has changed",
                    409,
                )

            candidate = self.domain.apply_action(
                deepcopy(room),
                actor_id,
                deepcopy(trusted_action),
                now_ms,
            )

            # The domain layer must not modify platform metadata.
            immutable_fields = (
                "roomId",
                "hostId",
                "inviteHash",
                "createdAtMs",
                "expiresAt",
                "version",
            )

            for field in immutable_fields:
                if candidate.get(field) != room.get(field):
                    raise DomainError(
                        "UNAVAILABLE",
                        "Invalid domain transition",
                        503,
                    )

            # Identical actions do not create another write.
            if candidate == room:
                return self.domain.project_room(
                    room,
                    actor_id,
                    now_ms,
                )

            candidate["version"] = room["version"] + 1
            candidate["updatedAtMs"] = now_ms

            if not self.repository.replace_if_version(
                candidate,
                room["version"],
                now_ms // 1000,
            ):
                self._pause_before_retry()
                continue

            # Only the winning start transition launches generation.
            reserved = (
                action["type"] == "start"
                and room["phase"] == "LOBBY"
                and candidate["phase"] == "PLANNING"
                and (candidate.get("generation") or {}).get("id")
                == generation_id
            )

            if reserved and self.on_reserved:
                self.on_reserved(room_id, generation_id)

                candidate = self._load_active(room_id)
                require_member(candidate, actor_id)

            return self.domain.project_room(
                candidate,
                actor_id,
                self.clock_ms(),
            )

        self._conflict()
