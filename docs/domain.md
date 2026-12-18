# JingleVerse Domain & AI Documentation

**Owner:** Member 3 — Deepak Kannan (`feature/domain`)

## 1. Architecture Summary

The domain package under `backend/domain/` is pure Python 3.12 logic implementing `backend/domain_port.py`:

- `catalog.json` / `catalog.py`: Curated warm-up polls, verified Emoji Decoding & Christmas Trivia packs, ornament prompts, and key-free planner summaries.
- `planner.py`: Preference aggregation, deterministic baseline selection, and strict schema/catalog validation for AI responses.
- `engine.py`: Pure, immutable state transitions (`LOBBY -> PLANNING -> WARMUP -> QUIZ_QUESTION -> QUIZ_REVEAL -> ORNAMENTS -> COMPLETE`), deadline enforcement, single scoring (`scoredPhaseIds`), and consent-checked ornaments.
- `projection.py`: Allowlisted per-viewer `RoomView` projection suppressing `inviteHash`, `generation` internals, pre-reveal answer keys, other players' choices, and unshared ornament text.
- `groq_provider.py` selects catalog IDs using strict structured output. The eligible tones are tied for the highest vibe count. Short games use one question and standard games use one or two. The planner validates the selection before the engine accepts it.
- `provider.py` / `adapter.py`: Lazy Bedrock Runtime `Converse` client (`1` SDK attempt, `3s` connect / `8s` read timeout) plus `FakePlannerProvider` and `build_domain()`.

## 2. Planner Preference Profile Comparison

| Profile | Aggregate Vibes | Duration | Deterministic Plan | Notes |
|---|---|---|---|---|
| Cozy Group | `cozy: 2, playful: 1, competitive: 0` | `short` | `festive_traditions_poll` + `winter_easy` (1 question) + `wish_for_friends` | Starts with an easy Emoji Decoding puzzle and gentle wish prompt. |
| Playful Group | `cozy: 0, playful: 2, competitive: 1` | `standard` | `playful_party_poll` + `emoji_decode_christmas` (2 questions) + `favorite_memory_wish` | Focuses on lighthearted holiday emoji puzzles. |
| Competitive Group | `cozy: 0, playful: 1, competitive: 2` | `standard` | `competitive_warm_poll` + `christmas_trivia_medium` (2 questions) + `celebrate_group` | Selects medium-difficulty Christmas trivia. |

Groq is the verified staging provider. Bedrock remains optional. Both paths use the same catalog validator. If the provider fails, the deterministic planner selects activities locally.

## 3. Running Domain Tests & Simulation Harness

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend/tests/domain -v
python backend/domain_harness.py
```

## 4. Known Limitations

- Spin the Bottle prompts are curated in `catalog.json` (`spinPrompts`), while the live MVP API contract (`contracts/room-record.schema.json` and `backend/schemas.py`) freezes the 7 core phases and 5 actions; Spin state transitions are deferred until a shared contract revision.
- If the host disconnects before pressing `start` in `LOBBY`, guests cannot start the room; once started, any eligible member can advance expired phases via server deadlines.