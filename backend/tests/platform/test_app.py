import json
from uuid import uuid4

import pytest

import app

from app import (
    build_service,
    create_handler,
)

from domain_port import DomainError

from local.fakes import (
    InMemoryRepository,
    StubDomain,
    make_event,
)


CLIENT_ID = "test-client"


@pytest.fixture
def api():

    repository = InMemoryRepository()
    domain = StubDomain()

    service = build_service(
        repository,
        domain,
        enabled=True,
    )

    handler = create_handler(
        service,
        expected_client_id=CLIENT_ID,
    )

    return handler, repository, domain, service


def decode(response):

    return json.loads(response["body"])


def create_room(handler):

    response = handler(
        make_event(
            "host",
            "POST /rooms",
            {
                "name": "Christmas Party",
                "displayName": "Santa",
            },
        )
    )

    assert response["statusCode"] == 201

    return decode(response)


def join_room(handler, room_id, token):

    response = handler(
        make_event(
            "guest",
            "POST /rooms/{roomId}/join",
            {
                "displayName": "Elf",
                "inviteToken": token,
            },
            room_id=room_id,
        )
    )

    assert response["statusCode"] == 200

    return decode(response)


def make_action(phase_id, action_type, data=None):

    return {
        "actionId": str(uuid4()),
        "phaseId": phase_id,
        "type": action_type,
        "data": data or {},
    }


def test_create_room(api):

    handler, repo, _, _ = api

    body = create_room(handler)

    assert body["ok"] is True
    assert body["room"]["phase"] == "LOBBY"
    assert body["room"]["version"] == 1
    assert len(body["inviteToken"]) == 43

    stored = repo.get(body["room"]["roomId"])

    assert stored["inviteHash"] != body["inviteToken"]
    assert "inviteHash" not in body["room"]


def test_join_room(api):

    handler, repo, _, _ = api

    created = create_room(handler)
    rid = created["room"]["roomId"]

    joined = join_room(
        handler,
        rid,
        created["inviteToken"],
    )

    assert joined["ok"] is True
    assert "inviteToken" not in joined
    assert len(repo.get(rid)["members"]) == 2


def test_get_room(api):

    handler, _, _, _ = api

    created = create_room(handler)

    response = handler(
        make_event(
            "host",
            "GET /rooms/{roomId}",
            room_id=created["room"]["roomId"],
        )
    )

    body = decode(response)

    assert response["statusCode"] == 200
    assert body["ok"] is True
    assert body["changed"] is True
    assert body["room"]["phase"] == "LOBBY"


def test_get_unchanged_room(api):

    handler, _, _, _ = api

    created = create_room(handler)

    response = handler(
        make_event(
            "host",
            "GET /rooms/{roomId}",
            room_id=created["room"]["roomId"],
            query={"sinceVersion": "1"},
        )
    )

    body = decode(response)

    assert response["statusCode"] == 200
    assert body["changed"] is False
    assert body["version"] == 1
    assert isinstance(body["serverNowMs"], int)
    assert "room" not in body


def test_set_vibe(api):

    handler, repo, _, _ = api

    created = create_room(handler)
    rid = created["room"]["roomId"]

    response = handler(
        make_event(
            "host",
            "POST /rooms/{roomId}/actions",
            make_action(
                1,
                "set_vibe",
                {"vibe": "cozy"},
            ),
            room_id=rid,
        )
    )

    assert response["statusCode"] == 200
    assert repo.get(rid)["members"]["host"]["vibe"] == "cozy"
    assert repo.get(rid)["version"] == 2


def test_start_party_with_generation(api):

    handler, repo, domain, _ = api

    created = create_room(handler)
    rid = created["room"]["roomId"]

    join_room(
        handler,
        rid,
        created["inviteToken"],
    )

    response = handler(
        make_event(
            "host",
            "POST /rooms/{roomId}/actions",
            make_action(
                1,
                "start",
                {"duration": "short"},
            ),
            room_id=rid,
        )
    )

    assert response["statusCode"] == 200
    assert decode(response)["room"]["phase"] == "WARMUP"
    assert repo.get(rid)["plan"]["source"] == "bedrock"
    assert domain.generate_calls == 1


def test_missing_authentication(api):

    handler, _, _, _ = api

    event = make_event(
        "host",
        "POST /rooms",
        {
            "name": "Christmas Party",
            "displayName": "Santa",
        },
    )

    event["requestContext"].pop("authorizer", None)

    response = handler(event)

    assert response["statusCode"] == 401
    assert decode(response)["ok"] is False


def test_wrong_cognito_client(api):

    handler, _, _, _ = api

    response = handler(
        make_event(
            "host",
            "POST /rooms",
            {
                "name": "Christmas Party",
                "displayName": "Santa",
            },
            client_id="wrong-client",
        )
    )

    assert response["statusCode"] == 401


def test_malformed_json(api):

    handler, _, _, _ = api

    event = make_event(
        "host",
        "POST /rooms",
        {},
    )

    event["body"] = "{invalid json"

    response = handler(event)

    assert response["statusCode"] == 400
    assert decode(response)["ok"] is False


def test_invalid_create_payload(api):

    handler, _, _, _ = api

    response = handler(
        make_event(
            "host",
            "POST /rooms",
            {
                "name": "",
                "displayName": "Santa",
            },
        )
    )

    assert response["statusCode"] == 400


def test_client_cannot_supply_actor(api):

    handler, _, _, _ = api

    response = handler(
        make_event(
            "host",
            "POST /rooms",
            {
                "name": "Christmas Party",
                "displayName": "Santa",
                "actorId": "another-user",
            },
        )
    )

    assert response["statusCode"] == 400


def test_outsider_cannot_read_room(api):

    handler, _, _, _ = api

    created = create_room(handler)

    response = handler(
        make_event(
            "outsider",
            "GET /rooms/{roomId}",
            room_id=created["room"]["roomId"],
        )
    )

    assert response["statusCode"] == 404
    assert decode(response)["error"]["code"] == "ROOM_NOT_FOUND"


def test_guest_cannot_start_party(api):

    handler, _, _, _ = api

    created = create_room(handler)
    rid = created["room"]["roomId"]

    join_room(
        handler,
        rid,
        created["inviteToken"],
    )

    response = handler(
        make_event(
            "guest",
            "POST /rooms/{roomId}/actions",
            make_action(
                1,
                "start",
                {"duration": "short"},
            ),
            room_id=rid,
        )
    )

    assert response["statusCode"] == 403


def test_stale_phase_rejected(api):

    handler, _, _, _ = api

    created = create_room(handler)

    response = handler(
        make_event(
            "host",
            "POST /rooms/{roomId}/actions",
            make_action(
                999,
                "set_vibe",
                {"vibe": "cozy"},
            ),
            room_id=created["room"]["roomId"],
        )
    )

    assert response["statusCode"] == 409
    assert decode(response)["error"]["code"] == "STALE_PHASE"


def test_invalid_room_uuid(api):

    handler, _, _, _ = api

    response = handler(
        make_event(
            "host",
            "GET /rooms/{roomId}",
            room_id="invalid-room-id",
        )
    )

    assert response["statusCode"] == 404


def test_unknown_route(api):

    handler, _, _, _ = api

    event = make_event(
        "host",
        "GET /rooms/{roomId}",
        room_id=str(uuid4()),
    )

    event["routeKey"] = "DELETE /unknown"

    response = handler(event)

    assert response["statusCode"] == 404
    assert decode(response)["error"]["code"] == "ROUTE_NOT_FOUND"


def test_security_headers_and_request_id(api):

    handler, _, _, _ = api

    event = make_event(
        "host",
        "POST /rooms",
        {
            "name": "Christmas Party",
            "displayName": "Santa",
        },
    )

    event["requestContext"]["requestId"] = "test-request-123"

    response = handler(event)
    headers = response["headers"]

    assert headers["Cache-Control"] == "no-store"
    assert headers["Content-Type"].startswith("application/json")
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Request-Id"] == "test-request-123"


def test_unexpected_error_is_sanitized(api, monkeypatch):

    handler, _, _, service = api

    def fail(*args, **kwargs):

        raise RuntimeError("PRIVATE_INTERNAL_INFORMATION")

    monkeypatch.setattr(
        service,
        "create_room",
        fail,
    )

    response = handler(
        make_event(
            "host",
            "POST /rooms",
            {
                "name": "Christmas Party",
                "displayName": "Santa",
            },
        )
    )

    body = decode(response)

    assert response["statusCode"] == 500
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "PRIVATE_INTERNAL_INFORMATION" not in response["body"]
    assert "requestId" in body


def test_service_unavailable_is_sanitized(api, monkeypatch):

    handler, _, _, service = api

    def fail(*args, **kwargs):

        raise DomainError(
            "UNAVAILABLE",
            "PRIVATE_PROVIDER_RESPONSE",
            503,
        )

    monkeypatch.setattr(
        service,
        "create_room",
        fail,
    )

    response = handler(
        make_event(
            "host",
            "POST /rooms",
            {
                "name": "Christmas Party",
                "displayName": "Santa",
            },
        )
    )

    assert response["statusCode"] == 503
    assert decode(response)["error"]["code"] == "UNAVAILABLE"
    assert "PRIVATE_PROVIDER_RESPONSE" not in response["body"]


def test_lambda_entrypoint(api, monkeypatch):

    _, _, _, service = api

    monkeypatch.setenv(
        "COGNITO_CLIENT_ID",
        CLIENT_ID,
    )

    monkeypatch.setattr(
        app,
        "get_production_service",
        lambda: service,
    )

    response = app.handler(
        make_event(
            "host",
            "POST /rooms",
            {
                "name": "Christmas Party",
                "displayName": "Santa",
            },
        ),
        None,
    )

    assert response["statusCode"] == 201
    assert decode(response)["ok"] is True
