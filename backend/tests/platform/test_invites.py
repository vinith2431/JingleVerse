import hashlib

import pytest

from invites import (
    issue_invite,
    verify_invite,
    TOKEN_LENGTH,
)


def test_issue_invite():
    token, digest = issue_invite()

    assert len(token) == TOKEN_LENGTH
    assert len(digest) == 64
    assert token != digest


def test_unique_tokens():
    tokens = {
        issue_invite()[0]
        for _ in range(100)
    }

    assert len(tokens) == 100


def test_digest_matches_token():
    token, digest = issue_invite()

    expected = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    assert digest == expected


def test_valid_invitation():
    token, digest = issue_invite()

    assert verify_invite(token, digest) is True


def test_wrong_invitation():
    _, digest = issue_invite()
    wrong_token, _ = issue_invite()

    assert verify_invite(wrong_token, digest) is False


def test_tampered_invitation():
    token, digest = issue_invite()

    replacement = "B" if token[0] == "A" else "A"
    tampered_token = replacement + token[1:]

    assert verify_invite(tampered_token, digest) is False


@pytest.mark.parametrize(
    "token",
    [
        None,
        "",
        "short",
        "a" * 42 + "!",
        "é" * 43,
    ],
)
def test_malformed_invitation(token):
    _, digest = issue_invite()

    assert verify_invite(token, digest) is False


@pytest.mark.parametrize(
    "digest",
    [
        None,
        "",
        "a" * 63,
        "z" * 64,
    ],
)
def test_malformed_digest(digest):
    token, _ = issue_invite()

    assert verify_invite(token, digest) is False
