import json
import boto3
import pytest
from moto import mock_aws
from repository import DynamoRepository
from domain.adapter import build_domain
from app import build_service, dispatch
from domain_port import DomainError


@pytest.fixture
def hub():
    with mock_aws():
        table = boto3.resource("dynamodb", region_name="ap-southeast-2").create_table(
            TableName="ChannelRooms",
            KeySchema=[dict(AttributeName="roomId", KeyType="HASH")],
            AttributeDefinitions=[dict(AttributeName="roomId", AttributeType="S")],
            BillingMode="PAY_PER_REQUEST",
        )
        svc = build_service(DynamoRepository(table), build_domain())
        code = dispatch(
            "POST /rooms",
            "a",
            {"body": json.dumps(dict(mode="hub", name="Club", displayName="Ash"))},
            svc,
        )[1]["room"]["roomId"]

        def send(uid, operation="read", **kw):
            route = {
                "read": "GET /rooms/{roomId}",
                "join": "POST /rooms/{roomId}/join",
            }.get(operation, "POST /rooms/{roomId}/actions")
            return dispatch(
                route,
                uid,
                dict(
                    pathParameters={"roomId": code},
                    body=json.dumps(dict(type=operation, **kw)),
                ),
                svc,
            )[1]["room"]

        send("b", "join", displayName="Berry")
        yield send


def test_independent(hub):
    started = hub("b", "trivia", op="start", duration="standard")
    assert "correctIndex" not in started["quiz"]
    hub("b", "trivia", index=1, number=0, runId=started["runId"])
    hub("a", "tree", text="Happy holidays", index=1)
    assert hub("b")["tree"]["a"]["text"] == "Happy holidays"
    assert hub("a")["number"] == 0 and hub("b")["number"] == 1
    with pytest.raises(DomainError):
        hub("b", "trivia", index=0, number=0)
    assert hub("c", "join", displayName="Cedar")["number"] == 0


def test_moderation(hub):
    with pytest.raises(DomainError):
        hub("b", "kick", id="a")
    hub("a", "lock", locked=True)
    with pytest.raises(DomainError):
        hub("c", "join", displayName="Cedar")
    hub("a", "toggle", game="trivia", closed=True)
    with pytest.raises(DomainError):
        hub("b", "trivia", number=0, index=1)
    assert hub("b", "poll", index=0)["votes"] == [1, 0, 0]
    hub("a", "transfer", id="b")
    hub("b", "kick", id="a")
    with pytest.raises(DomainError):
        hub("a")
    hub("b", "lock", locked=False)
    with pytest.raises(DomainError):
        hub("a", "join", displayName="Ash")


def test_board(hub):
    hub("a", "board", index=0, turn=0)
    with pytest.raises(DomainError):
        hub("a", "board", index=1, turn=1)
    for turn, (uid, idx) in enumerate([("b", 3), ("a", 1), ("b", 4), ("a", 2)], 1):
        hub(uid, "board", index=idx, turn=turn)
    assert hub("b")["board"]["outcome"] == "X"


def test_caption(hub):
    a = hub("a")["social"]["caption"]

    def send(u, op, **d):
        return hub(u, "caption", op=op, key=a["key"], **d)["social"]["caption"]

    send("a", "join")
    send("b", "join")
    send("a", "start")
    send("a", "write", caption="One")
    v = send("b", "write", caption="Two")
    assert all(x["author"] is None for x in v["choices"])
    i = next(i for i, x in enumerate(v["choices"]) if x["mine"])
    with pytest.raises(DomainError):
        send("b", "vote", index=i)
    send("a", "vote", index=i)
    assert send("b", "vote", index=1 - i)["stage"] == "reveal"
    assert hub("a")["rounds"] == 1
    send("a", "reset")
    with pytest.raises(DomainError):
        send("a", "join")


def test_fib(hub):
    a = hub("a")["social"]["fib"]

    def send(u, op, **d):
        return hub(u, "fib", op=op, key=a["key"], **d)["social"]["fib"]

    send("a", "join")
    send("b", "join")
    send("a", "start")
    v = send("a", "write", first="One", second="Two", fib="Three")
    assert "fib" not in v
    i = next(i for i, x in enumerate(v["choices"]) if x["label"] == "Three")
    with pytest.raises(DomainError):
        send("a", "vote", index=i)
    assert send("b", "vote", index=i)["stage"] == "reveal"
    assert next(m for m in hub("b")["members"] if m["id"] == "b")["score"] == 100


@pytest.mark.parametrize("g", ["likely", "santa", "spin"])
def test_vote(hub, g):
    a = hub("a")["social"][g]

    def send(u, op, **d):
        return hub(u, g, op=op, key=a["key"], **d)["social"][g]

    send("a", "join")
    send("b", "join")
    v = send("a", "start")
    if g == "spin":
        with pytest.raises(DomainError):
            send("a" if v["target"] == "b" else "b", "done")
        assert send(v["target"], "pass")["stage"] == "reveal"
    else:
        if g == "likely":
            with pytest.raises(DomainError):
                send("a", "vote", index=0)
        send("a", "vote", index=1)
        assert send("b", "vote", index=1 if g == "santa" else 0)["stage"] == "reveal"
        assert sum(m["score"] for m in hub("a")["members"]) == (
            200 if g == "santa" else 0
        )


def test_sharing(hub):
    assert not any(m["shareName"] for m in hub("b")["members"])
    assert hub("a", "tree", index=0, text="Joy")["tree"]["a"]["share"] is False
    assert hub("b", "like", id="a")["tree"]["a"]["hearts"] == 1
    assert hub("b", "react", emoji="🔥")["reactions"][-1]["emoji"] == "🔥"
    hub("a", "consent", shareName=True)
    assert next(m for m in hub("b")["members"] if m["id"] == "a")["shareName"]
    with pytest.raises(DomainError):
        hub("b", "teams")
    hub("c", "join", displayName="Cat")
    hub("d", "join", displayName="Don")
    assert sorted(hub("a", "teams")["teams"].values()) == [
        "Elves",
        "Elves",
        "Reindeer",
        "Reindeer",
    ]


def test_timed_quiz():
    from festival import quiz

    r = {"rounds": 0}
    m = {"streak": 0, "score": 0, "best": 0, "number": 0, "run": [], "played": 0}
    qs = [dict(correctIndex=0, options=["A", "B"], explanation="test")] * 4
    quiz(r, m, dict(op="start", duration="long"), qs, 1000)
    for i in range(4):
        d = dict(number=i, runId=m["runId"], index=0)
        if i:
            quiz(r, m, dict(d, op="next"), qs, 1000)
        quiz(r, m, d, qs, 2000)
        assert m["result"]["points"] == [148, 148, 248, 448][i]
    assert m["best"] == 4 and r["rounds"] == 1
    quiz(r, m, dict(op="start", duration="short"), qs, 3000)
    quiz(r, m, dict(number=0, runId=m["runId"], index=0), qs, 30000)
    assert m["result"]["expired"] and not m["streak"]


def test_groq_greeting(hub, monkeypatch):
    from domain import groq_provider

    monkeypatch.setenv("GROQ_PARAMETER", "mock")

    def fake(request, *, greeting):
        assert greeting
        return dict(
            warmupId="festive_traditions_poll",
            quizPackId="winter_easy",
            questionCount=1,
            ornamentPromptId="wish_for_friends",
            tone="cozy",
            greeting="Warm wishes!",
        )

    monkeypatch.setattr(groq_provider, "invoke_plan", fake)
    assert hub("a", "suggest")["plan"]["greeting"] == "Warm wishes!"
    assert hub("b")["plan"]["source"] == "groq"
