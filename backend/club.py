"""Additional hub actions. Only the signed-in giver sees their own match."""

import os, json, time, secrets, urllib.request
from domain_port import DomainError
from domain import groq_provider as groq

PAGES = ("gifts", "music", "booth", "fireside")


def check(ok, code="INVALID_INPUT", status=400):
    if not ok:
        raise DomainError(code, code, status)


def public(r, uid):
    matches = r.get("matches", {})
    return dict(
        gifts=dict(
            players=r.get("elves", []), drawn=bool(matches), recipient=matches.get(uid)
        ),
        music=r.get("music", dict(track=0, start=0, offset=0)),
        photos=[k for k, m in r["people"].items() if m.get("portrait")],
        fireside=r.get("fireside", []),
        story=r.get("story"),
        bulletins=r.get("bulletins", []),
    )


def depart(r, uid):
    if uid in r.get("elves", []):
        r["elves"].remove(uid)
        r.pop("matches", None)


def compose(system, payload, fallback):
    if os.getenv("GROQ_PARAMETER"):
        try:
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps(
                    dict(
                        model=groq.MODEL,
                        messages=[
                            dict(role="system", content=system),
                            dict(role="user", content=json.dumps(payload)),
                        ],
                        reasoning_effort="low",
                        max_completion_tokens=700,
                    )
                ).encode(),
                headers={
                    "Authorization": "Bearer " + groq.api_key(),
                    "Content-Type": "application/json",
                    "User-Agent": "JingleVerse/1.1",
                },
            )
            with urllib.request.build_opener(groq.NoRedirect()).open(
                req, timeout=7
            ) as response:
                result = json.loads(response.read(65536))["choices"][0]["message"][
                    "content"
                ]
            line = " ".join(result.split())
            if 0 < len(line) <= 600 and line.isprintable():
                return dict(text=line, source="groq")
        except Exception:
            pass
    return dict(text=fallback, source="fallback")


def action(r, uid, d, now, cache, repo):
    k = d["type"]
    if k not in ("gifts", "music", "booth", "fireside", "story", "clearSanta"):
        return False
    host = uid == r["hostId"]
    op = d.get("op")
    if k in ("music", "story", "clearSanta") or (
        k == "gifts" and op in ("draw", "reset")
    ):
        check(host, "FORBIDDEN", 403)
    check(not r["closed"].get(k), "CHANNEL_CLOSED", 409)
    if k == "booth":
        check(type(d.get("include")) is bool)
        r["people"][uid]["portrait"] = d["include"]
    elif k == "gifts":
        players = r.setdefault("elves", [])
        if op == "reset":
            r.pop("matches", None)
            r["elves"] = []
        else:
            check(not r.get("matches"), "CONFLICT", 409)
            if op == "join" and uid not in players:
                players.append(uid)
            elif op == "exit" and uid in players:
                players.remove(uid)
            elif op == "draw":
                check(len(players) >= 3)
                order = players.copy()
                secrets.SystemRandom().shuffle(order)
                r["matches"] = dict(zip(order, order[1:] + order[:1]))
            else:
                check(False)
    elif k == "music":
        ms = int(time.time() * 1000)
        song = r.setdefault("music", dict(track=0, start=0, offset=0))
        if op == "play":
            track = d.get("track")
            check(type(track) is int and 0 <= track < 3)
            if track != song["track"]:
                song.update(track=track, offset=0, start=0)
            if not song["start"]:
                song["start"] = ms
        elif op == "pause":
            if song["start"]:
                song.update(offset=song["offset"] + max(0, ms - song["start"]), start=0)
        else:
            check(False)
    elif k == "clearSanta":
        r["fireside"] = []
        r["epoch"] = r.get("epoch", 0) + 1
    else:
        question = d.get("question")
        if k == "fireside":
            check(
                isinstance(question, str)
                and question.isprintable()
                and 0 < len(question.strip()) <= 200
            )
        if not cache:
            key = "cooldown_" + k
            check(now >= r.get(key, 0), "RATE_LIMITED", 429)
            r[key] = now + (60 if k == "story" else 10)
            r["version"] += 1
            check(repo.replace_if_version(r, r["version"] - 1, now), "CONFLICT", 409)
            cache["epoch"] = r.get("epoch", 0)
            if k == "story":
                stats = dict(
                    guests=len(r["people"]),
                    rounds=r["rounds"],
                    ornaments=len(r["tree"]),
                    top=max(m["score"] for m in r["people"].values()),
                )
                cache["answer"] = compose(
                    "Write a playful two-sentence winter party recap with these exact stats. No names, links or invented events.",
                    stats,
                    "The cabin welcomed {guests} friends for {rounds} rounds. With {ornaments} ornaments on the tree and a high score of {top}, Santa is ready for a cocoa break!".format(
                        **stats
                    ),
                )
            else:
                cache["answer"] = compose(
                    "You are Santa in a festive party. Answer this single question in two friendly sentences. Suggest trivia, tree wishes or a caption game. No links or personal data. You cannot see the room.",
                    question,
                    "Ho ho ho! Try Caption the Cabin with your friends, then leave a wish on the shared tree.",
                )
        check(cache["epoch"] == r.get("epoch", 0), "CONFLICT", 409)
        if k == "story":
            r["story"] = dict(**cache["answer"], at=now)
        else:
            r["fireside"] = (
                r.get("fireside", [])
                + [
                    dict(
                        **cache["answer"],
                        at=now,
                        question=question,
                        name=r["people"][uid]["name"]
                    )
                ]
            )[-12:]
    return True
