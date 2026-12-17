from decimal import Decimal
from typing import Any, Protocol

from botocore.exceptions import BotoCoreError, ClientError

from domain_port import DomainError, RoomRecord


class RoomRepository(Protocol):

    def get(self, room_id: str) -> RoomRecord | None:
        ...

    def create(self, room: RoomRecord) -> bool:
        ...

    def replace_if_version(
        self,
        room: RoomRecord,
        expected_version: int,
        now_s: int,
    ) -> bool:
        ...


def _normalize_numbers(value: Any) -> Any:
    """Convert DynamoDB integer Decimals into Python integers."""

    if isinstance(value, Decimal):
        if value != value.to_integral_value():
            raise DomainError(
                "UNAVAILABLE",
                "Invalid stored numeric value",
                503,
            )

        return int(value)

    if isinstance(value, dict):
        return {
            key: _normalize_numbers(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            _normalize_numbers(item)
            for item in value
        ]

    return value


class DynamoRepository:

    def __init__(self, table):
        self.table = table

    def get(self, room_id: str) -> RoomRecord | None:
        """Fetch the latest stored room."""

        try:
            response = self.table.get_item(
                Key={"roomId": room_id},
                ConsistentRead=True,
            )

            room = response.get("Item")

            if room is None:
                return None

            return _normalize_numbers(room)

        except (ClientError, BotoCoreError) as exc:
            raise DomainError(
                "UNAVAILABLE",
                "Room storage unavailable",
                503,
            ) from exc

    def create(self, room: RoomRecord) -> bool:
        """Create a room without overwriting an existing room."""

        if type(room.get("version")) is not int:
            raise ValueError("Room version must be an integer")

        if room["version"] != 1:
            raise ValueError("New rooms must start at version 1")

        try:
            self.table.put_item(
                Item=room,
                ConditionExpression=(
                    "attribute_not_exists(roomId)"
                ),
            )

            return True

        except ClientError as exc:
            if (
                exc.response["Error"]["Code"]
                == "ConditionalCheckFailedException"
            ):
                return False

            raise DomainError(
                "UNAVAILABLE",
                "Room creation unavailable",
                503,
            ) from exc

        except BotoCoreError as exc:
            raise DomainError(
                "UNAVAILABLE",
                "Room creation unavailable",
                503,
            ) from exc

    def replace_if_version(
        self,
        room: RoomRecord,
        expected_version: int,
        now_s: int,
    ) -> bool:
        """Atomically replace an active room at the expected version."""

        if (
            type(expected_version) is not int
            or expected_version < 1
        ):
            raise ValueError("Invalid expected version")

        if (
            type(room.get("version")) is not int
            or room["version"] != expected_version + 1
        ):
            raise ValueError(
                "Room version must increase by exactly one"
            )

        try:
            self.table.put_item(
                Item=room,
                ConditionExpression=(
                    "#version = :expected "
                    "AND #expiry > :now "
                    "AND #expiry = :original_expiry"
                ),
                ExpressionAttributeNames={
                    "#version": "version",
                    "#expiry": "expiresAt",
                },
                ExpressionAttributeValues={
                    ":expected": expected_version,
                    ":now": now_s,
                    ":original_expiry": room["expiresAt"],
                },
            )

            return True

        except ClientError as exc:
            if (
                exc.response["Error"]["Code"]
                == "ConditionalCheckFailedException"
            ):
                return False

            raise DomainError(
                "UNAVAILABLE",
                "Room update unavailable",
                503,
            ) from exc

        except BotoCoreError as exc:
            raise DomainError(
                "UNAVAILABLE",
                "Room update unavailable",
                503,
            ) from exc
