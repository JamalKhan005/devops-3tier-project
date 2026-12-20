#!/usr/bin/env bash
# Builds docs/ACCESS.md (git-ignored) from terraform outputs + the vault.
set -euo pipefail
cd "$(dirname "$0")/.."
v() { (cd ansible && ansible-vault view group_vars/all/vault.yml | awk -F': ' -v k="$1" '$1==k{gsub(/"/,"",$2);print $2}'); }
tf() { (cd terraform && terraform output -raw "$1" 2>/dev/null) || echo "<not applied yet>"; }
CI=$(tf ci_server_ip); APP=$(tf app_server_ip); MON=$(tf monitoring_server_ip)
MK=$(minikube ip 2>/dev/null || echo "<minikube stopped>")
cat > docs/ACCESS.md <<MD
# Access table (contains passwords - git-ignored, never commit)

| Tool | URL | Login | Notes |
|------|-----|-------|-------|
| CarVault app (EC2) | http://$APP | admin / $(v vault_demo_password) | Public port 80 |
| Jenkins | http://$CI:8080 | admin / $(v vault_jenkins_admin_password) | Job: carvault |
| SonarQube | http://$CI:9000 | admin / $(v vault_sonar_admin_password) | Project: carvault |
| Prometheus | http://$MON:9090 | none | Status > Targets, Alerts |
| Grafana | http://$MON:3000 | admin / $(v vault_grafana_admin_password) | Dashboard: CarVault Overview |
| Minikube dashboard | run: minikube dashboard --url | none | minikube ip: $MK; app: minikube service frontend -n carvault --url |
| Local compose app | http://localhost:8081 | admin / (see .env DEMO_PASSWORD) | docker compose up |

Admin ports are open to your IP only; if your IP changes, update terraform.tfvars and re-apply.
MD
echo "wrote docs/ACCESS.md"
