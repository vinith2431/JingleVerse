# JingleVerse — Vinith's Backend Checklist

**Member 2:** Vinith Tiwari  
**Role:** Backend, AWS platform, security and integration  
**Original branch:** `feature/platform`
**Repository:** [JingleVerse](https://github.com/vinith2431/JingleVerse)

## 1. File checklist

### Backend files

- [x] `backend/domain_port.py` — Shared domain interface and errors.
- [x] `backend/schemas.py` — Input validation.
- [x] `backend/auth.py` — Identity and authorization.
- [x] `backend/invites.py` — Secure room invitations.
- [x] `backend/repository.py` — Database abstraction and DynamoDB implementation.
- [x] `backend/local/fakes.py` — Local development mocks.
- [x] `backend/rooms.py` — Room creation, joining, reading and mutation.
- [x] `backend/generation_service.py` — AI planning orchestration.

### Test files

- [x] `backend/tests/platform/test_schemas.py` — Schema validation.
- [x] `backend/tests/platform/test_auth.py` — Identity and permissions.
- [x] `backend/tests/platform/test_invites.py` — Invitation security.
- [x] `backend/tests/platform/test_repository.py` — Persistence and conditional writes.
- [x] Local fake repository and domain tests under `backend/tests/platform/`.
- [x] `backend/tests/platform/test_rooms.py` — Room management.
- [x] `backend/tests/platform/test_generation.py` — Generation, fallback and concurrency.

## 2. Files and functions

### 2.1 `backend/domain_port.py`

**Purpose:** Defines the API between my backend platform and Member 3's domain engine so both members can develop independently.

#### `DomainError`

- `__init__(code, message, status=400)`  
  Creates a structured application exception with an error code, message and HTTP status.  
  Lets the HTTP layer translate domain failures into consistent client responses.

#### `DomainPort` (protocol)

- `apply_action(room, actor_id, action, now_ms)`  
  Accepts the current room and an authorized player action.  
  Returns a new candidate room state without writing to the database.

- `deterministic_plan(aggregate, duration)`  
  Builds a predictable party plan from the room's preferences and duration.  
  Provides a backup when AI is disabled or unavailable.

- `generate_plan(aggregate, duration)`  
  Requests a party plan based on aggregated participant preferences.  
  Delegates the actual model invocation and plan validation to Member 3's implementation.

- `finalize_plan(room, generation_id, plan, source, now_ms)`  
  Converts the current planning reservation into a playable party state.  
  Requires the matching generation and a valid plan before progressing to WARMUP.

- `project_room(room, actor_id, now_ms)`  
  Produces the room view intended for the requesting participant.  
  Keeps the internal database record separate from the public response.

#### Other definitions

- `RoomRecord`, `RoomView`, `Action`, `PartyPlan` — Shared type aliases for data exchanged between platform and domain.

### 2.2 `backend/schemas.py`

**Purpose:** Ensures incoming requests have valid fields, types and values before reaching backend services.

#### Request models

| Model | Purpose |
|---|---|
| `CreateRoom` | Validates room name and host display name. |
| `JoinRoom` | Validates display name and invitation token. |
| `Action` | Validates action ID, phase ID, action type and action-specific data. |

Action data covers vibe selection, starting the session, submitting a response, advancing the phase and adding an ornament.

#### Functions

- `parse_body(event)`  
  Parses the request body into a Python dictionary.  
  Rejects malformed or incorrectly structured request bodies.

- `validate_input(schema, data)`  
  Validates the request using the specified Pydantic model.  
  Rejects invalid types, unknown fields and unsupported values before processing.

- `parse_cursor(query)`  
  Reads and validates the optional room version cursor.  
  Supports incremental polling without transferring unchanged room state.

### 2.3 `backend/auth.py`

**Purpose:** Identifies users and enforces private room membership and host permissions.

- `actor_from_claims(event, expected_client_id=None)`  
  Extracts the user subject from trusted API Gateway authorizer claims and checks the client ID and access-token type.  
  Rejects requests missing the required identity or configuration.

- `require_member(room, actor_id)`  
  Checks whether the current user belongs to the requested room.  
  Rejects unauthorized users without revealing private room data.

- `require_host(room, actor_id)`  
  Checks membership and verifies that the user is the room owner.  
  Prevents guests from performing host-only operations.

> Production JWT signature verification belongs to API Gateway, not these Python helpers.

### 2.4 `backend/invites.py`

**Purpose:** Creates secure invitation tokens for private rooms without storing the original token in the database.

- `issue_invite()`  
  Generates a cryptographically random URL-safe invitation token and its SHA-256 digest.  
  Returns the raw token for sharing and the digest for safe persistence.

- `verify_invite(token, digest)`  
  Checks the token and digest formats and compares the calculated digest with the stored value.  
  Uses a constant-time comparison to validate invitations.

### 2.5 `backend/repository.py`

**Purpose:** Provides a consistent storage interface and prevents concurrent room updates from overwriting each other.

#### `RoomRepository` (protocol)

- `get(room_id)`  
  Defines how a room record is retrieved by its ID.  
  Returns the stored room or no record if it does not exist.

- `create(room)`  
  Defines how a room is persisted for the first time.  
  Prevents an existing room ID from being overwritten.

- `replace_if_version(room, expected_version, now_s)`  
  Defines an atomic update that requires the expected room version and valid expiry.  
  Returns whether the conditional update successfully committed.

#### `DynamoRepository` (implementation)

- `__init__(table)`  
  Accepts a DynamoDB table dependency.  
  Allows the same repository implementation to be used with a real table or local AWS simulation.

- `get(room_id)`  
  Retrieves the latest room using a strongly consistent read and normalizes stored integer values.  
  Returns the room dictionary or no record if it is missing.

- `create(room)`  
  Writes a new room using a condition that the room ID does not already exist.  
  Prevents accidental replacement of another room.

- `replace_if_version(room, expected_version, now_s)`  
  Writes the next room version only when the current version matches and the room is still active.  
  Rejects conflicting or expired writes so the caller can reload and retry safely.

### 2.6 `backend/local/fakes.py`

**Purpose:** Allows backend development and testing without real AWS services, frontend integration or Member 3's completed engine.

#### `InMemoryRepository`

- `__init__()`  
  Initializes the in-memory room storage and synchronization lock.  
  Provides an isolated repository for each local test or development session.

- `get(room_id)`  
  Retrieves a copy of the stored room.  
  Prevents callers from modifying persisted state without using a repository operation.

- `create(room)`  
  Inserts a copy of a new room if its ID is not already present.  
  Simulates the database's conditional create behavior.

- `replace_if_version(room, expected_version, now_s)`  
  Updates the stored room only if its version and expiry requirements are satisfied.  
  Simulates concurrent conditional writes using a local lock.

#### `StubDomain`

- `__init__(fail_plan=False)`  
  Configures the fake domain and whether the simulated planner should fail.  
  Tracks generation calls to help verify retry and fallback behavior.

- `deterministic_plan(aggregate, duration)`  
  Returns a fixed local festive plan suitable for the requested duration.  
  Allows fallback behavior to be demonstrated without calling AI.

- `generate_plan(aggregate, duration)`  
  Simulates a planner by returning a sample plan or raising a controlled error.  
  Increments the call counter to check that database retries do not repeat inference.

- `apply_action(room, actor_id, action, now_ms)`  
  Simulates basic game actions, including preference selection, party start and planning recovery.  
  Produces the next candidate state while enforcing the stub's phase and permission rules.

- `_enter_warmup(...)`  
  Internal helper that records the chosen plan and moves the room into WARMUP.  
  Updates phase timing and clears the planning reservation.

- `finalize_plan(room, generation_id, plan, source, now_ms)`  
  Simulates committing a plan for a matching and unexpired generation.  
  Rejects stale generations and transitions the room to WARMUP.

- `project_room(room, actor_id, now_ms)`  
  Produces a simplified participant-facing room view.  
  Lets the platform tests run without the real domain projection.

#### Module functions

- `make_event(actor, route, body=None, ...)`  
  Constructs a simulated API Gateway HTTP API event with test identity claims.  
  Enables local HTTP-handler development without using real Cognito accounts.

> These are local test doubles, not production authentication or game logic.

### 2.7 `backend/rooms.py`

**Purpose:** Manages the complete room lifecycle, including membership, invitations, state versions and authorized actions.

#### Module functions

- `system_clock_ms()`  
  Returns the current server time in milliseconds.  
  Provides a consistent timestamp source for room expiry and phase handling.

#### `RoomService`

- `__init__(repository, domain, clock_ms, sleep, on_reserved)`  
  Injects the storage, domain engine, clock, retry delay and optional generation callback.  
  Makes the service usable with either real or simulated dependencies.

- `_load_active(room_id)`  
  Loads a room and checks that it exists and has not expired.  
  Rejects requests for unavailable or expired rooms.

- `_pause_before_retry()`  
  Waits for a small randomized interval before retrying a conflicting write.  
  Reduces repeated collisions between simultaneous requests.

- `_conflict()`  
  Raises a structured conflict error when safe update attempts have been exhausted.  
  Lets the caller refresh the room and retry when appropriate.

- `create_room(actor_id, data)`  
  Creates the room ID, host membership, invitation digest, initial lobby state and 24-hour expiry.  
  Persists the new record and returns its projected view plus the invitation token.

- `join_room(room_id, actor_id, data)`  
  Validates a new participant's invitation, room phase and capacity, then inserts membership.  
  Allows existing members to reconnect and prevents a seventh participant from joining.

- `read_room(room_id, actor_id, since_version=None)`  
  Verifies membership and returns the current projected room state.  
  Returns a smaller unchanged response when the client's version is already current.

- `mutate_room(room_id, actor_id, action)`  
  Revalidates membership and phase, delegates the action to the domain and commits only real state changes.  
  Retries version conflicts and invokes the generation callback only after winning a planning reservation.

### 2.8 `backend/generation_service.py`

**Purpose:** Safely coordinates AI party planning, deterministic fallback and concurrent room updates.

**Status:** Code provided in the latest implementation step; local test confirmation pending.

#### `GenerationService`

- `__init__(repository, domain, clock_ms, sleep, enabled=True)`  
  Injects the repository, domain, clock, retry delay and AI feature flag.  
  Allows generation to run independently of actual Bedrock availability.

- `_load_reserved(room_id, generation_id)`  
  Retrieves the active room and checks its phase and matching generation ID.  
  Returns no reservation if the room is missing, expired or has already progressed.

- `run_reserved_plan(room_id, generation_id)`  
  Invokes the planner using aggregated preferences and duration for an active reservation.  
  Chooses a deterministic fallback when the provider fails, is disabled or returns no plan.

- `commit_plan_if_current(room_id, generation_id, plan, source)`  
  Rechecks the reservation and uses conditional writes to commit WARMUP, or performs deadline recovery.  
  Retries database conflicts without repeating AI inference and ignores obsolete results.

### 2.9 `backend/app.py`

- `handler` and `get_production_service` handle Lambda events and construct the real DynamoDB and domain dependencies.
- `create_handler` and `build_service` wire injected dependencies for local HTTP and tests.
- `_handle`, `dispatch`, `extract_room_id` and `validated_body` enforce the API boundary and select a service operation.
- `get_request_id`, `respond` and `handle_error` normalize responses and keep internal errors private.

### 2.10 `backend/local/server.py`

- `create_local_handler` runs the real domain engine with in-memory rooms and deterministic planning.
- `resolve_route` and `build_event` translate loopback requests into HTTP API events with demo identities.
- `LocalRequestHandler` checks origins and request limits. `create_server` and `main` start the loopback listener.

### 2.11 `tools/staging_smoke.py`

- `login` signs in test accounts with SRP and optionally confirms registration.
- `play` exercises both players through COMPLETE. `main` compares the result with a consistent DynamoDB read.

## 3. Functionality checklist

- [x] Shared backend/domain interface.
- [x] Strict request and action validation.
- [x] Identity extraction from trusted authorizer claims.
- [x] Room membership checks.
- [x] Host-only permission checks.
- [x] Secure invitation generation and verification.
- [x] Room creation and membership.
- [x] Returning participant reconnection.
- [x] Room capacity limit of six participants.
- [x] Automatic room expiry enforcement.
- [x] Version-based room polling.
- [x] Versioned conditional storage writes.
- [x] Protection against stale phase actions.
- [x] Bounded database conflict retries.
- [x] Local development with mock dependencies.
- [x] Planning reservation on party start.
- [x] Confirm AI orchestration and fallback tests.
- [x] Confirm expired generation and late-response recovery tests.
- [x] Confirm no repeat AI inference on database conflicts.

## 4. Release checklist

- [x] `backend/app.py` — HTTP API and Lambda entry point.
- [x] Integrate Member 3's real `DomainPort` implementation.
- [x] Verify deployment dependencies in `backend/requirements.txt` and development requirements.
- [x] `infra/template.yaml` — SAM infrastructure for Lambda, API Gateway, Cognito, DynamoDB and IAM.
- [x] `.github/workflows/checks.yml` — Automated CI checks.
- [x] `docs/deployment.md` — Deployment and teardown instructions.
- [x] `docs/integration-results.md` — End-to-end test and staging results.
- [x] Deploy the original staging stack and check JWT rejection and CORS.
- [x] Verify Groq with two live profiles and the two-user staging test through COMPLETE.
- [x] Store the Groq key as a SecureString and verify the deployed planner source.
- [ ] Verify hosted CORS and run a three-player browser game.
- [ ] Optional follow-up if Bedrock is needed — resolve model authorization and retest.
- [ ] Connect Member 1's frontend to the deployed API.

## 5. Run all platform tests

```bash
cd ~/Desktop/JingleVerse
source .venv/bin/activate
PYTHONPATH="$PWD/backend" python -m pytest --rootdir="$PWD" backend/tests/platform -v
```

---
