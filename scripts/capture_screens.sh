#!/usr/bin/env bash
# Usage: scripts/capture_screens.sh jenkins,sonar,prom,grafana,app,github,hub
# Reads passwords from the Ansible vault at run time and passes them to a Playwright container
# as environment variables (never printed, never written to disk).
set -euo pipefail
cd "$(dirname "$0")/.."
V=$(cd ansible && ansible-vault view group_vars/all/vault.yml)
get() { printf '%s\n' "$V" | grep "^$1:" | sed 's/^[^:]*: *//; s/"//g'; }
export JENKINS_PW=$(get vault_jenkins_admin_password) SONAR_PW=$(get vault_sonar_admin_password)
export GRAFANA_PW=$(get vault_grafana_admin_password) APP_PW=$(get vault_demo_password)
export APP_IP=$(terraform -chdir=terraform output -raw app_server_ip) CI_IP=$(terraform -chdir=terraform output -raw ci_server_ip) MON_IP=$(terraform -chdir=terraform output -raw monitoring_server_ip)
export GROUPS_LIST="${1:-jenkins}"
mkdir -p docs/screenshots
docker run --rm --ipc=host -v "$PWD/tests/playwright:/work" -v "$PWD/docs/screenshots:/shots" -w /work \
  -e JENKINS_PW -e SONAR_PW -e GRAFANA_PW -e APP_PW -e APP_IP -e CI_IP -e MON_IP -e FAIL_RUN_URL \
  -e "GROUPS=$GROUPS_LIST" mcr.microsoft.com/playwright:v1.49.1-noble node shoot_all.js
