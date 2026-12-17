import pytest

from uuid import uuid4

from domain_port import DomainError
from rooms import RoomService

from local.fakes import (
    InMemoryRepository,
    StubDomain,
)


class FakeClock:

    def __init__(self, now=1_000_000):
        self.now = now

    def __call__(self):
        return self.now


@pytest.fixture
def setup():
    repo = InMemoryRepository()
    domain = StubDomain()
    clock = FakeClock()

    service = RoomService(
        repository=repo,
        domain=domain,
        clock_ms=clock,
        sleep=lambda seconds: None,
    )

    return service, repo, domain, clock


def create(service):
    return service.create_room(
        "host-1",
        {
            "name": "Christmas Cabin",
            "displayName": "Vinith",
        },
    )


def join(service, created, actor="guest-1"):
    return service.join_room(
        created["room"]["roomId"],
        actor,
        {
            "displayName": actor,
            "inviteToken": created["inviteToken"],
        },
    )


def action(action_type, phase_id, data):
    return {
        "actionId": str(uuid4()),
        "phaseId": phase_id,
        "type": action_type,
        "data": data,
    }


def test_create_room(setup):
    service, repo, _, _ = setup

    created = create(service)

    view = created["room"]

    assert view["phase"] == "LOBBY"
    assert view["version"] == 1
    assert view["hostId"] == "host-1"
    assert len(view["members"]) == 1
    assert created["inviteToken"]


def test_invitation_hash_not_exposed(setup):
    service, repo, _, _ = setup

    created = create(service)
    view = created["room"]

    stored = repo.get(view["roomId"])

    assert "inviteHash" not in view
    assert stored["inviteHash"] != created["inviteToken"]
    assert "inviteToken" not in stored


def test_create_room_expiry(setup):
    service, repo, _, clock = setup

    created = create(service)

    stored = repo.get(created["room"]["roomId"])

    assert stored["expiresAt"] == clock.now // 1000 + 86400


def test_join_room(setup):
    service, repo, _, _ = setup

    created = create(service)
    view = join(service, created)

    assert len(view["members"]) == 2
    assert view["version"] == 2
    assert view["selfId"] == "guest-1"


def test_duplicate_join(setup):
    service, repo, _, _ = setup

    created = create(service)

    first = join(service, created)
    second = join(service, created)

    assert len(second["members"]) == 2
    assert second["version"] == first["version"]


def test_invalid_invitation(setup):
    service, repo, _, _ = setup

    created = create(service)

    with pytest.raises(DomainError) as exc:
        service.join_room(
            created["room"]["roomId"],
            "stranger",
            {
                "displayName": "Stranger",
                "inviteToken": "invalid-token",
            },
        )

    assert exc.value.status == 404


def test_room_capacity(setup):
    service, repo, _, _ = setup

    created = create(service)

    for i in range(5):
        join(service, created, f"guest-{i}")

    with pytest.raises(DomainError) as exc:
        join(service, created, "extra-player")

    assert exc.value.code == "ROOM_FULL"


def test_read_room(setup):
    service, repo, _, _ = setup

    created = create(service)

    result = service.read_room(
        created["room"]["roomId"],
        "host-1",
    )

    assert result["changed"] is True
    assert result["room"]["name"] == "Christmas Cabin"


def test_unchanged_room_version(setup):
    service, repo, _, _ = setup

    created = create(service)

    result = service.read_room(
        created["room"]["roomId"],
        "host-1",
        since_version=1,
    )

    assert result["changed"] is False
    assert result["version"] == 1
    assert "room" not in result


def test_outsider_cannot_read(setup):
    service, repo, _, _ = setup

    created = create(service)

    with pytest.raises(DomainError) as exc:
        service.read_room(
            created["room"]["roomId"],
            "outsider",
        )

    assert exc.value.status == 404


def test_expired_room(setup):
    service, repo, _, clock = setup

    created = create(service)

    clock.now += 86400 * 1000

    with pytest.raises(DomainError) as exc:
        service.read_room(
            created["room"]["roomId"],
            "host-1",
        )

    assert exc.value.status == 404


def test_set_vibe(setup):
    service, repo, _, _ = setup

    created = create(service)

    result = service.mutate_room(
        created["room"]["roomId"],
        "host-1",
        action(
            "set_vibe",
            1,
            {"vibe": "playful"},
        ),
    )

    assert result["myVibe"] == "playful"
    assert result["version"] == 2


def test_identical_action_no_write(setup):
    service, repo, _, _ = setup

    created = create(service)
    room_id = created["room"]["roomId"]

    command = action(
        "set_vibe",
        1,
        {"vibe": "cozy"},
    )

    first = service.mutate_room(
        room_id, "host-1", command
    )

    second = service.mutate_room(
        room_id, "host-1", command
    )

    assert first["version"] == second["version"]


def test_stale_phase(setup):
    service, repo, _, _ = setup

    created = create(service)

    with pytest.raises(DomainError) as exc:
        service.mutate_room(
            created["room"]["roomId"],
            "host-1",
            action(
                "set_vibe",
                99,
                {"vibe": "cozy"},
            ),
        )

    assert exc.value.code == "STALE_PHASE"


def test_start_party(setup):
    service, repo, domain, _ = setup

    created = create(service)
    join(service, created)

    result = service.mutate_room(
        created["room"]["roomId"],
        "host-1",
        action(
            "start",
            1,
            {"duration": "short"},
        ),
    )

    assert result["phase"] == "PLANNING"
    assert result["phaseId"] == 2

    # Inference is handled by the next module.
    assert domain.generate_calls == 0


def test_guest_cannot_start(setup):
    service, repo, _, _ = setup

    created = create(service)
    join(service, created)

    with pytest.raises(DomainError) as exc:
        service.mutate_room(
            created["room"]["roomId"],
            "guest-1",
            action(
                "start",
                1,
                {"duration": "short"},
            ),
        )

    assert exc.value.status == 403


def test_cannot_join_active_party(setup):
    service, repo, _, _ = setup

    created = create(service)
    join(service, created)

    service.mutate_room(
        created["room"]["roomId"],
        "host-1",
        action(
            "start",
            1,
            {"duration": "short"},
        ),
    )

    with pytest.raises(DomainError) as exc:
        join(service, created, "late-guest")

    assert exc.value.status == 409


def test_retry_preserves_other_player_update(
    setup,
    monkeypatch,
):
    service, repo, _, _ = setup

    created = create(service)
    join(service, created)

    room_id = created["room"]["roomId"]

    original_replace = repo.replace_if_version
    first_attempt = True

    def conflicting_replace(room, expected, now_s):
        nonlocal first_attempt

        if first_attempt:
            first_attempt = False

            other = repo.get(room_id)
            other["members"]["guest-1"]["vibe"] = "cozy"
            other["version"] += 1

            assert original_replace(
                other,
                expected,
                now_s,
            )

            return False

        return original_replace(room, expected, now_s)

    monkeypatch.setattr(
        repo,
        "replace_if_version",
        conflicting_replace,
    )

    service.mutate_room(
        room_id,
        "host-1",
        action(
            "set_vibe",
            1,
            {"vibe": "playful"},
        ),
    )

    stored = repo.get(room_id)

    assert stored["members"]["host-1"]["vibe"] == "playful"
    assert stored["members"]["guest-1"]["vibe"] == "cozy"
