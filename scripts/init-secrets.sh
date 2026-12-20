#!/usr/bin/env bash
# Generates random admin passwords, stores them in an ansible-vault file (git-ignored) and
# writes docs/ACCESS.md (git-ignored). The Docker Hub token is typed by YOU (hidden input).
set -euo pipefail
cd "$(dirname "$0")/../ansible"
VAULT=group_vars/all/vault.yml
[ -f .vault_pass ] || { openssl rand -hex 24 > .vault_pass; chmod 600 .vault_pass; }
if [ -f "$VAULT" ]; then echo "$VAULT exists - edit with: ansible-vault edit $VAULT"; exit 0; fi
r() { openssl rand -base64 18 | tr -d '/+=' | head -c 20; }
if [ -z "${DOCKERHUB_TOKEN:-}" ]; then read -rsp "Docker Hub access token (hidden, Enter to skip): " DOCKERHUB_TOKEN; echo; fi
DOCKERHUB_TOKEN=${DOCKERHUB_TOKEN:-CHANGE_ME}
cat > "$VAULT" <<YAML
vault_jenkins_admin_password: "$(r)"
vault_sonar_admin_password: "$(r)Aa1!"
vault_grafana_admin_password: "$(r)"
vault_db_password: "$(r)"
vault_db_root_password: "$(r)"
vault_jwt_secret: "$(r)$(r)"
vault_demo_password: "$(r)"
vault_ci_test_password: "Ci-$(r)"
vault_dockerhub_token: "$DOCKERHUB_TOKEN"
YAML
ansible-vault encrypt "$VAULT" >/dev/null
echo "Created encrypted $VAULT (password in ansible/.vault_pass, both git-ignored)"
