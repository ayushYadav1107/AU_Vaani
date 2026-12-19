#!/usr/bin/env bash
# Deploy the AU Vaani live demo to the team AWS account (ap-south-1). Run in AWS CloudShell, or locally after
# `aws configure sso` + `aws sso login` with AWS_PROFILE set. Usage:
#   bash deploy/deploy.sh "<your name>" [bedrock]
# Remove everything afterwards:
#   aws cloudformation delete-stack --stack-name au-vaani --region ap-south-1
set -euo pipefail
OWNER="${1:?usage: bash deploy/deploy.sh \"<your name>\" [bedrock]}"
LLM="${2:-}"
REGION=ap-south-1
REPO=$(git -C "$(dirname "$0")/.." remote get-url origin)
case "$REPO" in git@github.com:*) REPO="https://github.com/${REPO#git@github.com:}";; esac

PL=$(aws ec2 describe-managed-prefix-lists --region "$REGION" \
  --filters Name=prefix-list-name,Values=com.amazonaws.global.cloudfront.origin-facing \
  --query 'PrefixLists[0].PrefixListId' --output text)

aws cloudformation deploy --region "$REGION" --stack-name au-vaani \
  --template-file "$(dirname "$0")/template.yaml" --capabilities CAPABILITY_IAM \
  --parameter-overrides RepoUrl="$REPO" LlmProvider="$LLM" CloudFrontPrefixList="$PL" \
  --tags Owner="$OWNER" Project=AU-Vaani

aws cloudformation describe-stacks --region "$REGION" --stack-name au-vaani \
  --query 'Stacks[0].Outputs' --output table
echo "The app needs 2-3 more minutes to install on first boot before the URL responds."
