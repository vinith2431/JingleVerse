import pytest

from copy import deepcopy

from domain_port import DomainError
from auth import actor_from_claims

from local.fakes import (
    InMemoryRepository,
    StubDomain,
    make_event,
)


@pytest.fixture
def room():
    return {
        "roomId": "room-1",
        "name": "Christmas Cabin",
        "version": 1,
        "hostId": "host-1",
        "inviteHash": "private-digest",
        "expiresAt": 2000,
        "phase": "LOBBY",
        "phaseId": 1,
        "phaseEndsAtMs": None,
        "generation": None,
        "plan": None,
        "members": {
            "host-1": {
                "displayName": "Host",
                "vibe": "cozy",
            },
            "guest-1": {
                "displayName": "Guest",
                "vibe": None,
            },
        },
    }


def test_inmemory_create_and_read(room):
    repo = InMemoryRepository()

    assert repo.create(room) is True
    assert repo.get("room-1") == room


def test_duplicate_room(room):
    repo = InMemoryRepository()

    assert repo.create(room) is True
    assert repo.create(room) is False


def test_copy_isolation(room):
    repo = InMemoryRepository()
    repo.create(room)

    fetched = repo.get("room-1")
    fetched["members"]["host-1"]["vibe"] = "playful"

    assert (
        repo.get("room-1")["members"]["host-1"]["vibe"]
        == "cozy"
    )


def test_version_conflict(room):
    repo = InMemoryRepository()
    repo.create(room)

    first = {**room, "version": 2, "name": "First"}
    second = {**room, "version": 2, "name": "Second"}

    assert repo.replace_if_version(first, 1, 1000)
    assert not repo.replace_if_version(second, 1, 1000)

    assert repo.get("room-1")["name"] == "First"


def test_expired_room(room):
    repo = InMemoryRepository()
    repo.create(room)

    updated = {**room, "version": 2}

    assert not repo.replace_if_version(
        updated,
        1,
        2000,
    )


def test_set_vibe(room):
    domain = StubDomain()
    original = deepcopy(room)

    updated = domain.apply_action(
        room,
        "guest-1",
        {
            "type": "set_vibe",
            "phaseId": 1,
            "data": {"vibe": "playful"},
        },
        1000000,
    )

    assert updated["members"]["guest-1"]["vibe"] == "playful"
    assert room == original


def start_party(domain, room):
    return domain.apply_action(
        room,
        "host-1",
        {
            "type": "start",
            "phaseId": 1,
            "generationId": "gen-1",
            "data": {"duration": "short"},
        },
        1000000,
    )


def test_start_reservation(room):
    domain = StubDomain()
    updated = start_party(domain, room)

    assert updated["phase"] == "PLANNING"
    assert updated["generation"]["id"] == "gen-1"
    assert updated["phaseId"] == 2
    assert domain.generate_calls == 0


def test_provider_failure():
    domain = StubDomain(fail_plan=True)

    with pytest.raises(DomainError):
        domain.generate_plan({}, "short")

    assert domain.generate_calls == 1


def test_finalize_plan(room):
    domain = StubDomain()

    planning = start_party(domain, room)
    plan = domain.generate_plan({}, "short")

    updated = domain.finalize_plan(
        planning,
        "gen-1",
        plan,
        "bedrock",
        1001000,
    )

    assert updated["phase"] == "WARMUP"
    assert updated["generation"] is None


def test_expired_generation_fallback(room):
    domain = StubDomain()

    planning = start_party(domain, room)

    updated = domain.apply_action(
        planning,
        "guest-1",
        {
            "type": "advance",
            "phaseId": 2,
            "data": {},
        },
        1015000,
    )

    assert updated["phase"] == "WARMUP"
    assert updated["plan"]["source"] == "fallback"


def test_projection_hides_private_fields(room):
    domain = StubDomain()

    view = domain.project_room(
        room,
        "guest-1",
        1000000,
    )

    assert "inviteHash" not in view
    assert "generation" not in view
    assert view["selfId"] == "guest-1"
    assert view["canStart"] is False


def test_simulated_api_event():
    event = make_event(
        "guest-1",
        "POST /rooms",
        {"name": "Christmas Cabin"},
    )

    assert actor_from_claims(
        event,
        "test-client",
    ) == "guest-1"
