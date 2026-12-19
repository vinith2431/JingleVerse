# JingleVerse rooms

This is a standalone copy based on the supplied web integration. Use a new room for this version. The previous sequential API remains in the backend for compatibility. Old invitation URLs do not open the new rooms. Earlier staging results and deployment notes describe the previous version.

## Local demo
Install the Python dependencies from backend/requirements.txt and requirements-dev.txt in a virtual environment, then run npm ci in frontend. From the project root run PYTHONPATH=backend python -m local.server and in another terminal npm --prefix frontend run dev -- --mode demo. Open http://localhost:5173 in separate tabs with different demo identities. The local database disappears on restart. The production build requires Cognito.

## Testing
Run PYTHONPATH=backend python -m pytest backend/tests -q. With local servers stopped, install playwright and Chromium and run python tools/check_channels.py. This launches the offline application and tests independent navigation, late joining, moderation, game state, voting and mobile layout. The old staging smoke tool tests only the older sequential API.

## Rooms
A code is a private invitation. Treat it like a secret. Share only the eight characters displayed in the sidebar. Any signed-in guest with the code can enter until the host locks the room or it fills. Membership and the last visited channel persist across tabs. Presence is approximate. Members show as active for 50 seconds after a heartbeat. Guests can leave. Transfer hosting before leaving if another player should manage the room. Removed accounts cannot rejoin that room. Members see the most recent 50 chat messages. Avoid personal information. The service expires rooms after 24 hours and DynamoDB TTL deletion is asynchronous.

Each channel uses /room/CODE/channel. One browser tab per identity is recommended. A room has up to 24 members, one shared board and poll, a personal trivia run per member, one editable tree ornament per member and a common leaderboard. Suggestions send aggregate vibe counts and catalog data to Groq when configured, with a catalog fallback. Visible pages poll every 3–4 seconds. The existing staging gateway throttle is shared across all rooms. Large groups and many rooms have not been load-tested.

## Staging
Run bash deploy-channels.sh in this extracted copy using the existing jingleverse profile and Python environment. Requires Docker, AWS SAM, AWS CLI and boto3 with CRT. It checks the account and stack, builds the Python Lambda, previews the staging update, and publishes the included frontend build to the existing Amplify app after backend success. Review the change set. Decline unexpected changes, deletion or replacement. It keeps the existing Cognito pool, DynamoDB table and Groq parameter. Usage can consume credits. The deployment does not update GitHub.

For source control, changes.patch targets the unmodified web-integration commit a7211a4 before earlier UI patches. Use git apply --check before applying it on a new branch. The packaged site.zip is built from the included frontend. Rebuild site.zip from the contents of frontend/dist after any further edits.

## Festival activities

Players choose their own pages. Leaving a page does not withdraw a player from an ongoing round. Use the leader or host cancel control if someone leaves mid-game. Spin the Bottle allows passing. Santa’s List rewards guessing the most popular answer. Most Likely To is just for fun. Write a caption for the snowy cabin, or take turns telling two truths and one fib. For meaningful votes invite at least three players. Each activity has one shared round per room, except trivia which is individual.

Trivia draws from 32 questions. Short, standard and long runs have 1, 2 and 4 questions respectively. The server allows 25 seconds per question. Correct answers earn 100 plus up to 50 for speed. The final question of a multi-question run has a 200-point base. Three consecutive correct answers double base points until a miss. Hosts can split four to six members into two teams. Team totals combine members' current points.

Everyone in the room can read tree wishes. Sharing a wish in the gallery and enabling names on exported cards require separate opt-ins. PNG cards are drawn in the browser. Treat screenshots as private. Santa uses the browser speech service when available and the host can request a greeting based on aggregate preferences. Local mode uses the catalog. The new live Groq greeting needs verification on staging.

## Staging acceptance
Create a new room with a fresh code. Join from another browser with a second Cognito account. Verify live messages, change channels independently, play a round and check the shared scores. Request a suggestion and check the Santa source label. Test refresh and download an anonymous postcard. Confirm the host can lock a room. Avoid publishing codes or account information in screenshots.
