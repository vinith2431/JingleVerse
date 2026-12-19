"""Independent party channels. Only public projections leave the server."""

from collections import Counter
import secrets
import time
from domain_port import DomainError

SOCIAL = ("spin", "santa", "fib", "caption", "likely")
PROMPTS = {
    "santa": [
        "What would the group put on Santa’s list?",
        "Which treat would vanish first?",
        "What should the elves pack for a snow day?",
    ],
    "likely": [
        "Who would wrap a present so well nobody could open it?",
        "Who would start a carol singalong on the bus?",
        "Who would build the tallest snowman?",
        "Who would bake enough cookies for the whole street?",
    ],
    "fib": ["Can you spot the holiday fib?"],
    "caption": ["What just happened outside this cabin?"],
    "spin": ["Join the circle and spin for a festive challenge."],
}
ITEMS = [
    ["An extra day off", "A surprise trip", "A mountain of books", "A new console"],
    ["Gingerbread", "Chocolate fudge", "Cinnamon rolls", "Apple pie"],
    ["A sledge", "Hot cocoa", "A camera", "A woolly hat"],
]
EMOJI = ["🎄", "🔥", "😂", "👏", "❤️", "❄️"]
AVATARS = ["🦊", "🐻", "🦌", "🐧", "🐰", "🐱", "🦉", "🐼"]
LENGTHS = {"short": 1, "standard": 2, "long": 4}


def ok(test, code="INVALID_INPUT", status=400):
    if not test:
        raise DomainError(code, code, status)


def allowed(value):
    ok(value, "FORBIDDEN", 403)


def fresh(value):
    ok(value, "CONFLICT", 409)


def text(d, k):
    t = d.get(k)
    ok(isinstance(t, str) and t.isprintable() and 0 < len(t.strip()) <= 100)
    return t.strip()


def reset(old=None):
    return dict(
        key=secrets.token_hex(6),
        stage="waiting",
        players=[],
        answers={},
        votes={},
        choices=[],
        round=(old or {}).get("round", -1) + 1,
        summary="",
    )


def ensure(r):
    r.setdefault("teams", False)
    r.setdefault("rounds", 0)
    r.setdefault("reactions", [])
    r.setdefault("social", {})
    for g in SOCIAL:
        if g not in r["social"]:
            r["social"][g] = reset()
        r["closed"].setdefault(g, False)
    for i, m in enumerate(r["people"].values()):
        m.setdefault("avatar", AVATARS[i % len(AVATARS)])
        m.setdefault("seen", 0)
        m.setdefault("streak", 0)
        m.setdefault("best", 0)
        m.setdefault("played", 0)
        m.setdefault("shareName", False)
        if "run" not in m:
            m.update(run=[], number=0, result=None)
    for item in r["tree"].values():
        item.setdefault("likes", [])
        item.setdefault("share", False)


def depart(r, uid):
    for game, a in r["social"].items():
        if uid in a["players"]:
            if a["stage"] == "waiting":
                a["players"].remove(uid)
            elif a["stage"] != "reveal":
                a.update(reset(a))
                a["summary"] = "A player left. Join again to start a fresh round."
    for o in r["tree"].values():
        if uid in o["likes"]:
            o["likes"].remove(uid)
    if r["teams"]:
        r["teams"] = False


def public_game(a, g, uid):
    stage = a["stage"]
    rev = stage == "reveal"
    options = [
        dict(
            label=o["label"],
            mine=o.get("owner") == uid and g in ("likely", "caption"),
            count=list(a["votes"].values()).count(i) if rev else None,
            author=o.get("author") if rev else None,
        )
        for i, o in enumerate(a["choices"])
    ]
    return dict(
        key=a["key"],
        stage=stage,
        players=a["players"],
        summary=a["summary"],
        round=a["round"] + 1,
        prompt=a.get("prompt", PROMPTS[g][a["round"] % len(PROMPTS[g])]),
        choices=options,
        submitted=uid in a["answers"],
        submissions=len(a["answers"]),
        vote=a["votes"].get(uid),
        votes=len(a["votes"]),
        target=a.get("target"),
        started=a.get("started", 0),
    )


def public(r, uid, qs):
    m = r["people"][uid]
    n = m["number"]
    run = m["run"]
    active = n < len(run) and m.get("start") is not None
    q = qs[run[n]] if active else None
    now = int(time.time() * 1000)
    return dict(
        server=now,
        quiz={k: q[k] for k in ("prompt", "options")} if q else None,
        total=len(run),
        number=n,
        streak=m["streak"],
        best=m["best"],
        end=m["start"] + 25000 if active else None,
        runId=m.get("runId"),
        rounds=r["rounds"],
        teams=r["teams"],
        reactions=[x for x in r["reactions"] if now - x["at"] < 9500],
        social={g: public_game(a, g, uid) for g, a in r["social"].items()},
        tree={
            k: dict(
                name=o["name"],
                color=o["color"],
                text=o["text"],
                share=o["share"],
                hearts=len(o["likes"]),
                liked=uid in o["likes"],
            )
            for k, o in r["tree"].items()
        },
    )


def quiz(r, m, d, qs, ms):
    op = d.get("op")
    if op == "start":
        fresh(not m["run"] or m["number"] == len(m["run"]))
        length = d.get("duration")
        ok(length in tuple(LENGTHS))
        picks = secrets.SystemRandom().sample(range(len(qs)), LENGTHS[length])
        m.update(run=picks, number=0, start=ms, runId=secrets.token_hex(6), result=None)
        return
    n = m["number"]
    run = m["run"]
    fresh(n < len(run) and d.get("number") == n and m.get("runId") == d.get("runId"))
    if op == "next":
        fresh(m.get("start") is None)
        m["start"] = ms
        return
    fresh(m.get("start") is not None)
    elapsed = max(0, ms - m["start"])
    q = qs[run[n]]
    i = d.get("index")
    ok(
        type(i) is int
        and (0 <= i < len(q["options"]) or (i == -1 and elapsed >= 25000))
    )
    correct = elapsed < 25000 and i == q["correctIndex"]
    speed = max(0, 50 - elapsed // 500) if correct else 0
    m["streak"] = m["streak"] + 1 if correct else 0
    m["best"] = max(m["best"], m["streak"])
    bonus = n == len(run) - 1 and len(run) > 1
    base = 200 if bonus else 100
    pts = (base * (2 if m["streak"] >= 3 else 1) + speed) if correct else 0
    if correct:
        m["quick"] = min(elapsed, m.get("quick", 25000))
    m["score"] += pts
    m["number"] += 1
    m["start"] = None
    m["played"] += 1
    if m["number"] == len(run):
        r["rounds"] += 1
    m["result"] = dict(
        correct=correct,
        expired=elapsed >= 25000,
        points=pts,
        speed=speed,
        answer=q["options"][q["correctIndex"]],
        why=q["explanation"],
    )


def finish(r, g, a):
    a["stage"] = "reveal"
    r["rounds"] += 1
    votes = a["votes"]
    counts = Counter(votes.values())
    winners = [k for k, n in counts.items() if n == max(counts.values())]
    for u in a["players"]:
        r["people"][u]["played"] += 1
    if g == "fib":
        for u, i in votes.items():
            if i == a["fib"]:
                r["people"][u]["score"] += 100
        a["summary"] = (
            "The fib was “"
            + a["choices"][a["fib"]]["label"]
            + "”. Correct guesses earn 100 points."
        )
    elif g in ("likely", "caption", "santa"):
        labels = [a["choices"][i]["label"] for i in winners]
        a["summary"] = ("Tie · " if len(labels) > 1 else "Top pick · ") + " / ".join(
            labels
        )
        if g == "santa":
            if len(winners) == 1:
                for u, i in votes.items():
                    if i in winners:
                        r["people"][u]["score"] += 100
                a["summary"] += " · 100 points for matching the group!"
            else:
                a["summary"] += " · No points on a tie."
        if g == "caption":
            for i in winners:
                r["people"][a["choices"][i]["owner"]]["score"] += 100


def social(r, g, d, uid, service, now):
    a = r["social"][g]
    players = a["players"]
    op = d.get("op")
    stage = a["stage"]
    fresh(d.get("key") == a["key"])
    host = r["hostId"] == uid
    if op == "reset":
        allowed(host or stage == "reveal" or (players and uid == players[0]))
        r["social"][g] = reset(a)
        return
    if stage == "waiting" and op == "join":
        if uid not in players:
            players.append(uid)
        return
    allowed(uid in players)
    if stage == "waiting" and op == "exit":
        players.remove(uid)
        return
    if op == "start":
        fresh(stage == "waiting" and len(players) >= 2)
        allowed(host or players[0] == uid)
        a.update(started=now, stage="vote")
        if g == "spin":
            a.update(
                stage="challenge",
                target=secrets.choice(players),
                prompt=secrets.choice(service.domain.catalog["spinPrompts"])["prompt"],
            )
        elif g == "fib":
            a.update(stage="write", target=players[a["round"] % len(players)])
        elif g == "caption":
            a["stage"] = "write"
        elif g == "likely":
            a["choices"] = [
                dict(label=r["people"][u]["name"], owner=u) for u in players
            ]
        else:
            a["choices"] = [dict(label=x) for x in ITEMS[a["round"] % len(ITEMS)]]
        return
    if stage == "challenge" and op in ("pass", "done"):
        allowed(uid == a["target"])
        a["summary"] = "Challenge complete!" if op == "done" else "Passed. No pressure!"
        finish(r, g, a)
        return
    if stage == "write" and op == "write":
        fresh(uid not in a["answers"])
        if g == "fib":
            allowed(uid == a["target"])
            values = [text(d, k) for k in ("first", "second", "fib")]
            ok(len(set(x.casefold() for x in values)) == 3)
            order = secrets.SystemRandom().sample(range(3), 3)
            a.update(
                fib=order.index(2),
                choices=[dict(label=values[i]) for i in order],
                stage="vote",
            )
        else:
            a["answers"][uid] = text(d, "caption")
            if len(a["answers"]) == len(players):
                a["choices"] = [
                    dict(label=v, owner=u, author=r["people"][u]["name"])
                    for u, v in a["answers"].items()
                ]
                secrets.SystemRandom().shuffle(a["choices"])
                a["stage"] = "vote"
        return
    if stage == "vote" and op == "vote":
        fresh(uid not in a["votes"])
        i = d.get("index")
        ok(type(i) is int and 0 <= i < len(a["choices"]))
        allowed(a.get("target") != uid and a["choices"][i].get("owner") != uid)
        a["votes"][uid] = i
        if len(a["votes"]) == len(players) - int(g == "fib"):
            finish(r, g, a)
        return
    fresh(False)


def action(r, uid, d, service, now, qs):
    kind = d["type"]
    m = r["people"][uid]
    ms = int(time.time() * 1000)
    if kind == "heartbeat":
        return True
    if kind == "react":
        ok(d.get("emoji") in EMOJI)
        ok(ms - m.get("reactAt", 0) > 700, "RATE_LIMITED", 429)
        m["reactAt"] = ms
        r["reactions"] = (
            r["reactions"] + [dict(at=ms, emoji=d["emoji"], id=secrets.token_hex(5))]
        )[-16:]
    elif kind == "avatar":
        ok(d.get("avatar") in AVATARS)
        m["avatar"] = d["avatar"]
    elif kind == "consent":
        ok(type(d.get("shareName")) is bool)
        m["shareName"] = d["shareName"]
    elif kind == "teams":
        allowed(uid == r["hostId"])
        if r["teams"]:
            r["teams"] = False
        else:
            ids = sorted(r["people"])
            ok(4 <= len(ids) <= 6)
            r["teams"] = {u: ("Elves", "Reindeer")[i % 2] for i, u in enumerate(ids)}
    elif kind == "like":
        allowed(not r["closed"]["tree"])
        target = d.get("id")
        ok(isinstance(target, str) and target in r["tree"] and target != uid)
        likes = r["tree"][target]["likes"]
        if uid in likes:
            likes.remove(uid)
        else:
            likes.append(uid)
    elif kind in SOCIAL or kind == "trivia":
        ok(not r["closed"][kind], "CHANNEL_CLOSED", 409)
        if kind == "trivia":
            quiz(r, m, d, qs, ms)
        else:
            social(r, kind, d, uid, service, now)
    else:
        return False
    return True
