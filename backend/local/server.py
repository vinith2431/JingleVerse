"""
JingleVerse local development HTTP server.

Development only.
Never expose this server publicly.
"""

import re

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qsl
from uuid import uuid4

from app import build_service, create_handler, respond
from local.fakes import InMemoryRepository
from domain.adapter import build_domain


HOST = "127.0.0.1"
PORT = 8000

MAX_BODY_SIZE = 8192

CLIENT_ID = "jingleverse-local"

ALLOWED_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}

DEMO_USERS = {
    "user-001",
    "user-002",
    "user-003",
    "user-004",
    "user-005",
    "user-006",
}


def create_local_handler():
    """Create an isolated backend without AWS dependencies."""

    repository = InMemoryRepository()
    domain = build_domain()

    service = build_service(
        repository=repository,
        domain=domain,
        enabled=False,
    )

    return create_handler(
        service,
        expected_client_id=CLIENT_ID,
    )


def resolve_route(method, path):
    """Convert HTTP paths into API Gateway route keys."""

    if method == "POST" and path == "/rooms":
        return "POST /rooms", {}

    match = re.fullmatch(
        r"/rooms/([^/]+)(?:/(join|actions))?",
        path,
    )

    if not match:
        return None, {}

    room_id, operation = match.groups()

    parameters = {"roomId": room_id}

    if method == "GET" and operation is None:
        return "GET /rooms/{roomId}", parameters

    if method == "POST" and operation == "join":
        return "POST /rooms/{roomId}/join", parameters

    if method == "POST" and operation == "actions":
        return "POST /rooms/{roomId}/actions", parameters

    return None, {}


def build_event(actor_id, route, parameters, query, body, request_id):
    """Simulate an API Gateway HTTP API v2 event."""

    return {
        "version": "2.0",
        "routeKey": route,
        "pathParameters": parameters,
        "queryStringParameters": query,
        "headers": {
            "content-type": "application/json",
        },
        "requestContext": {
            "requestId": request_id,
            "authorizer": {
                "jwt": {
                    "claims": {
                        "sub": actor_id,
                        "token_use": "access",
                        "client_id": CLIENT_ID,
                    }
                }
            },
        },
        "body": body,
        "isBase64Encoded": False,
    }


class LocalRequestHandler(BaseHTTPRequestHandler):

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, format, *args):
        """Avoid logging sensitive request information."""
        return

    def send_cors_headers(self):
        """Allow only approved local frontend origins."""

        origin = self.headers.get("Origin")

        if origin in ALLOWED_ORIGINS:
            self.send_header(
                "Access-Control-Allow-Origin",
                origin,
            )

            self.send_header(
                "Access-Control-Allow-Methods",
                "GET, POST, OPTIONS",
            )

            self.send_header(
                "Access-Control-Allow-Headers",
                "Content-Type, X-Demo-User",
            )

            self.send_header(
                "Access-Control-Expose-Headers",
                "X-Request-Id",
            )

        self.send_header("Vary", "Origin")

    def send_result(self, result):
        """Convert a Lambda response into HTTP."""

        body = result["body"].encode("utf-8")

        self.send_response(result["statusCode"])

        for key, value in result["headers"].items():
            self.send_header(key, value)

        self.send_cors_headers()

        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

        self.wfile.write(body)

    def send_api_error(self, status, code, message):
        """Return a consistent JSON error."""

        self.send_result(
            respond(
                status,
                {
                    "ok": False,
                    "error": {
                        "code": code,
                        "message": message,
                    },
                    "requestId": self.request_id,
                },
                self.request_id,
            )
        )

    def valid_origin(self):
        origin = self.headers.get("Origin")

        return origin is None or origin in ALLOWED_ORIGINS

    def do_OPTIONS(self):
        """Handle browser CORS preflight."""

        self.request_id = str(uuid4())

        if not self.valid_origin():
            self.send_api_error(
                403,
                "FORBIDDEN",
                "Origin is not allowed.",
            )
            return

        self.send_response(204)
        self.send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        self.handle_api_request()

    def do_POST(self):
        self.handle_api_request()

    def handle_api_request(self):
        """Process local HTTP requests."""

        self.request_id = str(uuid4())

        if not self.valid_origin():
            self.send_api_error(
                403,
                "FORBIDDEN",
                "Origin is not allowed.",
            )
            return

        try:
            parsed = urlsplit(self.path)

            query = dict(
                parse_qsl(
                    parsed.query,
                    keep_blank_values=True,
                    max_num_fields=20,
                )
            )

        except ValueError:
            self.send_api_error(
                400,
                "INVALID_INPUT",
                "Invalid URL.",
            )
            return

        if self.command == "GET" and parsed.path == "/health":
            self.send_result(
                respond(
                    200,
                    {
                        "ok": True,
                        "service": "JingleVerse",
                        "environment": "local",
                        "database": "in-memory",
                        "bedrock": False,
                    },
                    self.request_id,
                )
            )
            return

        route, parameters = resolve_route(
            self.command,
            parsed.path,
        )

        if route is None:
            self.send_api_error(
                404,
                "ROUTE_NOT_FOUND",
                "API endpoint not found.",
            )
            return

        actor_id = self.headers.get("X-Demo-User")

        if actor_id not in DEMO_USERS:
            self.send_api_error(
                401,
                "UNAUTHENTICATED",
                "Provide a valid X-Demo-User header.",
            )
            return

        body = None

        if self.command == "POST":

            if self.headers.get("Transfer-Encoding"):
                self.send_api_error(
                    400,
                    "INVALID_INPUT",
                    "Unsupported transfer encoding.",
                )
                return

            if self.headers.get_content_type() != "application/json":
                self.send_api_error(
                    415,
                    "INVALID_INPUT",
                    "Content-Type must be application/json.",
                )
                return

            try:
                length = int(
                    self.headers.get("Content-Length", "0")
                )

                if length < 0:
                    raise ValueError

            except ValueError:
                self.send_api_error(
                    400,
                    "INVALID_INPUT",
                    "Invalid content length.",
                )
                return

            if length > MAX_BODY_SIZE:
                self.send_api_error(
                    413,
                    "INVALID_INPUT",
                    "Request body is too large.",
                )
                return

            try:
                raw = self.rfile.read(length)

                if len(raw) != length:
                    raise ValueError

                body = raw.decode("utf-8")

            except (ValueError, TimeoutError):
                self.send_api_error(
                    400,
                    "INVALID_INPUT",
                    "Invalid request body.",
                )
                return

        event = build_event(
            actor_id,
            route,
            parameters,
            query,
            body,
            self.request_id,
        )

        result = self.server.api_handler(event)

        self.send_result(result)


def create_server(port=PORT):
    """Create one shared service for all local requests."""

    server = ThreadingHTTPServer(
        (HOST, port),
        LocalRequestHandler,
    )

    server.api_handler = create_local_handler()

    return server


def main():
    """Start the local development server."""

    with create_server() as server:

        print()
        print("JingleVerse Development Server")
        print("=" * 40)
        print(f"URL       http://{HOST}:{PORT}")
        print(f"Health    http://{HOST}:{PORT}/health")
        print("Database  In-memory")
        print("AI        Offline fallback")
        print("Auth      X-Demo-User")
        print("Users     user-001 to user-006")
        print("=" * 40)
        print("Press Ctrl+C to stop.")
        print()

        try:
            server.serve_forever()

        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()
