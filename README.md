# JingleVerse Festival 1.1

New in 1.1 — Secret Santa, Ask Santa, music, group portraits, story recaps and a host dashboard.

Start with [CHANNELS.md](CHANNELS.md) for deployment, testing and independent room activities. The notes below cover the older sequential version.

## Legacy mode

Host a private Christmas party for two to six people. Guests vote on the mood, answer a warmup and short quiz, then decorate a shared tree. A server-side game engine controls deadlines and scoring. On AWS staging, Lambda calls Groq (GPT-OSS 20B) to choose activities from a curated catalog based on group preferences. A deterministic planner handles offline play and provider failures.

## What works in this snapshot

Two authenticated players completed a staging game with Groq, matching scores, shared ornaments and verified DynamoDB persistence. See the [test record](docs/integration-results.md). The API also runs a full party locally. The React screens are a prototype with simulated login and room data. Launching the UI alone does not exercise the API. Use the HTTP tests or staging check below to verify gameplay.

## Local setup

Use Python 3.12, uv, Node 24 and npm. From the repository root on Linux or macOS:

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r backend/requirements.txt -r requirements-dev.txt
PYTHONPATH=backend python -m pytest backend/tests -q
PYTHONPATH=backend python -m local.server
```

In another terminal:

```bash
curl -fsS http://127.0.0.1:8000/health
cd frontend
npm ci
npm run build
npm run dev
```

Open http://localhost:5173. The local API uses X-Demo-User with user-001 through user-006. It binds to loopback, loses rooms on restart and uses the offline planner. Never expose this demo identity mechanism publicly.

## Architecture and release

- [Architecture and access boundaries](docs/architecture.md)
- [API contract and polling](docs/api-contract.md)
- [Deployment and staging checks](docs/deployment.md)
- [Test evidence and remaining checks](docs/integration-results.md)
- [Game engine](docs/domain.md)

Neha owns the web client, Vinith the platform and deployment, and Deepak the game engine and planner.
