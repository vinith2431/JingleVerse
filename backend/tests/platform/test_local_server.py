import json
import threading

from http.client import HTTPConnection
from uuid import uuid4

import pytest

from local.server import create_server


@pytest.fixture
def api():

    server = create_server(port=0)

    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )

    thread.start()

    def request(
        method,
        path,
        user="user-001",
        data=None,
        raw=None,
        origin=None,
        content_type="application/json",
    ):

        connection = HTTPConnection(
            "127.0.0.1",
            server.server_port,
            timeout=5,
        )

        headers = {
            "Content-Type": content_type,
        }

        if user is not None:
            headers["X-Demo-User"] = user

        if origin:
            headers["Origin"] = origin

        body = raw

        if data is not None:
            body = json.dumps(data)

        try:
            connection.request(
                method,
                path,
                body=body,
                headers=headers,
            )

            response = connection.getresponse()
            payload = response.read()

            return (
                response.status,
                json.loads(payload) if payload else {},
                response.headers,
            )

        finally:
            connection.close()

    try:
        yield request

    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def create_room(api):

    status, result, headers = api(
        "POST",
        "/rooms",
        data={
            "name": "Christmas Party",
            "displayName": "Vinith",
        },
    )

    assert status == 201, result
    assert result["ok"] is True
    assert result["inviteToken"]

    return result


def test_health(api):

    status, result, _ = api(
        "GET",
        "/health",
        user=None,
    )

    assert status == 200
    assert result["ok"] is True
    assert result["environment"] == "local"
    assert result["bedrock"] is False


def test_create_room(api):

    result = create_room(api)

    assert result["room"]["roomId"]


def test_join_room(api):

    created = create_room(api)

    room_id = created["room"]["roomId"]

    status, result, _ = api(
        "POST",
        f"/rooms/{room_id}/join",
        user="user-002",
        data={
            "displayName": "Snowman",
            "inviteToken": created["inviteToken"],
        },
    )

    assert status == 200, result
    assert result["ok"] is True
    assert "inviteToken" not in result


def test_read_room(api):

    created = create_room(api)

    room_id = created["room"]["roomId"]

    status, result, _ = api(
        "GET",
        f"/rooms/{room_id}",
    )

    assert status == 200
    assert result["changed"] is True
    assert result["room"]["roomId"] == room_id


def test_unchanged_polling(api):

    created = create_room(api)

    room_id = created["room"]["roomId"]
    version = created["room"]["version"]

    status, result, _ = api(
        "GET",
        f"/rooms/{room_id}?sinceVersion={version}",
    )

    assert status == 200
    assert result["changed"] is False
    assert result["version"] == version
    assert "room" not in result


def test_set_vibe(api):

    created = create_room(api)

    room = created["room"]

    status, result, _ = api(
        "POST",
        f"/rooms/{room['roomId']}/actions",
        data={
            "actionId": str(uuid4()),
            "phaseId": room["phaseId"],
            "type": "set_vibe",
            "data": {
                "vibe": "cozy",
            },
        },
    )

    assert status == 200, result
    assert result["ok"] is True


def test_missing_identity(api):

    status, result, _ = api(
        "POST",
        "/rooms",
        user=None,
        data={},
    )

    assert status == 401
    assert result["error"]["code"] == "UNAUTHENTICATED"


def test_unknown_identity(api):

    status, result, _ = api(
        "POST",
        "/rooms",
        user="unknown-user",
        data={},
    )

    assert status == 401


def test_non_member_cannot_read_room(api):

    created = create_room(api)

    room_id = created["room"]["roomId"]

    status, result, _ = api(
        "GET",
        f"/rooms/{room_id}",
        user="user-003",
    )

    assert status == 404
    assert result["ok"] is False


def test_invalid_json(api):

    status, result, _ = api(
        "POST",
        "/rooms",
        raw="{invalid",
    )

    assert status == 400
    assert result["ok"] is False


def test_invalid_body(api):

    status, result, _ = api(
        "POST",
        "/rooms",
        data={},
    )

    assert status == 400


def test_unknown_route(api):

    status, result, _ = api(
        "GET",
        "/unknown",
    )

    assert status == 404
    assert result["error"]["code"] == "ROUTE_NOT_FOUND"


def test_oversized_body(api):

    status, result, _ = api(
        "POST",
        "/rooms",
        raw="x" * 9000,
    )

    assert status == 413


def test_invalid_content_type(api):

    status, result, _ = api(
        "POST",
        "/rooms",
        raw="hello",
        content_type="text/plain",
    )

    assert status == 415


def test_allowed_cors(api):

    status, _, headers = api(
        "OPTIONS",
        "/rooms",
        origin="http://localhost:5173",
    )

    assert status == 204

    assert (
        headers["Access-Control-Allow-Origin"]
        == "http://localhost:5173"
    )


def test_disallowed_cors(api):

    status, _, headers = api(
        "OPTIONS",
        "/rooms",
        origin="https://example.com",
    )

    assert status == 403
    assert "Access-Control-Allow-Origin" not in headers


def test_security_headers(api):

    status, _, headers = api(
        "GET",
        "/health",
    )

    assert status == 200
    assert headers["Cache-Control"] == "no-store"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Request-Id"]


def test_real_game_through_http_with_no_write_at_deadlines(api, monkeypatch):
    import time
    from domain.engine import QUIZ_REVEAL_MIN_MS

    now = [1_800_000_000_000]
    monkeypatch.setattr(time, "time_ns", lambda: now[0] * 1_000_000)
    created = create_room(api)
    path = "/rooms/" + created["room"]["roomId"]
    guest = "user-002"
    status, joined, _ = api("POST", path + "/join", user=guest, data={
        "displayName": "Snowman", "inviteToken": created["inviteToken"]
    })
    assert status == 200, joined

    def action(view, kind, data=None, user="user-001"):
        status, payload, _ = api("POST", path + "/actions", user=user, data={
            "actionId": str(uuid4()), "phaseId": view["phaseId"],
            "type": kind, "data": data or {}
        })
        assert status == 200, payload
        return payload["room"]

    def poll(view, user="user-001"):
        status, payload, _ = api("GET", path + "?sinceVersion=" + str(view["version"]), user=user)
        assert status == 200 and payload["changed"], payload
        assert payload["room"]["version"] == view["version"]
        return payload["room"]

    warm = action(joined["room"], "start", {"duration": "short"})
    assert warm["phase"] == "WARMUP" and warm["plan"]["source"] == "fallback"
    now[0] = warm["phaseEndsAtMs"] - 1
    assert poll(warm)["canRespond"]
    now[0] += 1
    expired = poll(warm, guest)
    assert expired["canAdvance"] and not expired["canRespond"]
    quiz = action(expired, "advance", user=guest)
    assert quiz["phase"] == "QUIZ_QUESTION" and "correctIndex" not in quiz["current"]
    action(quiz, "respond", {"optionIndex": 0})
    action(quiz, "respond", {"optionIndex": 1}, guest)
    reveal = action(quiz, "advance")
    assert reveal["phase"] == "QUIZ_REVEAL" and not reveal["canAdvance"]
    now[0] += QUIZ_REVEAL_MIN_MS
    assert poll(reveal)["canAdvance"] and not poll(reveal, guest)["canAdvance"]
    tree = action(reveal, "advance")
    assert tree["phase"] == "ORNAMENTS" and tree["canAddOrnament"]
    tree = action(tree, "add_ornament", {"color": "gold", "shareText": False})
    now[0] = tree["phaseEndsAtMs"]
    assert not poll(tree, guest)["canAddOrnament"]
    done = action(tree, "advance")
    assert done["phase"] == "COMPLETE" and len(done["ornaments"]) == 1
    assert api("GET", path + "?sinceVersion=" + str(done["version"]))[1]["changed"] is False
