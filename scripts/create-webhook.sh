#!/usr/bin/env bash
# Creates the GitHub -> Jenkins push webhook and the Actions secrets (values never printed).
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=JamalKhan005/devops-3tier-project
CI_IP=$(cd terraform && terraform output -raw ci_server_ip)
URL="http://$CI_IP:8080/github-webhook/"
if gh api repos/$REPO/hooks --jq '.[].config.url' | grep -qx "$URL"; then echo "webhook exists"; else
  gh api repos/$REPO/hooks -f name=web -F active=true -f "config[url]=$URL" -f "config[content_type]=json" -f 'events[]=push' -f 'events[]=pull_request' --jq '"created webhook id \(.id)"'
fi
gh secret set DOCKERHUB_USERNAME --repo $REPO --body jk0005
(cd ansible && ansible-vault view group_vars/all/vault.yml) | awk -F': ' '$1=="vault_dockerhub_token"{gsub(/"/,"",$2);printf "%s",$2}' | gh secret set DOCKERHUB_TOKEN --repo $REPO
gh secret list --repo $REPO
