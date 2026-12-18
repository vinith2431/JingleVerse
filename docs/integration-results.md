# Integration results

Base snapshot b4f5506. PR #2 was merged as 5cdae06 according to the supplied Git log.

| Check | Evidence |
|---|---|
| Baseline | 161 backend tests passed |
| Platform repair | 162 passed including the real HTTP game and deadline regression |
| Two-user smoke sequence | Local handler reached COMPLETE at version 16 with fallback planning and matching final views |
| Frontend | npm ci and npm run build passed on Node 24 |
| Earlier AWS staging | Operator reported UPDATE_COMPLETE, active Lambda and table, HTTP 401 without credentials, and HTTP 204 for localhost preflight |

The staging observations predate this change. The tests use in-memory or simulated AWS dependencies. A successful build does not verify live authentication or browser integration.

## Release checklist

- [ ] Review the GitHub checks and redeploy the updated Lambda.
- [ ] Run the two-user staging check. Record UTC date, revision, planner source and result without tokens or invite links.
- [ ] Confirm the Bedrock path with the optional strict check before claiming live AI.
- [ ] Configure the hosted web origin, verify preflight and run a complete party in separate browser sessions.
- [ ] Check CloudWatch for errors, remove test accounts after use and document any limitations.
