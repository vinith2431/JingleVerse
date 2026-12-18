# Staging release

Run from the repo root with Docker, SAM CLI, AWS CLI and the README environment. Review the account and stack before changes. The deploy can consume AWS credits and update IAM roles. CloudFormation changes apply only after approval of the proposed application changes. SAM may create a managed artifact bucket first.

```bash
export AWS_PROFILE=jingleverse AWS_REGION=ap-southeast-2 AWS_DEFAULT_REGION=ap-southeast-2 AWS_PAGER=""
aws sts get-caller-identity
aws cloudformation describe-stacks --stack-name jingleverse-staging --query 'Stacks[0].[StackStatus,Parameters]'
```

If login expired, use aws login --profile jingleverse --region ap-southeast-2. Keep the existing frontend origin and planner settings unless intentionally changing them. The example below uses the tested Groq configuration. Leave `PlannerEnabled=false` for Groq. Set both flags to false for offline planning. Never enable both providers.

### First-time Groq setup

Skip this step if the staging key is already stored. The helper tests two live plans and creates a SecureString at `/jingleverse-staging/groq-api-key` only after both pass. It checks the team account and refuses to overwrite an existing key. For another deployment, review the account guard and parameter path first. Keep keys out of Git, SAM arguments, frontend variables and screenshots.

```bash
read -rsp "Groq key: " GROQ_API_KEY
echo
export GROQ_API_KEY
python tools/groq_check.py --save-staging
unset GROQ_API_KEY
```

### Update staging

Check the parameter metadata before building.

```bash
aws ssm get-parameter --name /jingleverse-staging/groq-api-key --query 'Parameter.[Name,Type,Version]'
```

Use the current origin for an existing deployment. Replace the origin with the exact HTTPS web origin when hosting, without a trailing slash.

```bash
export FRONTEND_ORIGIN=http://localhost:5173
export GROQ_ENABLED=true
export PLANNER_ENABLED=false
export PLANNER_MODEL_ID=""
PYTHONPATH=backend python -m pytest backend/tests -q &&
sam validate --lint --template-file infra/template.yaml --region "$AWS_REGION" &&
sam build --use-container --template-file infra/template.yaml &&
sam deploy --template-file .aws-sam/build/template.yaml \
  --stack-name jingleverse-staging --profile "$AWS_PROFILE" --region "$AWS_REGION" \
  --resolve-s3 --capabilities CAPABILITY_IAM --confirm-changeset \
  --no-fail-on-empty-changeset --parameter-overrides Environment=staging \
  "FrontendOrigin=$FRONTEND_ORIGIN" "GroqEnabled=$GROQ_ENABLED" "PlannerEnabled=$PLANNER_ENABLED" \
  ${PLANNER_MODEL_ID:+"PlannerModelId=$PLANNER_MODEL_ID"} "PlannerRegion=$AWS_REGION"
```

Reject unexpected deletions, replacements or permission changes. Never deploy foundation.yaml over the full stack. For rollback, rebuild and deploy the last known good revision with its parameters. After approval check UPDATE_COMPLETE and retrieve outputs.

```bash
aws cloudformation describe-stacks --stack-name jingleverse-staging --query 'Stacks[0].[StackStatus,Outputs]'
aws logs tail /aws/lambda/jingleverse-staging-api --since 10m
```

Map ApiBaseUrl, AwsRegion, UserPoolId and UserPoolClientId to VITE_API_BASE_URL, VITE_AWS_REGION, VITE_COGNITO_USER_POOL_ID and VITE_COGNITO_CLIENT_ID for the web developer. These are public identifiers. Never put credentials, passwords or tokens in the frontend.

## Two-user live check

Run only on a staging account you control. This creates a room with 24-hour expiry, may send confirmation emails and can incur usage charges. Use two distinct test emails. Enter credentials at the prompts only. New users persist until removed in Cognito. Existing confirmed accounts can sign in with Enter. Use resend for an unconfirmed signup. The test targets the configured SRP client without MFA.

```bash
uv pip install -r tools/requirements-smoke.txt
python tools/staging_smoke.py --require-groq
```

Expect COMPLETE and a successful consistent DynamoDB read. The strict Groq check requires `Planner source: groq`. Omit the flag to allow fallback. To test optional Bedrock, set GROQ_ENABLED=false and verify the chosen direct foundation model supports Converse and invocation in Sydney. The current policy allows only that direct model ARN. Inference profiles require a separate IAM and template review. Set PLANNER_ENABLED=true and PLANNER_MODEL_ID to the verified model ID, rerun the release commands without resetting those variables, then run python tools/staging_smoke.py --require-bedrock. A fallback result fails that check. Restore the disabled setting if the model cannot be used.

## After judging

Remove only your test users if the environment stays active. For permanent teardown, first back up required records and confirm the staging account. The stack owns its table and pool and deletion can destroy both. Only after retiring the demo, run sam delete --stack-name jingleverse-staging --profile jingleverse --region ap-southeast-2 and review the prompts. Check for leftover artifacts and hosting separately. Keep shared SAM infrastructure used by other projects.
