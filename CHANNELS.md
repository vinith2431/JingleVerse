# JingleVerse Festival 1.1

This release extends the channel version of v1.0.0. It leaves the original sequential game API in place. Existing channel rooms initialize new fields on demand.

## Hosting a party

- Use **Host controls** to see active members by channel, participation, rounds and tree activity. Presence is approximate. Publish pins a message across channels. The last five appear in Host notices. Publish an empty message to clear them.
- In **Secret Santa**, have at least three members join. The host draws once. Each giver receives only their own recipient in API responses. Members can hide the name on screen. This is server-side privacy, not end-to-end encryption. A participant leaving the room cancels the draw. The host can reset signups. Assignments expire with the room, so arrange exchanges within 24 hours.
- In **Music lounge**, the host starts, pauses or changes one of three synthesized tracks. Each guest presses Listen along to enable local audio. A browser aligns the loop to a server timestamp. Expect a few seconds for controls to propagate and some drift on backgrounded devices. The volume and mute are local, independent of game effects.
- In **Photo booth**, participants opt into an avatar portrait. Save group PNG exports only avatars, participant count and date. Leaving the frame affects future exports. Saved pictures cannot be revoked.
- **Ask Santa** shares up to twelve question and answer pairs with the room. Each question stands alone. When configured, Groq receives only the submitted question plus a system instruction. Avoid sensitive information. The host can clear this feed. Limit of one request per room every ten seconds.
- Under **Recap & awards**, the host can request a short story once a minute. Groq receives four totals only. Generated text is entertainment and the live scoreboard remains authoritative. Both AI features display the source and use local text if Groq is unavailable.

## Verify and deploy

Use Python 3.12 with the backend and development dependencies, Node and npm. Run these commands from the project root.

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
python tools/build_site.py
python tools/publish_channels.py --offline
python -m pip install playwright
python -m playwright install chromium
python tools/check_channels.py
```

Stop any servers on ports 8000 and 5173 first. The browser test launches local services and blocks HTTPS. Use the existing staging AWS profile, Docker, SAM CLI, Python environment and npm to run `bash deploy-channels.sh`. It rebuilds site.zip from source, checks the account, requests confirmation for the SAM changeset, verifies deployed backend files and CORS, then publishes Amplify. Review changes before accepting. Deployment uses existing staging resources and may consume credits. No new AWS resources or credentials are required by these features.

After deployment, use three separate signed-in accounts. Run a draw and compare recipients privately. Ask Santa a question, generate a recap and verify both say groq. Check play and pause from two devices, refresh a guest and export a group portrait. Check that old links and player scores work. Retain the previous v1.0.0 archive for rollback.

## Existing Festival channels

Install the Python dependencies from backend/requirements.txt and requirements-dev.txt in a virtual environment, then run npm ci in frontend. From the project root run PYTHONPATH=backend python -m local.server and in another terminal npm --prefix frontend run dev -- --mode demo. Open http://localhost:5173 in separate tabs with different demo identities. The local database disappears on restart. The production build requires Cognito.

## Testing
Run PYTHONPATH=backend python -m pytest backend/tests -q. With local servers stopped, install playwright and Chromium and run python tools/check_channels.py. This launches the offline application and tests independent navigation, late joining, moderation, game state, voting and mobile layout. The old staging smoke tool tests only the older sequential API.

## Rooms
A code is a private invitation. Treat it like a secret. Share only the eight characters displayed in the sidebar. Any signed-in guest with the code can enter until the host locks the room or it fills. Membership and the last visited channel persist across tabs. Presence is approximate. Members show as active for 50 seconds after a heartbeat. Guests can leave. Transfer hosting before leaving if another player should manage the room. Removed accounts cannot rejoin that room. Members see the most recent 50 chat messages. Avoid personal information. The service expires rooms after 24 hours and DynamoDB TTL deletion is asynchronous.

Each channel uses /room/CODE/channel. One browser tab per identity is recommended. A room has up to 24 members, one shared board and poll, a personal trivia run per member, one editable tree ornament per member and a common leaderboard. Suggestions send aggregate vibe counts and catalog data to Groq when configured, with a catalog fallback. Visible pages poll every 3–4 seconds. The existing staging gateway throttle is shared across all rooms. Large groups and many rooms have not been load-tested.


## Festival activities


Players choose their own pages. Leaving a page does not withdraw a player from an ongoing round. Use the leader or host cancel control if someone leaves mid-game. Spin the Bottle allows passing. Santa’s List rewards guessing the most popular answer. Most Likely To is just for fun. Write a caption for the snowy cabin, or take turns telling two truths and one fib. For meaningful votes invite at least three players. Each activity has one shared round per room, except trivia which is individual.

Trivia draws from 32 questions. Short, standard and long runs have 1, 2 and 4 questions respectively. The server allows 25 seconds per question. Correct answers earn 100 plus up to 50 for speed. The final question of a multi-question run has a 200-point base. Three consecutive correct answers double base points until a miss. Hosts can split four to six members into two teams. Team totals combine members' current points.

Everyone in the room can read tree wishes. Sharing a wish in the gallery and enabling names on exported cards require separate opt-ins. PNG cards are drawn in the browser. Treat screenshots as private. Santa uses the browser speech service when available and the host can request a greeting based on aggregate preferences. Local mode uses the catalog. The new live Groq greeting needs verification on staging.

## Staging acceptance
Create a new room with a fresh code. Join from another browser with a second Cognito account. Verify live messages, change channels independently, play a round and check the shared scores. Request a suggestion and check the Santa source label. Test refresh and download an anonymous postcard. Confirm the host can lock a room. Avoid publishing codes or account information in screenshots.
