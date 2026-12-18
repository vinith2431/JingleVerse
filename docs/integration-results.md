# Integration results

## Groq release · PR #4

The integration commit is `c75e504`. GitHub merged it into `main` at `31a6bdc`. The staging test ran before the merge. The exact deployed artifact hash was not recorded.

| Check | Observed result |
| --- | --- |
| Local backend suite | 164 passed |
| PR #4 | Backend and frontend checks passed |
| Infrastructure | SAM lint and container build passed. The Sydney staging stack reported `UPDATE_COMPLETE`. |
| Direct Groq check | 2/2 passed with strict output. Cozy Short returned cozy with one question. Competitive Standard returned competitive with two. |
| Staging | Two Cognito users completed a party through the deployed API. The strict check reported `Planner source: groq` and verified shared scores, ornaments and DynamoDB persistence. |

The staging run of `python tools/staging_smoke.py --require-groq` observed these room versions.

| Phase | Version |
| --- | ---: |
| WARMUP | 6 |
| QUIZ_QUESTION | 9 |
| QUIZ_REVEAL | 12 |
| ORNAMENTS | 13 |
| COMPLETE | 16 |

The earlier fallback run also passed. Bedrock Nova Lite rejected both direct requests. AWS reported `NOT_AUTHORIZED` for Nova Lite, Micro and Pro. No live Bedrock success is claimed.

## Browser release checks

- [ ] Set the exact hosted HTTPS origin and verify the browser preflight.
- [ ] Sign in from three separate sessions, join by invite and compare timers, scores and ornaments through completion.
- [ ] Record the deployed revision, UTC time and outcome without passwords, tokens or invite links.
