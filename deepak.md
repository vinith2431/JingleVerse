# JingleVerse — Deepak's Domain & AI Checklist

**Member 3:** Deepak Kannan (`deepak0kannan`)  
**Role:** Party domain, activity catalog, Santa AI planner, game rules and viewer privacy  
**Branch:** `feature/domain`  
**Repository:** [JingleVerse](https://github.com/vinith2431/JingleVerse)

## 1. File checklist

### Contract and fixture files

- [x] `contracts/actions.schema.json` — Action JSON Schema (`set_vibe`, `start`, `respond`, `advance`, `add_ornament`).
- [x] `contracts/fixtures/planning.json` — `PLANNING` `RoomView` fixture.
- [x] `contracts/fixtures/warmup.json` — `WARMUP` `RoomView` fixture (aggregate counts only after viewer responds, no answer keys).
- [x] `contracts/fixtures/quiz-question.json` — `QUIZ_QUESTION` `RoomView` fixture (no `correctIndex` or `explanation`).
- [x] `contracts/fixtures/quiz-reveal.json` — `QUIZ_REVEAL` `RoomView` fixture (answer reveal, explanation, tied scores).
- [x] `contracts/fixtures/ornaments.json` — `ORNAMENTS` `RoomView` fixture (blank ornament and opted-in wish).
- [x] `contracts/fixtures/complete.json` — `COMPLETE` `RoomView` fixture (final shared tree and scores).

### Domain and documentation files

- [x] `backend/domain/__init__.py` — Side-effect-free package marker.
- [x] `backend/domain/catalog.json` — Curated warm-up polls, Emoji Decoding & Christmas Trivia packs, ornament prompts, and Spin prompts.
- [x] `backend/domain/catalog.py` — Catalog loader, validator, resolvers, and key-free planner summary builder.
- [x] `docs/catalog-verification.md` — Factual verification notes for all catalog questions, puzzles, and safe prompts.
- [ ] `backend/domain/planner.py` — Vibe aggregation, deterministic planner, plan validator, and AI plan orchestration.
- [ ] `backend/domain/engine.py` — Pure state transitions, deadlines, single scoring, and ornament rules.
- [ ] `backend/domain/projection.py` — Allowlisted per-actor `RoomView` projection and answer redaction.
- [ ] `backend/domain/provider.py` — Amazon Bedrock `Converse` planner adapter and fake provider.
- [ ] `backend/domain/adapter.py` — `build_domain(provider, catalog)` implementing `DomainPort`.
- [ ] `backend/domain_harness.py` — Offline three-player CLI/simulation scenario runner.
- [ ] `docs/domain.md` — Domain architecture, planner profile comparisons, and measured test summary.

### Test files

- [x] `backend/tests/domain/test_catalog.py` — Catalog validation, pack resolution, key-free summary, and invalid-input tests (`7 passed`).
- [ ] `backend/tests/domain/test_planner.py` — Aggregation, ties, deterministic baseline, and invalid AI output tests.
- [ ] `backend/tests/domain/test_engine.py` — Phase transitions, deadlines, idempotency, single scoring, and fallback recovery tests.
- [ ] `backend/tests/domain/test_projection.py` — Pre-reveal key redaction, privacy, and time-sensitive permissions tests.

## 2. Completed files and functions

### 2.1 `contracts/actions.schema.json`

**Purpose:** Defines the JSON Schema (draft 2020-12) for client room commands matching `backend/schemas.py`.

- Enforces `actionId` UUID format, integer `phaseId >= 1`, `additionalProperties: false`, and strict `data` payloads per action type:
  - `set_vibe`: `vibe` in `["cozy", "playful", "competitive"]`.
  - `start`: `duration` in `["short", "standard"]`.
  - `respond`: integer `optionIndex >= 0`.
  - `advance`: empty object `{}`.
  - `add_ornament`: `color` in `["gold", "red", "green", "blue", "silver"]`, boolean `shareText`, optional `text` (`<= 100` chars), rejecting `text` when `shareText` is `false`.

### 2.2 `contracts/fixtures/*.json`

**Purpose:** Provides canonical `RoomView` snapshots across `PLANNING`, `WARMUP`, `QUIZ_QUESTION`, `QUIZ_REVEAL`, `ORNAMENTS`, and `COMPLETE` for frontend/backend alignment.

- `warmup.json` exposes `reveal.counts` only after response with no `correctIndex` or `explanation`.
- `quiz-question.json` demonstrates Emoji Decoding with `reveal: null` and zero leaked answer keys.
- `quiz-reveal.json` demonstrates host `canAdvance: true`, `reveal.correctIndex`, `explanation`, and tied scores ordered by `memberId`.
- `ornaments.json` and `complete.json` verify both blank (`sharedText: null`) and opted-in ornaments.

### 2.3 `backend/domain/catalog.json`

**Purpose:** Stores curated, verified party activities with stable IDs so no factual quiz answers are invented by AI at runtime.

- **Tones & Colors:** `cozy`, `playful`, `competitive`; ornament colors `gold`, `red`, `green`, `blue`, `silver`.
- **Warm-ups (3):** `festive_traditions_poll`, `playful_party_poll`, `competitive_warm_poll`.
- **Question Packs (4 packs, 12 verified questions total):**
  - `winter_easy` (`emoji_decoding`, easy, cozy) — 3 items (`emoji_home_alone`, `winter_season_cycle`, `winter_snow_crystals`).
  - `emoji_decode_christmas` (`emoji_decoding`, easy, playful) — 3 items (`emoji_polar_express`, `emoji_rudolph`, `emoji_frosty`).
  - `christmas_trivia_basic` (`trivia`, easy, cozy) — 3 items (`trivia_carol_author`, `trivia_december_date`, `trivia_jingle_bells_vehicle`).
  - `christmas_trivia_medium` (`trivia`, medium, competitive) — 3 items (`trivia_tchaikovsky_ballet`, `trivia_twelve_days_first`, `trivia_reindeer_count_poem`).
- **Ornament Prompts (3):** `wish_for_friends`, `favorite_memory_wish`, `celebrate_group`.
- **Spin Prompts (6):** Safe `truth`, `dare`, and `challenge` prompts (`spinPrompts`) for optional Spin the Bottle support.

### 2.4 `backend/domain/catalog.py`

**Purpose:** Loads, validates, and resolves curated catalog items while keeping answer keys isolated from AI prompts.

- `load_catalog(path=None)`  
  Reads `catalog.json` (or a custom test path) and runs `validate_catalog()`, raising `DomainError("INVALID_INPUT", ..., 400)` on missing/malformed JSON.

- `validate_catalog(data)`  
  Enforces allowed tones and ornament colors, unique IDs across warm-ups, packs, questions, ornament prompts, and spin prompts, distinct non-empty options, at least `2` questions per pack (`short=1`, `standard=2`), integer `correctIndex` (rejecting booleans) within bounds, and non-empty explanations.

- `resolve_warmup(catalog, warmup_id)`  
  Returns a deep copy of the requested warm-up poll or raises `DomainError` if unknown.

- `resolve_pack(catalog, pack_id, count)`  
  Validates positive integer `count`, verifies `pack_id` exists and has sufficient questions, and returns a deep copy sliced to `questions[:count]`.

- `resolve_ornament_prompt(catalog, prompt_id)`  
  Returns a deep copy of the requested ornament prompt or raises `DomainError` if unknown.

- `resolve_spin_prompt(catalog, prompt_id)`  
  Returns a deep copy of the requested Spin prompt or raises `DomainError` if unknown.

- `catalog_summary_for_planner(catalog)`  
  Builds a stripped catalog metadata summary containing IDs, titles, tones, categories, difficulties, and descriptions with zero `correctIndex` or `explanation` fields.

### 2.5 `docs/catalog-verification.md`

**Purpose:** Documents factual verification for all 12 Emoji Decoding / Christmas Trivia items, ungraded warm-up polls, ornament consent rules, and Spin prompt safety checks.

## 3. Functionality checklist

- [x] Action JSON Schema aligned with `backend/schemas.py`.
- [x] Six phase `RoomView` fixtures with pre-reveal answer privacy verified.
- [x] Curated Emoji Decoding and Christmas Trivia packs (supports `short` and `standard` durations).
- [x] Strict catalog validation (unique IDs, distinct options, integer `correctIndex` bounds, pack capacity).
- [x] Key-free catalog summary for safe AI planner inputs.
- [x] Catalog verification documentation (`docs/catalog-verification.md`).
- [ ] Vibe aggregation and deterministic baseline planner (`planner.py`).
- [ ] Strict AI plan validation and fallback error handling (`planner.py`).
- [ ] Pure state machine across all 7 phases (`engine.py`).
- [ ] Single scoring (`scoredPhaseIds`), immutable answer slots, and deadline recovery (`engine.py`).
- [ ] Allowlisted per-viewer `RoomView` projection (`projection.py`).
- [ ] Bedrock `Converse` provider and fake provider test suite (`provider.py`).
- [ ] `DomainPort` adapter (`adapter.py`) and 3-player offline simulation (`domain_harness.py`).
- [ ] Integration with Member 2's `RoomService` and `GenerationService`.

## 4. Remaining files and work

- [x] Merge `origin/feature/platform` into `feature/domain` (brings in `contracts/room-record.schema.json`, `docs/api-contract.md`, and `jsonschema` in `requirements-dev.txt`).
- [ ] Implement `backend/domain/planner.py` and `backend/tests/domain/test_planner.py`.
- [ ] Implement `backend/domain/engine.py` and `backend/tests/domain/test_engine.py`.
- [ ] Implement `backend/domain/projection.py` and `backend/tests/domain/test_projection.py`.
- [ ] Implement `backend/domain/provider.py` and `backend/domain/adapter.py`.
- [ ] Implement `backend/domain_harness.py` (`run_scenario()`).
- [ ] Complete Gate A (domain + platform HTTP tests) and Gate D (Bedrock or labelled fallback).
- [ ] Document planner comparisons and measured domain test results in `docs/domain.md`.

## 5. Run all domain tests

```powershell
cd C:\Users\07dee\OneDrive\Documents\AWS_hack\JingleVerse
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "backend"
python -m pytest backend/tests/domain -v
```
