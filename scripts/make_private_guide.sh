#!/usr/bin/env bash
# Builds docs/CarVault-Logins-PRIVATE.docx (git-ignored): real logins + demo walkthrough + stop/start guide.
# Passwords are read from the Ansible vault at run time and written only into the .docx on your laptop.
set -euo pipefail
cd "$(dirname "$0")/.."
V=$(cd ansible && ansible-vault view group_vars/all/vault.yml)
get() { printf '%s\n' "$V" | grep "^$1:" | sed 's/^[^:]*: *//; s/"//g'; }
TMP=$(mktemp docs/.private-XXXXXX.md); trap 'rm -f "$TMP"' EXIT
export JENKINS_PW=$(get vault_jenkins_admin_password) SONAR_PW=$(get vault_sonar_admin_password)
export GRAFANA_PW=$(get vault_grafana_admin_password) APP_PW=$(get vault_demo_password)
export APP_IP=$(terraform -chdir=terraform output -raw app_server_ip) CI_IP=$(terraform -chdir=terraform output -raw ci_server_ip) MON_IP=$(terraform -chdir=terraform output -raw monitoring_server_ip)
export DATE=$(date '+%Y-%m-%d %H:%M')
python3 - docs/LOGINS_TEMPLATE.md "$TMP" <<'PY'
import os, sys
t = open(sys.argv[1]).read()
for k in ("DATE","APP_IP","CI_IP","MON_IP","APP_PW","JENKINS_PW","SONAR_PW","GRAFANA_PW"):
    t = t.replace("{{%s}}" % k, os.environ[k])
open(sys.argv[2], "w").write(t)
PY
.venv/bin/python scripts/md_to_docx.py "$TMP" docs/CarVault-Logins-PRIVATE.docx
