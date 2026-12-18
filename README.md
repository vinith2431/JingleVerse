# JingleVerse

Host a private Christmas party for two to six people. Guests vote on the mood, answer a warmup and short quiz, then decorate a shared tree. A server-side game engine controls deadlines and scoring. The optional Amazon Bedrock planner chooses activities from a curated catalog. A deterministic planner handles offline play and provider failures.

## What works in this snapshot

The API runs a full party locally. The React screens are a prototype with simulated login and room data. Launching the UI alone does not exercise the API. Use the HTTP tests or staging check below to verify gameplay.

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

Open http://localhost:5173. The local API uses X-Demo-User with user-001 through user-006. It binds to loopback, loses rooms on restart and never calls Bedrock. Never expose this demo identity mechanism publicly.

## Architecture and release

- [Architecture and access boundaries](docs/architecture.md)
- [API contract and polling](docs/api-contract.md)
- [Deployment and staging checks](docs/deployment.md)
- [Test evidence and remaining checks](docs/integration-results.md)
- [Game engine](docs/domain.md)

Neha owns the web client, Vinith the platform and deployment, and Deepak the game engine and planner.
