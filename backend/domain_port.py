from typing import Any, Protocol

RoomRecord = dict[str, Any]
RoomView = dict[str, Any]
Action = dict[str, Any]
PartyPlan = dict[str, Any]


class DomainError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status: int = 400,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class DomainPort(Protocol):

    def apply_action(
        self,
        room: RoomRecord,
        actor_id: str,
        action: Action,
        now_ms: int,
    ) -> RoomRecord:
        ...

    def deterministic_plan(
        self,
        aggregate: dict[str, Any],
        duration: str,
    ) -> PartyPlan:
        ...

    def generate_plan(
        self,
        aggregate: dict[str, Any],
        duration: str,
    ) -> PartyPlan:
        ...

    def finalize_plan(
        self,
        room: RoomRecord,
        generation_id: str,
        plan: PartyPlan,
        source: str,
        now_ms: int,
    ) -> RoomRecord:
        ...

    def project_room(
        self,
        room: RoomRecord,
        actor_id: str,
        now_ms: int,
    ) -> RoomView:
        ...