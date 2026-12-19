"""Run from the repository root. Local demo only."""

from contextlib import contextmanager

import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

LOCAL = "http://127.0.0.1:5173"
NAMES = ["Holly", "Noel", "Robin", "Ivy", "Snow", "Berry"]
stage = "setup"


def step(label):
    global stage
    stage = label
    print("Checking", label, flush=True)


def check(ok, message):
    if not ok:
        raise SystemExit("FAIL — " + stage + " — " + message)


@contextmanager
def servers():
    for port in (8000, 5173):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                sys.exit(f"Stop the running server on port {port} first (Ctrl+C).")
    children = []
    try:
        env = dict(
            os.environ,
            PYTHONPATH=str(Path("backend").resolve())
            + os.pathsep
            + os.environ.get("PYTHONPATH", ""),
        )
        for key in list(env):
            if key.startswith(("AWS_", "GROQ_", "BEDROCK_")):
                env.pop(key)
        for cmd, cwd, url in [
            (
                [sys.executable, "-m", "local.server"],
                ".",
                "http://127.0.0.1:8000/health",
            ),
            (
                [
                    "node",
                    "node_modules/vite/bin/vite.js",
                    "--mode",
                    "demo",
                    "--host",
                    "127.0.0.1",
                    "--strictPort",
                ],
                "frontend",
                LOCAL,
            ),
        ]:
            proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.DEVNULL)
            children.append(proc)
            for _ in range(100):
                check(
                    proc.poll() is None,
                    "Server failed. Check Python packages and npm ci.",
                )
                try:
                    with urlopen(url, timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.2)
            else:
                sys.exit("Server startup timed out.")
        yield
    finally:
        for proc in reversed(children):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


from playwright.sync_api import sync_playwright, expect

with servers(), sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("JV_CHROMIUM") or None)

    def btn(p, t):
        return p.get_by_role("button", name=t, exact=True)

    def go(p, page):
        p.locator('nav a[href$="/' + page + '"]').click()
        expect(p.locator(".channel header")).to_be_visible()

    def login(i, code=None):
        p = b.new_page(viewport={"width": 320 if i == 2 else 1280, "height": 840})
        p.set_default_timeout(12000)
        p.route("https://**", lambda r: r.abort())
        p.on("pageerror", lambda e: print(e))
        p.goto(LOCAL + ("/join-room" if code else "/create-room"))
        p.locator("select").select_option("user-00" + str(i))
        btn(p, "Continue").click()
        p.locator("[name=displayName]").fill(NAMES[i - 1])
        if code:
            p.locator("[name=code]").fill(code.lower())
        else:
            p.locator("[name=name]").fill("Snow Club")
        btn(p, "Join room" if code else "Create room").click()
        p.locator(".hub,.jv [role=alert]").first.wait_for()
        return p

    a = login(1)
    code = a.locator(".code strong").inner_text()
    g = login(2, code)
    go(a, "trivia")
    btn(a, "standard · 2").click()
    a.locator(".option").first.click()
    expect(a.locator("progress")).to_have_attribute("value", "1")
    go(g, "tree")
    g.get_by_label("Wish", exact=True).fill("Peace and snow")
    btn(g, "Hang wish").click()
    expect(g.locator(".channel")).to_contain_text("Peace and snow")
    assert a.url.endswith("/trivia")
    print("Independent activities passed")
    h = login(3, code)
    h.get_by_label("Message").fill("Welcome!")
    btn(h, "Send").click()
    go(a, "lounge")
    expect(a.locator(".history")).to_contain_text("Welcome!")
    go(a, "tree")
    expect(a.locator(".channel")).to_contain_text("Peace and snow")
    go(a, "trivia")
    expect(a.locator("progress")).to_have_attribute("value", "1")
    go(a, "manage")
    btn(a, "Lock room").click()
    expect(btn(a, "Unlock room")).to_be_visible()
    blocked = login(4, code)
    expect(blocked.get_by_role("alert")).to_contain_text("locked")
    btn(a, "Pause Trivia").click()
    go(g, "trivia")
    expect(g.locator(".channel")).to_contain_text("paused")
    btn(a, "Resume Trivia").click()
    expect(btn(g, "long · 4")).to_be_visible()
    btn(a, "Suggest icebreaker").click()
    go(h, "lounge")
    expect(h.locator(".santa")).to_contain_text("catalog")
    print("Late join, shared chat, lock, pause, suggestion passed")
    go(g, "board")
    go(h, "board")
    for i, p in [(1, g), (4, h), (2, g), (5, h), (3, g)]:
        if i != 1:
            expect(
                p.locator(".board button").filter(has_text="X").first
            ).to_be_visible()
        expect(
            p.locator(".board button").filter(has_text=re.compile("[XO]"))
        ).to_have_count([1, 4, 2, 5, 3].index(i))
        btn(p, "Square " + str(i)).click()
    expect(g.locator(".channel")).to_contain_text("Noel wins")
    g.reload()
    expect(g.locator(".channel")).to_contain_text("Noel wins")
    for k in ["board", "tree", "trivia", "poll", "lounge", "scores"]:
        go(g, k)
        assert g.evaluate("document.documentElement.scrollWidth <= innerWidth"), k
    go(g, "poll")
    g.locator("button.option").first.click()
    go(a, "poll")
    expect(a.locator(".channel")).to_contain_text("1 vote")
    print("PASS two-player board, refresh, mobile widths and shared voting")
    for k in ["santa", "caption", "likely", "fib", "spin"]:
        go(a, k)
        go(g, k)
        btn(a, "Join round").click()
        expect(btn(a, "Leave circle")).to_be_visible()
        btn(g, "Join round").click()
        btn(a, "Spin bottle" if k == "spin" else "Start round").click()
        if k == "spin":
            expect(a.locator(".spinning")).to_be_visible()
            expect(g.locator(".spinning")).to_be_visible()
            target = a if btn(a, "Pass").count() else g
            btn(target, "Pass").click()
        else:
            if k == "fib":
                for field, txt in [
                    ("first", "Apples"),
                    ("second", "Pears"),
                    ("fib", "Mango"),
                ]:
                    a.locator("[name=" + field + "]").fill(txt)
                btn(a, "Submit").click()
                btn(g, "Mango").click()
            else:
                if k == "caption":
                    for page, value in [(a, "Mittens"), (g, "Snow day")]:
                        page.locator("input[name=caption]").fill(value)
                        btn(page, "Submit").click()
                for page in [a, g]:
                    page.locator(".option:enabled").first.click()
        expect(btn(a, "New round")).to_be_visible()
        expect(btn(g, "New round")).to_be_visible()
        print("Passed", k)
    go(a, "trivia")
    btn(a, "Next question").click()
    a.locator(".option").first.click()
    expect(btn(a, "long · 4")).to_be_visible()
    btn(a, "long · 4").click()
    for i in range(4):
        a.locator(".option").first.click()
        if i < 3:
            btn(a, "Next question").click()
    expect(a.get_by_text("Round complete!", exact=True)).to_be_visible()
    go(a, "recap")
    with a.expect_download() as download:
        btn(a, "Download PNG postcard").click()
    assert download.value.path().read_bytes().startswith(b"\x89PNG")
    btn(a, "Invite friends").click()
    expect(a.locator("dialog svg")).to_be_visible()
    btn(a, "Close").click()
    btn(a, "Light mode").click()
    expect(a.locator("html")).to_have_attribute("data-season", "light")
    print("PASS long quiz, PNG, invite QR, theme")
    go(a, "manage")
    a.get_by_placeholder("Announce to all channels").fill("Cocoa is ready")
    a.locator(".composer button").first.click()
    expect(g.locator(".channel")).to_contain_text("Cocoa is ready")
    for page in (a, g, h):
        go(page, "gifts")
        btn(page, "Join exchange").click()
        expect(btn(page, "Withdraw")).to_be_visible()
    btn(a, "Draw names").click()
    for page in (a, g, h):
        btn(page, "Reveal my recipient").click()
        expect(page.locator(".channel")).to_contain_text("giving to")
    go(a, "music")
    btn(a, "Play Lantern Waltz").click()
    go(g, "music")
    btn(g, "Listen along").click()
    expect(g.locator(".disc.playing")).to_be_visible()
    btn(a, "Pause Lantern Waltz").click()
    expect(g.locator(".disc.playing")).to_have_count(0)
    go(g, "booth")
    btn(g, "Step into frame").click()
    with g.expect_download() as photo:
        btn(g, "Save group PNG").click()
    assert photo.value.path().read_bytes().startswith(b"\x89PNG")
    go(g, "fireside")
    g.locator("[name=question]").fill("Any tips?")
    btn(g, "Ask Santa").click()
    expect(g.locator(".letter")).to_contain_text("fallback")
    go(a, "recap")
    btn(a, "Generate recap").click()
    expect(a.locator(".channel")).to_contain_text("The cabin welcomed")
    for k in ["fireside", "music", "booth", "gifts", "recap"]:
        go(g, k)
        assert g.evaluate("document.documentElement.scrollWidth <= innerWidth"), k
    print("PASS announcements, exchange, music, portrait, Santa, recap and mobile")
    b.close()
