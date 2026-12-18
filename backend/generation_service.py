from copy import deepcopy
from uuid import uuid4
import logging
import random
import time

from domain_port import DomainPort
from repository import RoomRepository
from rooms import system_clock_ms


logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 4


class GenerationService:

    def __init__(
        self,
        repository: RoomRepository,
        domain: DomainPort,
        clock_ms=system_clock_ms,
        sleep=time.sleep,
        enabled: bool = True,
    ):
        self.repository = repository
        self.domain = domain
        self.clock_ms = clock_ms
        self.sleep = sleep
        self.enabled = enabled

    def _load_reserved(self, room_id, generation_id):

        room = self.repository.get(room_id)

        if room is None:
            return None

        now_ms = self.clock_ms()

        if room["expiresAt"] <= now_ms // 1000:
            return None

        if room["phase"] != "PLANNING":
            return None

        generation = room.get("generation")

        if not generation:
            return None

        if generation["id"] != generation_id:
            return None

        return room

    def run_reserved_plan(self, room_id, generation_id):
        """
        Called only by the request that successfully
        reserves the planning generation.
        """

        room = self._load_reserved(room_id, generation_id)

        if room is None:
            return

        generation = room["generation"]
        aggregate = deepcopy(generation["inputAggregate"])
        duration = room["duration"]

        plan = None
        source = "fallback"

        if self.clock_ms() < generation["deadlineMs"]:

            if self.enabled:

                try:
                    plan = self.domain.generate_plan(
                        aggregate,
                        duration,
                    )

                    source = getattr(getattr(self.domain, "provider", None), "source", "bedrock")

                except Exception:
                    # Never log raw provider responses,
                    # credentials, or user information.
                    logger.warning("party_plan_provider_failed")

            if plan is None:
                plan = self.domain.deterministic_plan(
                    aggregate,
                    duration,
                )

                source = "fallback"

        self.commit_plan_if_current(
            room_id,
            generation_id,
            plan,
            source,
        )

    def commit_plan_if_current(
        self,
        room_id,
        generation_id,
        plan,
        source,
    ):
        """
        Retry database writes without repeating AI inference.
        Never overwrite a newer phase or generation.
        """

        recovery_action_id = str(uuid4())

        for attempt in range(MAX_ATTEMPTS):

            room = self._load_reserved(
                room_id,
                generation_id,
            )

            if room is None:
                return

            now_ms = self.clock_ms()
            generation = room["generation"]

            if now_ms >= generation["deadlineMs"]:

                # The AI lease expired. Use the domain's
                # deterministic deadline recovery.
                recovery_action = {
                    "actionId": recovery_action_id,
                    "phaseId": room["phaseId"],
                    "type": "advance",
                    "data": {},
                }

                candidate = self.domain.apply_action(
                    deepcopy(room),
                    room["hostId"],
                    recovery_action,
                    now_ms,
                )

            else:

                if plan is None:
                    plan = self.domain.deterministic_plan(
                        deepcopy(generation["inputAggregate"]),
                        room["duration"],
                    )
                    source = "fallback"

                candidate = self.domain.finalize_plan(
                    deepcopy(room),
                    generation_id,
                    deepcopy(plan),
                    source,
                    now_ms,
                )

            # Protect platform-owned immutable fields.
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
                    raise RuntimeError(
                        f"Domain changed immutable field: {field}"
                    )

            if (
                candidate["phase"] != "WARMUP"
                or candidate.get("generation") is not None
                or candidate["phaseId"] != room["phaseId"] + 1
            ):
                raise RuntimeError(
                    "Invalid generation completion transition"
                )

            candidate["version"] = room["version"] + 1
            candidate["updatedAtMs"] = now_ms

            committed = self.repository.replace_if_version(
                candidate,
                room["version"],
                now_ms // 1000,
            )

            if committed:
                return

            if attempt < MAX_ATTEMPTS - 1:
                self.sleep(random.uniform(0.005, 0.025))

        # The reservation remains recoverable after its deadline.
        logger.warning("party_plan_commit_conflict")
