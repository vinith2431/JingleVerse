# JingleVerse API Contract

Owner: Vinith Tiwari — Member 2

## Architecture

React frontend → API Gateway → AWS Lambda → RoomService
→ Domain Engine → DynamoDB

## Authentication

All production routes require a Cognito access token.

```http
Authorization: Bearer <access-token>
Content-Type: application/json
```

The backend derives user identity from verified claims.
Clients must never supply their own user ID or host ID.

## 1. Create Room

POST /rooms

Creates a private Christmas party room.

### Request

```json
{
  "name": "Christmas Party",
  "displayName": "Vinith"
}
```

### Success

HTTP 201

- ok
- room
- inviteToken

The invite token must be kept private.

## 2. Join Room

POST /rooms/{roomId}/join

### Request

```json
{
  "displayName": "Snowman",
  "inviteToken": "<invite-token>"
}
```

### Success

HTTP 200

- ok
- room

## 3. Get Room

GET /rooms/{roomId}

Optional incremental polling:

GET /rooms/{roomId}?sinceVersion=3

### Unchanged response

```json
{
  "ok": true,
  "changed": false,
  "version": 3,
  "serverNowMs": 1797500020000
}
```

### Changed response

- ok
- changed
- room

Frontend polling interval is 2 seconds.

## 4. Perform Action

POST /rooms/{roomId}/actions

### Request

```json
{
  "actionId": "550e8400-e29b-41d4-a716-446655440001",
  "phaseId": 1,
  "type": "set_vibe",
  "data": {
    "vibe": "cozy"
  }
}
```

### Supported actions

| Action | Purpose |
|---|---|
| set_vibe | Select party preference |
| start | Start the party |
| respond | Submit a response |
| advance | Advance an eligible phase |
| add_ornament | Decorate the Christmas tree |

## Party Lifecycle

1. LOBBY
2. PLANNING
3. WARMUP
4. QUIZ_QUESTION
5. QUIZ_REVEAL
6. ORNAMENTS
7. COMPLETE

## Error Format

```json
{
  "ok": false,
  "error": {
    "code": "STALE_PHASE",
    "message": "The party has moved to another phase."
  },
  "requestId": "fixture-request-001"
}
```

## HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Room created |
| 400 | Invalid request |
| 401 | Authentication required |
| 403 | Permission denied |
| 404 | Resource unavailable |
| 409 | State conflict |
| 500 | Internal server error |

## Security Rules

- Validate all incoming requests.
- Never expose invite hashes.
- Never expose future quiz answers.
- Never trust client-supplied identity.
- Enforce host-only operations.
- Enforce room membership.
- Prevent duplicate action processing.
- Reject stale phase actions.
- Never commit AWS credentials.
- Never expose internal room records to clients.

## Concurrency

- Use optimistic concurrency control.
- Increment the room version after successful mutations.
- Use DynamoDB conditional writes.
- Retry eligible write conflicts.
- Preserve action IDs during retries.

## AI Generation

- When a plan is present, `room.plan.source` is `groq`, `bedrock` or `fallback`. Before planning completes, `room.plan` can be null.
- Staging uses Groq. The client should render all three sources using the same fields.
- Use deterministic fallback when generation fails.
- Validate generated content.
- Prevent duplicate generation reservations.

## Room Constraints

- Minimum players to start: 2
- Maximum players: 6
- Room lifetime: 24 hours

## Contract Ownership

### Member 1 — Frontend

- contracts/room-view.schema.json
- contracts/fixtures/lobby-host.json
- contracts/fixtures/lobby-guest.json

### Member 2 — Platform

- contracts/room-record.schema.json
- contracts/errors.schema.json
- contracts/fixtures/internal-room.json
- contracts/fixtures/stale-phase-error.json
- docs/api-contract.md

### Member 3 — Domain

- contracts/actions.schema.json
- contracts/fixtures/planning.json
- contracts/fixtures/warmup.json
- contracts/fixtures/quiz-question.json
- contracts/fixtures/quiz-reveal.json
- contracts/fixtures/ornaments.json
- contracts/fixtures/complete.json

## Collaboration Rules

- Discuss contract changes before merging.
- Preserve agreed field names.
- Update fixtures whenever schemas change.
- Run tests before pushing.
- Request review from affected team members.

## Timed polling and local development

Send the last stored version as sinceVersion. In LOBBY and COMPLETE the server can return changed=false. While a deadline exists the server returns changed=true and a fresh room even if the version matches. Replace the cached view on every changed=true response. A matching version is not a reason to ignore it.

Use serverNowMs and phaseEndsAtMs for countdowns. Honor the refreshed canAdvance, canRespond and canAddOrnament flags. When permitted, submit advance with the current phaseId and empty data. On STALE_PHASE fetch the latest view. Never increment phaseId locally.

Only on the loopback server, send X-Demo-User with user-001 through user-006 instead of a bearer token. The AWS API requires a Cognito access token. GET /health is local only.
