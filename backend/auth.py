import os

from domain_port import DomainError


def actor_from_claims(
    event: dict,
    expected_client_id: str | None = None,
) -> str:
    """Extract identity from API Gateway verified JWT claims."""

    client_id = (
        expected_client_id
        or os.environ.get("COGNITO_CLIENT_ID")
    )

    if not client_id:
        raise DomainError(
            "UNAVAILABLE",
            "Authentication configuration unavailable",
            503,
        )

    try:
        claims = event["requestContext"]["authorizer"]["jwt"]["claims"]

    except (KeyError, TypeError) as exc:
        raise DomainError(
            "UNAUTHENTICATED",
            "Authentication required",
            401,
        ) from exc

    if not isinstance(claims, dict):
        raise DomainError(
            "UNAUTHENTICATED",
            "Invalid authentication claims",
            401,
        )

    if claims.get("token_use") != "access":
        raise DomainError(
            "UNAUTHENTICATED",
            "Access token required",
            401,
        )

    if claims.get("client_id") != client_id:
        raise DomainError(
            "UNAUTHENTICATED",
            "Invalid application client",
            401,
        )

    actor_id = claims.get("sub")

    if not isinstance(actor_id, str) or not actor_id.strip():
        raise DomainError(
            "UNAUTHENTICATED",
            "Invalid user identity",
            401,
        )

    return actor_id


def require_member(
    room: dict,
    actor_id: str,
) -> None:
    """Require the actor to belong to the room."""

    members = room.get("members", {})

    if not isinstance(members, dict) or actor_id not in members:
        raise DomainError(
            "ROOM_NOT_FOUND",
            "Room not found",
            404,
        )


def require_host(
    room: dict,
    actor_id: str,
) -> None:
    """Require the actor to be the room host."""

    require_member(room, actor_id)

    if room.get("hostId") != actor_id:
        raise DomainError(
            "FORBIDDEN",
            "Only the host can perform this action",
            403,
        )
