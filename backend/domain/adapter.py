from typing import Any

from domain_port import Action, DomainPort, PartyPlan, RoomRecord, RoomView

from domain import provider as default_provider
from domain.catalog import load_catalog
from domain.engine import apply_action as engine_apply_action
from domain.engine import finalize_plan as engine_finalize_plan
from domain.planner import deterministic_plan as planner_deterministic_plan
from domain.planner import generate_plan as planner_generate_plan
from domain.projection import project_room as projection_project_room


class DomainEngine:
    """Concrete DomainPort implementation binding catalog, engine, planner, and projection."""

    def __init__(self, provider: Any, catalog: dict[str, Any]):
        self.provider = provider
        self.catalog = catalog

    def apply_action(
        self,
        room: RoomRecord,
        actor_id: str,
        action: Action,
        now_ms: int,
    ) -> RoomRecord:
        return engine_apply_action(room, actor_id, action, now_ms, self.catalog)

    def deterministic_plan(
        self,
        aggregate: dict[str, Any],
        duration: str,
    ) -> PartyPlan:
        return planner_deterministic_plan(aggregate, duration, self.catalog)

    def generate_plan(
        self,
        aggregate: dict[str, Any],
        duration: str,
    ) -> PartyPlan:
        return planner_generate_plan(aggregate, duration, self.catalog, self.provider)

    def finalize_plan(
        self,
        room: RoomRecord,
        generation_id: str,
        plan: PartyPlan,
        source: str,
        now_ms: int,
    ) -> RoomRecord:
        return engine_finalize_plan(room, generation_id, plan, source, now_ms, self.catalog)

    def project_room(
        self,
        room: RoomRecord,
        actor_id: str,
        now_ms: int,
    ) -> RoomView:
        return projection_project_room(room, actor_id, now_ms, self.catalog)


def build_domain(provider: Any = None, catalog: dict[str, Any] | None = None) -> DomainPort:
    """Construct the JingleVerse domain engine with no network calls at import time."""
    resolved_catalog = catalog if catalog is not None else load_catalog()
    resolved_provider = provider if provider is not None else default_provider
    return DomainEngine(resolved_provider, resolved_catalog)