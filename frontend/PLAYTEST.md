# Browser playtest

Use Node 24 and run `npm ci` in frontend. Open http://localhost:5173 after starting Vite.

## AWS staging

Run `npm run dev`. This targets the Sydney staging API and public Cognito client by default. To switch deployments set VITE_API_BASE_URL (without a trailing slash), VITE_COGNITO_USER_POOL_ID and VITE_COGNITO_CLIENT_ID in frontend/.env.local. Cognito infers its region from the pool. Never add an AWS or Groq key.

1. Choose Create a Party. Register and verify your email or use an existing staging account. Enter your display name and party name.
2. Copy the invitation from the lobby. Keep the host tab open. The invite token is in the URL fragment and the host's tab session. Treat the full link as private.
3. Open the link in a separate browser profile. Sign in with a different account and join. Repeat for a third player.
4. Choose different vibes. Start as host, answer the poll and quiz, and use Continue party when the server permits. At a deadline allow an extra poll for controls to update.
5. Check the plan source, correct answers, shared wishes and final scores on all devices. A blank wish shares only the ornament. Sign out when finished.

## Offline demo

From the repo root run `PYTHONPATH=backend python -m local.server` in the activated Python environment. In another terminal run `npm run dev -- --mode demo` in frontend. Use different demo players in each browser session. Demo identities work only in development with the local server. Rooms disappear when the server stops.

## Hosting

Run `npm run build` and publish frontend/dist over HTTPS. Rewrite direct navigation to /join-room, /create-room, /login and /room/* to /index.html. Configure the API FrontendOrigin for the exact hosted origin. The current template accepts one origin, so changing it can prevent localhost from calling staging. Recheck preflight and test real sign-in and invite links after deployment.
