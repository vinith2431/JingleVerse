from copy import deepcopy
from uuid import uuid4

import pytest

from generation_service import GenerationService
from rooms import RoomService
from local.fakes import InMemoryRepository, StubDomain


class FakeClock:

    def __init__(self):
        self.now = 1_800_000_000_000

    def __call__(self):
        return self.now

    def advance(self, milliseconds):
        self.now += milliseconds


def make_action(phase_id, action_type, data=None):

    return {
        "actionId": str(uuid4()),
        "phaseId": phase_id,
        "type": action_type,
        "data": data or {},
    }


def setup_room(domain=None, enabled=True):

    clock = FakeClock()
    repository = InMemoryRepository()

    if domain is None:
        domain = StubDomain()

    generation = GenerationService(
        repository=repository,
        domain=domain,
        clock_ms=clock,
        sleep=lambda _: None,
        enabled=enabled,
    )

    rooms = RoomService(
        repository=repository,
        domain=domain,
        clock_ms=clock,
        sleep=lambda _: None,
    )

    created = rooms.create_room(
        "host",
        {
            "name": "Christmas Party",
            "displayName": "Santa",
        },
    )

    room_id = created["room"]["roomId"]

    rooms.join_room(
        room_id,
        "guest",
        {
            "displayName": "Elf",
            "inviteToken": created["inviteToken"],
        },
    )

    rooms.mutate_room(
        room_id,
        "host",
        make_action(
            1,
            "start",
            {"duration": "short"},
        ),
    )

    room = repository.get(room_id)

    assert room["phase"] == "PLANNING"

    generation_id = room["generation"]["id"]

    return (
        clock,
        repository,
        domain,
        generation,
        rooms,
        room_id,
        generation_id,
    )


def test_successful_generation():

    _, repo, domain, service, _, rid, gid = setup_room()

    service.run_reserved_plan(rid, gid)

    room = repo.get(rid)

    assert room["phase"] == "WARMUP"
    assert room["generation"] is None
    assert room["plan"]["source"] == "bedrock"
    assert domain.generate_calls == 1


def test_provider_failure_uses_fallback():

    domain = StubDomain(fail_plan=True)

    _, repo, _, service, _, rid, gid = setup_room(domain)

    service.run_reserved_plan(rid, gid)

    room = repo.get(rid)

    assert room["phase"] == "WARMUP"
    assert room["plan"]["source"] == "fallback"
    assert domain.generate_calls == 1


def test_ai_disabled():

    _, repo, domain, service, _, rid, gid = setup_room(
        enabled=False
    )

    service.run_reserved_plan(rid, gid)

    room = repo.get(rid)

    assert room["phase"] == "WARMUP"
    assert room["plan"]["source"] == "fallback"
    assert domain.generate_calls == 0


def test_wrong_generation_is_ignored():

    _, repo, domain, service, _, rid, _ = setup_room()

    before = repo.get(rid)

    service.run_reserved_plan(rid, str(uuid4()))

    assert repo.get(rid) == before
    assert domain.generate_calls == 0


def test_unknown_room_is_ignored():

    _, _, domain, service, _, _, gid = setup_room()

    service.run_reserved_plan(str(uuid4()), gid)

    assert domain.generate_calls == 0


def test_completed_generation_is_not_repeated():

    _, repo, domain, service, _, rid, gid = setup_room()

    service.run_reserved_plan(rid, gid)

    before = repo.get(rid)

    service.run_reserved_plan(rid, gid)

    assert repo.get(rid) == before
    assert domain.generate_calls == 1


def test_expired_room_is_ignored():

    clock, repo, domain, service, _, rid, gid = setup_room()

    before = repo.get(rid)

    clock.advance(86_401_000)

    service.run_reserved_plan(rid, gid)

    assert domain.generate_calls == 0
    assert repo.get(rid) == before


def test_expired_generation_uses_fallback():

    clock, repo, domain, service, _, rid, gid = setup_room()

    clock.advance(16_000)

    service.run_reserved_plan(rid, gid)

    room = repo.get(rid)

    assert room["phase"] == "WARMUP"
    assert room["plan"]["source"] == "fallback"
    assert domain.generate_calls == 0


def test_late_ai_response_uses_fallback(monkeypatch):

    clock, repo, domain, service, _, rid, gid = setup_room()

    original_generate = domain.generate_plan

    def slow_generate(aggregate, duration):

        plan = original_generate(aggregate, duration)

        clock.advance(16_000)

        return plan

    monkeypatch.setattr(
        domain,
        "generate_plan",
        slow_generate,
    )

    service.run_reserved_plan(rid, gid)

    room = repo.get(rid)

    assert room["phase"] == "WARMUP"
    assert room["plan"]["source"] == "fallback"
    assert domain.generate_calls == 1


def test_database_conflict_does_not_repeat_ai(monkeypatch):

    clock, repo, domain, service, _, rid, gid = setup_room()

    original_replace = repo.replace_if_version
    initial_version = repo.get(rid)["version"]

    calls = 0

    def conflicting_replace(candidate, expected, now_s):

        nonlocal calls
        calls += 1

        if calls == 1:

            concurrent_room = repo.get(rid)

            concurrent_room["version"] += 1
            concurrent_room["updatedAtMs"] = clock()

            assert original_replace(
                concurrent_room,
                expected,
                now_s,
            )

            return False

        return original_replace(
            candidate,
            expected,
            now_s,
        )

    monkeypatch.setattr(
        repo,
        "replace_if_version",
        conflicting_replace,
    )

    service.run_reserved_plan(rid, gid)

    room = repo.get(rid)

    assert room["phase"] == "WARMUP"
    assert room["version"] == initial_version + 2
    assert domain.generate_calls == 1
    assert calls == 2


def test_late_ai_cannot_overwrite_committed_fallback(monkeypatch):

    clock, repo, domain, service, rooms, rid, gid = setup_room()

    original_generate = domain.generate_plan

    recovered = None

    def slow_generate(aggregate, duration):

        nonlocal recovered

        plan = original_generate(aggregate, duration)

        clock.advance(16_000)

        current = repo.get(rid)

        rooms.mutate_room(
            rid,
            "host",
            make_action(
                current["phaseId"],
                "advance",
            ),
        )

        recovered = deepcopy(repo.get(rid))

        return plan

    monkeypatch.setattr(
        domain,
        "generate_plan",
        slow_generate,
    )

    service.run_reserved_plan(rid, gid)

    final = repo.get(rid)

    assert recovered is not None
    assert final == recovered
    assert final["phase"] == "WARMUP"
    assert final["plan"]["source"] == "fallback"
    assert domain.generate_calls == 1


def test_room_service_generation_integration():

    clock = FakeClock()
    repo = InMemoryRepository()
    domain = StubDomain()

    generation = GenerationService(
        repository=repo,
        domain=domain,
        clock_ms=clock,
        sleep=lambda _: None,
    )

    rooms = RoomService(
        repository=repo,
        domain=domain,
        clock_ms=clock,
        sleep=lambda _: None,
        on_reserved=generation.run_reserved_plan,
    )

    created = rooms.create_room(
        "host",
        {
            "name": "Christmas Party",
            "displayName": "Santa",
        },
    )

    rid = created["room"]["roomId"]

    rooms.join_room(
        rid,
        "guest",
        {
            "displayName": "Elf",
            "inviteToken": created["inviteToken"],
        },
    )

    rooms.mutate_room(
        rid,
        "host",
        make_action(
            1,
            "start",
            {"duration": "short"},
        ),
    )

    room = repo.get(rid)

    assert room["phase"] == "WARMUP"
    assert room["plan"]["source"] == "bedrock"
    assert domain.generate_calls == 1
