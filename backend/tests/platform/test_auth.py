import pytest

from auth import (
    actor_from_claims,
    require_member,
    require_host,
)

from domain_port import DomainError


def make_event(**overrides):
    claims = {
        "sub": "user-123",
        "client_id": "test-client",
        "token_use": "access",
    }

    claims.update(overrides)

    return {
        "requestContext": {
            "authorizer": {
                "jwt": {
                    "claims": claims,
                }
            }
        }
    }


@pytest.fixture
def room():
    return {
        "roomId": "room-123",
        "hostId": "host-1",
        "members": {
            "host-1": {
                "displayName": "Host",
            },
            "guest-1": {
                "displayName": "Guest",
            },
        },
    }


def test_valid_identity():
    actor = actor_from_claims(
        make_event(),
        "test-client",
    )

    assert actor == "user-123"


@pytest.mark.parametrize(
    "claims",
    [
        {"client_id": "wrong-client"},
        {"token_use": "id"},
        {"token_use": None},
        {"sub": ""},
        {"sub": None},
    ],
)
def test_invalid_claims(claims):
    with pytest.raises(DomainError) as exc:
        actor_from_claims(
            make_event(**claims),
            "test-client",
        )

    assert exc.value.status == 401


def test_missing_authorizer():
    with pytest.raises(DomainError) as exc:
        actor_from_claims(
            {},
            "test-client",
        )

    assert exc.value.status == 401


def test_missing_configuration(monkeypatch):
    monkeypatch.delenv(
        "COGNITO_CLIENT_ID",
        raising=False,
    )

    with pytest.raises(DomainError) as exc:
        actor_from_claims(make_event())

    assert exc.value.status == 503


def test_environment_configuration(monkeypatch):
    monkeypatch.setenv(
        "COGNITO_CLIENT_ID",
        "test-client",
    )

    assert actor_from_claims(make_event()) == "user-123"


def test_valid_member(room):
    require_member(room, "guest-1")


def test_outsider_rejected(room):
    with pytest.raises(DomainError) as exc:
        require_member(room, "outsider")

    assert exc.value.status == 404


def test_valid_host(room):
    require_host(room, "host-1")


def test_guest_cannot_act_as_host(room):
    with pytest.raises(DomainError) as exc:
        require_host(room, "guest-1")

    assert exc.value.status == 403


def test_outsider_cannot_act_as_host(room):
    with pytest.raises(DomainError) as exc:
        require_host(room, "outsider")

    assert exc.value.status == 404
