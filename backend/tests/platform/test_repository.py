import time

import boto3
import pytest

from moto import mock_aws
from unittest.mock import Mock
from botocore.exceptions import ClientError

from domain_port import DomainError
from repository import DynamoRepository


@pytest.fixture
def repository():
    with mock_aws():
        dynamodb = boto3.resource(
            "dynamodb",
            region_name="us-east-1",
        )

        table = dynamodb.create_table(
            TableName="JingleRooms",
            KeySchema=[
                {
                    "AttributeName": "roomId",
                    "KeyType": "HASH",
                }
            ],
            AttributeDefinitions=[
                {
                    "AttributeName": "roomId",
                    "AttributeType": "S",
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )

        yield DynamoRepository(table)


@pytest.fixture
def room():
    return {
        "roomId": "room-123",
        "name": "Christmas Cabin",
        "hostId": "host-1",
        "version": 1,
        "expiresAt": int(time.time()) + 86400,
        "members": {
            "host-1": {
                "displayName": "Vinith",
                "vibe": None,
            },
        },
        "phase": "LOBBY",
        "phaseId": 1,
        "scoreByMemberId": {
            "host-1": 0,
        },
    }


def test_missing_room(repository):
    assert repository.get("missing") is None


def test_create_and_read(repository, room):
    assert repository.create(room) is True

    stored = repository.get(room["roomId"])

    assert stored == room
    assert type(stored["version"]) is int
    assert type(stored["scoreByMemberId"]["host-1"]) is int


def test_duplicate_room(repository, room):
    assert repository.create(room) is True

    duplicate = {**room, "name": "Different Room"}

    assert repository.create(duplicate) is False

    stored = repository.get(room["roomId"])

    assert stored["name"] == "Christmas Cabin"


def test_successful_update(repository, room):
    repository.create(room)

    updated = {
        **room,
        "version": 2,
        "phase": "PLANNING",
    }

    assert repository.replace_if_version(
        updated,
        expected_version=1,
        now_s=int(time.time()),
    ) is True

    assert repository.get(room["roomId"])["version"] == 2


def test_concurrent_update_conflict(repository, room):
    repository.create(room)

    player_a = {
        **room,
        "version": 2,
        "phase": "PLANNING",
    }

    player_b = {
        **room,
        "version": 2,
        "phase": "WARMUP",
    }

    now = int(time.time())

    assert repository.replace_if_version(
        player_a, 1, now
    ) is True

    assert repository.replace_if_version(
        player_b, 1, now
    ) is False

    stored = repository.get(room["roomId"])

    assert stored["phase"] == "PLANNING"
    assert stored["version"] == 2


def test_expired_room_update(repository, room):
    room["expiresAt"] = int(time.time())

    repository.create(room)

    updated = {**room, "version": 2}

    assert repository.replace_if_version(
        updated, 1, int(time.time())
    ) is False


def test_cannot_update_missing_room(repository, room):
    updated = {**room, "version": 2}

    assert repository.replace_if_version(
        updated, 1, int(time.time())
    ) is False


def test_cannot_extend_expiry(repository, room):
    repository.create(room)

    updated = {
        **room,
        "version": 2,
        "expiresAt": room["expiresAt"] + 86400,
    }

    assert repository.replace_if_version(
        updated, 1, int(time.time())
    ) is False


def test_invalid_version_increment(repository, room):
    repository.create(room)

    updated = {**room, "version": 3}

    with pytest.raises(ValueError):
        repository.replace_if_version(
            updated, 1, int(time.time())
        )


def test_storage_failure():
    table = Mock()

    table.get_item.side_effect = ClientError(
        {
            "Error": {
                "Code": "InternalServerError",
                "Message": "Storage failure",
            }
        },
        "GetItem",
    )

    repository = DynamoRepository(table)

    with pytest.raises(DomainError) as exc:
        repository.get("room-123")

    assert exc.value.status == 503


def test_consistent_read():
    table = Mock()
    table.get_item.return_value = {}

    repository = DynamoRepository(table)

    repository.get("room-123")

    table.get_item.assert_called_once_with(
        Key={"roomId": "room-123"},
        ConsistentRead=True,
    )
