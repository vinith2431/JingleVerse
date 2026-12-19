# JingleVerse

**Every group gets its own Christmas celebration.**

JingleVerse is a private, browser-based multiplayer Christmas party platform built for **Winter Hacks 2026**. Invite friends into a shared cabin, pick your group vibe (**cozy**, **playful**, or **competitive**), play synchronized festive games together, snap an avatar-only group photo, and decorate a shared digital Christmas tree.

**Live App:** [https://main.d3hj5avomc832d.amplifyapp.com](https://main.d3hj5avomc832d.amplifyapp.com)

> **Security note:** Create a new private room from the app to invite friends. Live private invite links (`#r=...&t=...`) are intentionally excluded from this repository.

---

## Live Screenshots

### Cabin Lounge & Vibe Selector
Private room lounge with live member presence, **Cozy / Playful / Competitive** vibe picker, cabin fireplace scene, customizable avatars, Santa welcome card, and room chat.

![JingleVerse Lounge](docs/screenshots/lounge.jpg)

### Spin the Bottle (Synchronized Multiplayer)
Real-time synchronized **Spin the Bottle** round (`• Synced`) with safe, curated Christmas truth/dare/challenge prompts and zero-penalty **Pass** support.

![JingleVerse Spin the Bottle](docs/screenshots/spin-the-bottle.jpg)

### Snow Together — Opt-In Photo Booth
Avatar-only group keepsake card (**Save group PNG**) — no camera, names, or private wishes included.

![JingleVerse Photo Booth](docs/screenshots/photo-booth.jpg)

---

## System Architecture

![JingleVerse System Architecture](docs/architecture.png)

*(Vector source available at [docs/architecture.svg](docs/architecture.svg).)*

### Core Stack

| Layer | Technology |
|---|---|
| Frontend & Hosting | React, TypeScript, Vite, React Router — **AWS Amplify Hosting** |
| Identity | **Amazon Cognito** User Pool (LITE tier, email login, SRP auth, public app client) |
| API & Compute | **API Gateway HTTP API** (Payload v2, JWT authorizer) + **AWS Lambda** (Python 3.12, 25s timeout) |
| Validation | Pydantic `2.14.4` (strict models, `extra="forbid"`) |
| Persistence | **Amazon DynamoDB** (`PAY_PER_REQUEST`, PK `roomId`, conditional CAS writes, 24h TTL) |
| AI Planner | **Groq** (live-tested on deployed app) / **Amazon Bedrock Converse** (`boto3==1.45.2`) + deterministic Python fallback |
| Observability | **Amazon CloudWatch Logs** (7-day retention; sanitized `request_id`, `status`, `duration_ms` only) |
| Infrastructure | AWS SAM / CloudFormation (`infra/template.yaml`, `infra/foundation.yaml`, `backend/Makefile`) |

---

## Features

* **Private Invite Rooms:** Authenticated rooms with hashed bearer invite tokens (`SHA-256` + constant-time verify), outsider protection (`404 ROOM_NOT_FOUND`), and 24-hour room expiry.
* **Vibe-Driven Party Planner:** Aggregates group vibes (`cozy`, `playful`, `competitive`) to select curated festive rounds — sending **zero PII or answer keys** to the AI model, with automatic deterministic fallback on failure/timeout/invalid JSON.
* **Synchronized Multiplayer Activities:**
  * Curated **Warm-up Polls**, **Emoji Decoding**, and **Christmas Trivia** (core engine on `feature/domain`: 3 warm-ups, 4 packs / 12 verified questions, 3 ornament prompts, 6 safe Spin prompts).
  * Live **Spin the Bottle** with synchronized target selection and zero-penalty pass/skip.
  * **Photo Booth** (`Save group PNG` with opted-in avatars only — no camera required).
  * Shared **Digital Christmas Tree** with optional, opt-in wish text.
  * Additional cabin channels visible in the live deployed app: *Ask Santa*, *Secret Santa*, *Music lounge*, *Santa's List*, *Two Truths & a Fib*, *Caption the Cabin*, *Most Likely To*, *Tic-tac-toe*, and *Recap & awards*.
* **Fair Play & Anti-Cheat (Core Engine):** Server-authoritative deadlines, immutable answer slots, pre-reveal redaction of `correctIndex` and `explanation`, single-scoring guard (`scoredPhaseIds`), and optimistic concurrency control (DynamoDB CAS).

---

## Core API Endpoints (Cognito Access JWT Required)

| Method & Path | Purpose |
|---|---|
| `POST /rooms` | Create a private room (`201`, returns room + one-time `inviteToken`) |
| `POST /rooms/{roomId}/join` | Join a room with an invite token (existing members reconnect) |
| `GET /rooms/{roomId}?sinceVersion=N` | Fetch viewer-projected `RoomView` (supports unchanged polling shortcut) |
| `POST /rooms/{roomId}/actions` | Execute an authorized phase-guarded action (`set_vibe`, `start`, `respond`, `advance`, `add_ornament`) |

### Core Room Lifecycle
`LOBBY → PLANNING (15s) → WARMUP (30s) → QUIZ_QUESTION (30s) → QUIZ_REVEAL (8s, 3s host min) → ORNAMENTS (60s) → COMPLETE`

---

## Security & Privacy Highlights

* **Zero client-trusted actor IDs:** Derived strictly from verified Cognito access JWT claims (`token_use=access`, `client_id`, `sub`).
* **Pre-reveal answer redaction:** Allowlisted `RoomView` strips `inviteHash`, `generation` internals, future questions, `correctIndex`, `explanation`, and other players' choices.
* **Explicit consent:** Ornament wish text defaults off and is suppressed if `shareText` is `false`; Photo Booth captures opted-in avatars only (no camera access).
* **Safe AI boundary:** Only aggregate vibe counts, room size, duration, and key-free catalog metadata are sent to the planner; invalid responses fall back deterministically.
* **Cost & concurrency protection:** Conditional DynamoDB writes (up to 4 retries), single planning reservation (`generationId`), single inference call outside retry loops, and `Cache-Control: no-store`.

---

## Testing & Verification

| Check | Status | Details |
|---|---|---|
| Live multiplayer testing | **Done** | Tested live across 3 real users on the deployed Amplify app (see screenshots above). |
| Live Groq AI responses | **Done** | Verified live AI responses on the deployed stack. |
| Mobile testing on actual phones | **Done** | Verified responsive usability on real mobile devices. |
| Combined backend unit & integration tests | **Passed** | `161 passed in 4.95s` (`130` platform + `31` domain tests on `feature/domain`). |
| Offline 3-player domain harness | **Passed** | `backend/domain_harness.py` passes both mock AI and timeout fallback runs. |
| Production SAM Lambda build | **Passed** | `sam build --template-file infra/template.yaml --use-container` succeeded (reported by Member 2). |

---

## Local Development & Verification

### Backend tests & 3-player simulation harness
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt -r requirements-dev.txt
$env:PYTHONPATH = "backend"

# Run all platform + domain tests (161 tests)
python -m pytest backend/tests -q

# Run offline 3-player simulation (mock AI + deterministic fallback)
python backend/domain_harness.py
```

### Validate & build the AWS Lambda package
```bash
sam validate --template-file infra/template.yaml --lint
sam build --template-file infra/template.yaml --use-container
```

---

## Team & Contributions

| Member | Role | Key Ownership |
|---|---|---|
| **Neha .S** (Member 1) | Frontend & Hosting | React/Vite UI, landing page, live party cabin channels, responsive styles, Amplify Hosting |
| **Vinith Tiwari** (Member 2) | Backend Platform & AWS Infra | `app.py`, `auth.py`, `rooms.py`, `repository.py`, `schemas.py`, `invites.py`, `generation_service.py`, `domain_port.py`, `infra/template.yaml`, `backend/Makefile`, 130 platform tests |
| **Deepak Kannan** (Member 3) | Domain Engine, Catalog & AI Planner | `backend/domain/` (`catalog`, `planner`, `engine`, `projection`, `provider`, `adapter`), `domain_harness.py`, `contracts/actions.schema.json` + 6 phase fixtures, 31 domain tests, `docs/catalog-verification.md`, `docs/domain.md` |

### Project Documentation
* [docs/api-contract.md](docs/api-contract.md) — HTTP API & contract rules
* [docs/domain.md](docs/domain.md) — Domain architecture, planner profile comparisons & limitations
* [docs/catalog-verification.md](docs/catalog-verification.md) — Fact-check & safety review for curated activities
* [vinith.md](vinith.md) — Member 2 backend checklist
* [deepak.md](deepak.md) — Member 3 domain checklist

---

## Repository Hygiene Note

Before making the final public submission, ensure all teammates' latest deployed frontend and backend commits (including Groq integration and extra cabin channels) are merged into `main`, and verify no secrets or live private invite URLs exist in Git history or demo recordings.
