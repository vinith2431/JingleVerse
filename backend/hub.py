"""Code-based rooms. A member's navigation never moves other members."""

import os
import festival
import club
import re
import secrets
import time
from domain_port import DomainError
from schemas import parse_body

ABC = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
GAMES = ("trivia", "board", "poll", "tree") + festival.SOCIAL + club.PAGES
TILES = ("cozy", "playful", "competitive")
LINES = [
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
]


def require(test, code="INVALID_INPUT", status=400):
    if not test:
        raise DomainError(code, code, status)


def string(data, key, limit, empty=False):
    value = data.get(key)
    require(isinstance(value, str) and len(value) <= limit and (empty or value.strip()))
    require(value.isprintable())
    return value.strip()


def index(data, size):
    value = data.get("index")
    require(type(value) is int and 0 <= value < size)
    return value


def player(data):
    return dict(
        seen=int(time.time()),
        name=string(data, "displayName", 24),
        score=0,
        number=0,
        location="lounge",
        vibe="",
        result=None,
    )


def board(turn=0):
    return dict(players=[], cells=[""] * 9, outcome="", turn=turn)


def view(room, actor, questions):
    me = room["people"][actor]
    festival.ensure(room)
    public = {
        k: room[k]
        for k in (
            "roomId",
            "version",
            "name",
            "hostId",
            "locked",
            "closed",
            "announcement",
            "messages",
            "board",
            "tree",
            "plan",
            "expiresAt",
        )
    }
    public.update(
        selfId=actor,
        **club.public(room, actor),
        **festival.public(room, actor, questions),
        result=me["result"],
        myVote=room["votes"].get(actor),
        votes=[list(room["votes"].values()).count(i) for i in range(3)],
        members=[
            dict(
                id=uid,
                online=time.time() - m["seen"] < 50,
                quick=m.get("quick"),
                **{
                    k: m[k]
                    for k in (
                        "name",
                        "location",
                        "score",
                        "vibe",
                        "avatar",
                        "played",
                        "best",
                        "shareName",
                    )
                },
            )
            for uid, m in room["people"].items()
        ],
    )
    return public


def remove(room, uid):
    if uid in room["board"]["players"]:
        room["board"] = board(room["board"]["turn"] + 1)
    room["votes"].pop(uid, None)
    room["tree"].pop(uid, None)
    club.depart(room, uid)
    festival.depart(room, uid)
    del room["people"][uid]


def mutate(r, uid, d, questions, service, now, cache):
    kind = string(d, "type", 20)
    me = r["people"][uid]
    if club.action(r, uid, d, now, cache, service.repository):
        return
    if festival.action(r, uid, d, service, now, questions):
        return
    if kind in (
        "lock",
        "toggle",
        "announce",
        "kick",
        "clear",
        "reset",
        "suggest",
        "transfer",
    ):
        require(uid == r["hostId"], "FORBIDDEN", 403)
        if kind == "lock":
            require(type(d.get("locked")) is bool)
            r["locked"] = d["locked"]
        elif kind == "toggle":
            game = string(d, "game", 12)
            require(game in GAMES and type(d.get("closed")) is bool)
            r["closed"][game] = d["closed"]
        elif kind == "announce":
            r["announcement"] = string(d, "text", 180, True)
            if r["announcement"]:
                r["bulletins"] = (
                    r.get("bulletins", []) + [dict(at=now, text=r["announcement"])]
                )[-5:]
            else:
                r["bulletins"] = []
        elif kind in ("kick", "transfer"):
            other = string(d, "id", 128)
            require(other in r["people"] and other != uid)
            if kind == "transfer":
                r["hostId"] = other
            else:
                require(len(r["blocked"]) < 100)
                r["blocked"].append(other)
                remove(r, other)
        elif kind == "clear":
            r["messages"] = []
        elif kind == "reset":
            r["board"] = board(r["board"]["turn"] + 1)
        elif kind == "suggest":
            require(now - r.get("suggested", 0) >= 60, "RATE_LIMITED", 429)
            if not cache:
                counts = {
                    v: sum(m["vibe"] == v for m in r["people"].values()) for v in TILES
                }
                source = "catalog"
                plan = service.domain.deterministic_plan(counts, "standard")
                if os.getenv("GROQ_PARAMETER"):
                    try:
                        from domain import groq_provider
                        from domain.planner import validate_plan

                        catalog = service.domain.catalog
                        request = groq_provider.build_request(
                            counts, "standard", catalog
                        )
                        raw = groq_provider.invoke_plan(request, greeting=True)
                        greeting = raw.pop("greeting", None)
                        plan = validate_plan(raw, catalog, "standard")
                        if (
                            isinstance(greeting, str)
                            and 0 < len(greeting.strip()) <= 140
                            and greeting.isprintable()
                        ):
                            cache["greeting"] = greeting
                        source = "groq"
                    except Exception:
                        pass
                catalog = service.domain.catalog
                prompt = next(
                    x["prompt"]
                    for x in catalog["warmups"]
                    if x["id"] == plan["warmupId"]
                )
                cache.update(source=source, prompt=prompt, tone=plan["tone"])
            r["plan"] = cache
            r["suggested"] = now
        return
    if kind == "move":
        place = string(d, "location", 12)
        require(place in (*GAMES, "recap", "lounge", "scores", "manage"))
        require(place != "manage" or uid == r["hostId"], "FORBIDDEN", 403)
        me["location"] = place
    elif kind == "chat":
        r["messages"] = (
            r["messages"]
            + [dict(name=me["name"], id=uid, at=now, text=string(d, "text", 300))]
        )[-50:]
    elif kind == "vibe":
        require(d.get("vibe") in TILES)
        me["vibe"] = d["vibe"]
    elif kind == "leave":
        require(uid != r["hostId"], "FORBIDDEN", 403)
        remove(r, uid)
    else:
        require(kind in GAMES)
        require(kind not in club.PAGES)
        require(not r["closed"][kind], "CHANNEL_CLOSED", 409)
        if kind == "poll":
            r["votes"][uid] = index(d, 3)
        elif kind == "tree":
            r["tree"][uid] = dict(
                share=d.get("share") is True,
                likes=[],
                name=me["name"],
                color=index(d, 5),
                text=string(d, "text", 90),
            )
        elif kind == "board":
            b = r["board"]
            require(d.get("turn") == b["turn"], "CONFLICT", 409)
            if d.get("restart") is True:
                require(b["outcome"] and uid in b["players"], "FORBIDDEN", 403)
                r["board"] = board(b["turn"] + 1)
                return
            i = index(d, 9)
            require(not b["outcome"] and not b["cells"][i])
            if uid not in b["players"] and len(b["players"]) < 2:
                b["players"].append(uid)
            seat = sum(bool(x) for x in b["cells"]) % 2
            require(
                seat < len(b["players"]) and b["players"][seat] == uid, "FORBIDDEN", 403
            )
            mark = "XO"[seat]
            b["cells"][i] = mark
            b["turn"] += 1
            if any(all(b["cells"][j] == mark for j in line) for line in LINES):
                b["outcome"] = mark
            elif all(b["cells"]):
                b["outcome"] = "draw"
            if b["outcome"]:
                r["rounds"] += 1
                for u in b["players"]:
                    r["people"][u]["played"] += 1


def dispatch(route, uid, event, service, code, data):
    repo = service.repository
    questions = [
        q for pack in service.domain.catalog["quizPacks"] for q in pack["questions"]
    ]
    now = int(time.time())
    if route == "POST /rooms":
        for _ in range(6):
            code = "H-" + "".join(secrets.choice(ABC) for _ in range(8))
            r = dict(
                roomId=code,
                version=1,
                expiresAt=now + 86400,
                name=string(data, "name", 48),
                hostId=uid,
                people={uid: player(data)},
                blocked=[],
                locked=False,
                closed={g: False for g in GAMES},
                messages=[],
                votes={},
                tree={},
                announcement="",
                board=board(),
                plan=None,
            )
            festival.ensure(r)
            if repo.create(r):
                return 201, dict(ok=True, room=view(r, uid, questions))
        raise DomainError("CONFLICT", "Retry", 409)
    require(re.fullmatch("H-[" + ABC + "]{8}", code))
    d = {} if route.startswith("GET") else parse_body(event)
    cache = {}
    for _ in range(8):
        r = repo.get(code)
        require(
            r and r["expiresAt"] > now and uid not in r["blocked"],
            "ROOM_NOT_FOUND",
            404,
        )
        festival.ensure(r)
        if route.endswith("/join"):
            if uid in r["people"]:
                return 200, dict(ok=True, room=view(r, uid, questions))
            require(not r["locked"], "HUB_LOCKED", 403)
            require(len(r["people"]) < 24, "ROOM_FULL", 409)
            m = player(d)
            require(
                all(
                    p["name"].casefold() != m["name"].casefold()
                    for p in r["people"].values()
                ),
                "NAME_TAKEN",
                409,
            )
            r["people"][uid] = m
            r["teams"] = False
        else:
            require(uid in r["people"], "ROOM_NOT_FOUND", 404)
            if route.startswith("GET"):
                return 200, dict(ok=True, room=view(r, uid, questions))
            mutate(r, uid, d, questions, service, now, cache)
        if uid in r["people"]:
            r["people"][uid]["seen"] = now
        r["version"] += 1
        if repo.replace_if_version(r, r["version"] - 1, now):
            return 200, dict(
                ok=True,
                room=view(r, uid, questions) if uid in r["people"] else {"left": True},
            )
    raise DomainError("CONFLICT", "Retry", 409)
