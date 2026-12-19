#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export AWS_PROFILE=jingleverse AWS_REGION=ap-southeast-2 AWS_DEFAULT_REGION=ap-southeast-2 AWS_PAGER=""
python tools/build_site.py
aws sts get-caller-identity >/dev/null || aws login --profile jingleverse --region ap-southeast-2
python tools/publish_channels.py --check
sam validate --template-file infra/template.yaml --lint --region ap-southeast-2
sam build --template-file infra/template.yaml --use-container
test -s .aws-sam/build/ApiFunction/hub.py
test -s .aws-sam/build/ApiFunction/festival.py
test -s .aws-sam/build/ApiFunction/club.py
sam deploy --template-file .aws-sam/build/template.yaml --stack-name jingleverse-staging \
 --profile jingleverse --region ap-southeast-2 --capabilities CAPABILITY_IAM --resolve-s3 \
 --parameter-overrides Environment=staging FrontendOrigin=http://localhost:5173 GroqEnabled=true PlannerEnabled=false PlannerRegion=ap-southeast-2 \
 --confirm-changeset --no-fail-on-empty-changeset
python tools/publish_channels.py --publish
