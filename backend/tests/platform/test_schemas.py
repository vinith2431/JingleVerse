import pytest

from uuid import uuid4

from domain_port import DomainError

from schemas import (
    CreateRoom,
    Action,
    parse_body,
    parse_cursor,
    validate_input,
)


def test_valid_room_creation():
    room = validate_input(
        CreateRoom,
        {
            "name": "Christmas Cabin",
            "displayName": "Vinith",
        },
    )

    assert room.name == "Christmas Cabin"


def test_empty_room_name():
    with pytest.raises(DomainError):
        validate_input(
            CreateRoom,
            {
                "name": "",
                "displayName": "Vinith",
            },
        )


def test_unknown_field_rejected():
    with pytest.raises(DomainError):
        validate_input(
            CreateRoom,
            {
                "name": "Christmas Cabin",
                "displayName": "Vinith",
                "isAdmin": True,
            },
        )


def test_valid_answer():
    action = validate_input(
        Action,
        {
            "actionId": str(uuid4()),
            "phaseId": 4,
            "type": "respond",
            "data": {"optionIndex": 1},
        },
    )

    assert action.data["optionIndex"] == 1


@pytest.mark.parametrize(
    "value",
    [-1, True, "1", 1.5],
)
def test_invalid_answer(value):
    with pytest.raises(DomainError):
        validate_input(
            Action,
            {
                "actionId": str(uuid4()),
                "phaseId": 4,
                "type": "respond",
                "data": {"optionIndex": value},
            },
        )


def test_invalid_json():
    with pytest.raises(DomainError):
        parse_body({"body": "not-json"})


def test_valid_cursor():
    assert parse_cursor({"sinceVersion": "7"}) == 7


def test_invalid_cursor():
    with pytest.raises(DomainError):
        parse_cursor({"sinceVersion": "-1"})