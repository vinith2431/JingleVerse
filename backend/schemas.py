import base64
import binascii
import json

from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

from domain_port import DomainError


RoomName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=48,
    ),
]

DisplayName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=24,
    ),
]


class StrictModel(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
    )


class CreateRoom(StrictModel):
    name: RoomName
    displayName: DisplayName


class JoinRoom(StrictModel):
    displayName: DisplayName
    inviteToken: str = Field(
        min_length=16,
        max_length=128,
    )


class SetVibeData(StrictModel):
    vibe: Literal["cozy", "playful", "competitive"]


class StartData(StrictModel):
    duration: Literal["short", "standard", "long"]


class RespondData(StrictModel):
    optionIndex: int = Field(ge=0)


class AdvanceData(StrictModel):
    pass


class OrnamentData(StrictModel):
    color: Literal["gold", "red", "green", "blue", "silver"]
    shareText: bool
    text: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def validate_consent(self):
        if not self.shareText and self.text is not None:
            raise ValueError("Text requires sharing consent")
        return self


ACTION_DATA_MODELS = {
    "set_vibe": SetVibeData,
    "start": StartData,
    "respond": RespondData,
    "advance": AdvanceData,
    "add_ornament": OrnamentData,
}


class Action(StrictModel):
    actionId: str
    phaseId: int = Field(ge=1)

    type: Literal[
        "set_vibe",
        "start",
        "respond",
        "advance",
        "add_ornament",
    ]

    data: dict[str, Any]

    @field_validator("actionId")
    @classmethod
    def validate_action_id(cls, value: str) -> str:
        try:
            return str(UUID(value))
        except ValueError as exc:
            raise ValueError(
                "actionId must be a valid UUID"
            ) from exc

    @model_validator(mode="after")
    def validate_action_data(self):
        model = ACTION_DATA_MODELS[self.type]
        validated = model.model_validate(self.data)
        self.data = validated.model_dump(exclude_none=True)
        return self


def parse_body(event: dict) -> dict:
    body = event.get("body")

    if not isinstance(body, str):
        raise DomainError(
            "INVALID_INPUT",
            "Request body is required",
        )

    try:
        if event.get("isBase64Encoded"):
            body = base64.b64decode(
                body,
                validate=True,
            ).decode("utf-8")

        if len(body.encode("utf-8")) > 8192:
            raise DomainError(
                "INVALID_INPUT",
                "Request body is too large",
                413,
            )

        parsed = json.loads(body)

    except (ValueError, UnicodeError, binascii.Error) as exc:
        raise DomainError(
            "INVALID_INPUT",
            "Invalid JSON request body",
        ) from exc

    if not isinstance(parsed, dict):
        raise DomainError(
            "INVALID_INPUT",
            "Request body must be an object",
        )

    return parsed


def validate_input(
    schema: type[BaseModel],
    data: dict,
) -> BaseModel:
    try:
        return schema.model_validate(data)

    except ValidationError as exc:
        raise DomainError(
            "INVALID_INPUT",
            "Request validation failed",
        ) from exc


def parse_cursor(query: dict | None) -> int | None:
    if not query:
        return None

    value = query.get("sinceVersion")

    if value is None:
        return None

    if (
        not isinstance(value, str)
        or not value.isascii()
        or not value.isdecimal()
        or len(value) > 16
    ):
        raise DomainError(
            "INVALID_INPUT",
            "Invalid sinceVersion",
        )

    return int(value)
