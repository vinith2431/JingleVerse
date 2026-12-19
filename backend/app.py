import json
import logging
import os
import re
import time

from functools import lru_cache
from pathlib import Path
from uuid import UUID, uuid4

from auth import actor_from_claims
from domain_port import DomainError
from generation_service import GenerationService
from repository import DynamoRepository
from rooms import RoomService

from schemas import (
    CreateRoom,
    JoinRoom,
    Action,
    parse_body,
    validate_input,
    parse_cursor,
)


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


SUPPORTED_ROUTES = {
    "POST /rooms",
    "POST /rooms/{roomId}/join",
    "GET /rooms/{roomId}",
    "POST /rooms/{roomId}/actions",
}


PUBLIC_ERRORS = {
    "HUB_LOCKED": "The host has locked this room.",
    "NAME_TAKEN": "Choose another display name.",
    "CHANNEL_CLOSED": "The host paused this activity.",
    "INVALID_INPUT": "The request contains invalid data.",
    "UNAUTHENTICATED": "Authentication is required.",
    "FORBIDDEN": "You cannot perform this action.",
    "ROOM_NOT_FOUND": "Room not found.",
    "ROUTE_NOT_FOUND": "API endpoint not found.",
    "INVALID_INVITE": "The invitation is invalid.",
    "ROOM_FULL": "The room is full.",
    "ROOM_STARTED": "The party has already started.",
    "STALE_PHASE": "The party has moved to another phase.",
    "ALREADY_RESPONDED": "You have already submitted a response.",
    "NOT_ENOUGH_PLAYERS": "More participants are required.",
    "CONFLICT": "The room changed. Refresh and try again.",
    "RATE_LIMITED": "Too many requests. Try again later.",
    "UNAVAILABLE": "The service is temporarily unavailable.",
    "INTERNAL_ERROR": "An unexpected error occurred.",
}


def get_request_id(event, context=None):
    """Return a safe request identifier."""

    candidates = []

    if isinstance(event, dict):

        request_context = event.get("requestContext")

        if isinstance(request_context, dict):
            candidates.append(request_context.get("requestId"))

    candidates.append(
        getattr(context, "aws_request_id", None)
    )

    for value in candidates:

        if (
            isinstance(value, str)
            and re.fullmatch(r"[A-Za-z0-9_=.-]{1,128}", value)
        ):
            return value

    return str(uuid4())


def respond(status, payload, request_id):
    """Build an API Gateway HTTP API JSON response."""

    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Request-Id": request_id,
        },
        "body": json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ),
        "isBase64Encoded": False,
    }


def handle_error(exc, request_id):
    """Convert application errors into safe public responses."""

    if isinstance(exc, DomainError):

        status = exc.status
        code = exc.code

        if (
            type(status) is not int
            or not 400 <= status <= 599
            or not isinstance(code, str)
            or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", code)
        ):
            status = 500
            code = "INTERNAL_ERROR"

        elif status >= 500:

            if status == 503:
                code = "UNAVAILABLE"
            else:
                status = 500
                code = "INTERNAL_ERROR"

    else:
        status = 500
        code = "INTERNAL_ERROR"

    fallback_messages = {
        400: "The request is invalid.",
        401: "Authentication is required.",
        403: "Access denied.",
        404: "Resource not found.",
        409: "The request conflicts with the current state.",
        429: "Too many requests.",
        500: "An unexpected error occurred.",
        503: "The service is temporarily unavailable.",
    }

    message = PUBLIC_ERRORS.get(
        code,
        fallback_messages.get(status, "The request failed."),
    )

    return respond(
        status,
        {
            "ok": False,
            "error": {
                "code": code,
                "message": message,
            },
            "requestId": request_id,
        },
        request_id,
    )


def extract_room_id(event):
    """Extract and validate the canonical UUID room ID."""

    parameters = event.get("pathParameters") or {}

    if not isinstance(parameters, dict):
        raise DomainError(
            "ROOM_NOT_FOUND",
            "Room not found.",
            404,
        )

    value = parameters.get("roomId")

    if not isinstance(value, str) or len(value) != 36:
        raise DomainError(
            "ROOM_NOT_FOUND",
            "Room not found.",
            404,
        )

    try:
        room_id = UUID(value)

        if str(room_id) != value:
            raise ValueError("Noncanonical UUID")

    except ValueError:
        raise DomainError(
            "ROOM_NOT_FOUND",
            "Room not found.",
            404,
        ) from None

    return value


def validated_body(event, schema):
    """Parse and validate a request body."""

    model = validate_input(
        schema,
        parse_body(event),
    )

    return model.model_dump(exclude_none=True)


def dispatch(route, actor_id, event, service):
    """Send an authorized request to the appropriate service."""

    params = event.get("pathParameters") or {}
    code = params.get("roomId") if isinstance(params, dict) else None
    data = parse_body(event) if route == "POST /rooms" else {}
    if (route == "POST /rooms" and data.get("mode") == "hub") or (
        route != "POST /rooms" and isinstance(code, str) and code.startswith("H-")
    ):
        from hub import dispatch as hub_dispatch
        return hub_dispatch(route, actor_id, event, service, code, data)

    if route == "POST /rooms":

        data = validated_body(event, CreateRoom)

        created = service.create_room(actor_id, data)

        return 201, {
            "ok": True,
            "room": created["room"],
            "inviteToken": created["inviteToken"],
        }

    if route == "POST /rooms/{roomId}/join":

        room_id = extract_room_id(event)
        data = validated_body(event, JoinRoom)

        room = service.join_room(
            room_id,
            actor_id,
            data,
        )

        return 200, {
            "ok": True,
            "room": room,
        }

    if route == "GET /rooms/{roomId}":

        room_id = extract_room_id(event)

        query = event.get("queryStringParameters") or {}

        if not isinstance(query, dict):
            raise DomainError(
                "INVALID_INPUT",
                "Invalid query parameters.",
                400,
            )

        since_version = parse_cursor(query)

        result = service.read_room(
            room_id,
            actor_id,
            since_version,
        )

        if result["changed"]:

            return 200, {
                "ok": True,
                "changed": True,
                "room": result["room"],
            }

        return 200, {
            "ok": True,
            "changed": False,
            "version": result["version"],
            "serverNowMs": result["serverNowMs"],
        }

    if route == "POST /rooms/{roomId}/actions":

        room_id = extract_room_id(event)
        action = validated_body(event, Action)

        room = service.mutate_room(
            room_id,
            actor_id,
            action,
        )

        return 200, {
            "ok": True,
            "room": room,
        }

    raise DomainError(
        "ROUTE_NOT_FOUND",
        "API endpoint not found.",
        404,
    )


def build_service(repository, domain, enabled=False):
    """Connect room and generation services."""

    generation_service = GenerationService(
        repository=repository,
        domain=domain,
        enabled=enabled,
    )

    return RoomService(
        repository=repository,
        domain=domain,
        on_reserved=generation_service.run_reserved_plan,
    )


@lru_cache(maxsize=1)
def get_production_service():
    """
    Lazily initialize production dependencies.

    Never use local mocks in production.
    """

    try:

        import boto3

        from domain import provider
        from domain.adapter import build_domain
        from domain.catalog import load_catalog

        table_name = os.environ["ROOM_TABLE"]

        enabled_value = os.getenv(
            "ENABLE_BEDROCK",
            "false",
        ).lower()

        if enabled_value not in {"true", "false"}:
            raise ValueError("Invalid ENABLE_BEDROCK value")

        enabled = enabled_value == "true"

        table = boto3.resource(
            "dynamodb"
        ).Table(table_name)

        repository = DynamoRepository(table)

        catalog_path = (
            Path(__file__).resolve().parent
            / "domain"
            / "catalog.json"
        )

        catalog = load_catalog(str(catalog_path))

        if os.getenv("GROQ_PARAMETER"):
            from domain import groq_provider as provider
            enabled = True

        domain = build_domain(
            provider,
            catalog,
        )

        return build_service(
            repository,
            domain,
            enabled=enabled,
        )

    except Exception:
        # Do not log credentials, configuration values,
        # provider responses or raw exception messages.

        logger.warning("production_initialization_failed")

        raise DomainError(
            "UNAVAILABLE",
            "Service temporarily unavailable.",
            503,
        ) from None


def _handle(
    event,
    context,
    service_factory,
    expected_client_id=None,
):
    """Execute the complete request lifecycle."""

    started = time.perf_counter()
    request_id = get_request_id(event, context)

    try:

        if not isinstance(event, dict):
            raise DomainError(
                "INVALID_INPUT",
                "Invalid request.",
                400,
            )

        actor_id = actor_from_claims(
            event,
            expected_client_id=expected_client_id,
        )

        route = event.get("routeKey")

        if (
            not isinstance(route, str)
            or route not in SUPPORTED_ROUTES
        ):
            raise DomainError(
                "ROUTE_NOT_FOUND",
                "API endpoint not found.",
                404,
            )

        service = service_factory()

        status, payload = dispatch(
            route,
            actor_id,
            event,
            service,
        )

        response = respond(
            status,
            payload,
            request_id,
        )

    except Exception as exc:

        response = handle_error(
            exc,
            request_id,
        )

    duration_ms = round(
        (time.perf_counter() - started) * 1000
    )

    logger.info(
        "request_id=%s status=%s duration_ms=%s",
        request_id,
        response["statusCode"],
        duration_ms,
    )

    return response


def create_handler(service, expected_client_id=None):
    """Create an injectable handler for local tests."""

    def local_handler(event, context=None):

        return _handle(
            event,
            context,
            service_factory=lambda: service,
            expected_client_id=expected_client_id,
        )

    return local_handler


def handler(event, context):
    """Production AWS Lambda entry point."""

    return _handle(
        event,
        context,
        service_factory=get_production_service,
    )
