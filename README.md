# CarVault — 3-tier DevOps project

A car-inventory web app (frontend / backend / database) with a complete DevOps toolchain:
Git + GitHub, Docker + Docker Hub, Kubernetes (Minikube), Terraform, Ansible, Jenkins, GitHub Actions,
Playwright + Selenium, Prometheus + Grafana, SonarQube + Trivy.

## Architecture
![Architecture diagram](docs/architecture.png)

Full explanation: [docs/architecture.md](docs/architecture.md). Short version:
```
 Browser ──> nginx frontend (8080) ──/api──> Express backend (3000) ──> MySQL 8.4 (volume)
                                                   │ /metrics
 GitHub push ─> Jenkins / GitHub Actions           ▼
   Sonar → build → Trivy → UI tests → push → deploy      Prometheus ─> Grafana (+ alert rules)
 Terraform (3 EC2 + VPC) ─> Ansible (docker, jenkins, sonarqube, trivy, app, monitoring)
```
| Server | Type | Runs |
|---|---|---|
| ci-server | m7i-flex.large | Jenkins, SonarQube, Trivy, Docker |
| app-server | c7i-flex.large | App via docker compose, node-exporter, cAdvisor |
| monitoring-server | t3.small | Prometheus, Grafana, node-exporter, cAdvisor |

## Prerequisites (inside WSL Ubuntu)
git, docker (Docker Desktop WSL integration), terraform, aws cli (`aws configure`), gh (`gh auth login`),
kubectl, minikube, ansible (+ `ansible-galaxy collection install -r ansible/requirements.yml`), node 22.
SSH key: `ssh-keygen -t ed25519 -f ~/.ssh/devops-key -N ""`.

## 1. Run locally with docker compose
```bash
cp .env.example .env          # edit the passwords
docker compose up -d --build
# app: http://localhost:8081   (login: DEMO_USER / DEMO_PASSWORD from .env)
```
Tests: `cd backend && npm ci && npm test` (Jest). UI: see `tests/playwright` and `tests/selenium`.

## 2. Docker Hub
```bash
docker login -u jk0005
docker push jk0005/carvault-backend:1.0.0 && docker push jk0005/carvault-frontend:1.0.0
```

## 3. Kubernetes (Minikube)
```bash
minikube start --driver=docker --cpus=2 --memory=3072 --addons=metrics-server,dashboard
set -a; . ./.env; set +a
kubectl apply -f k8s/00-namespace.yaml -f k8s/01-configmap.yaml
kubectl -n carvault create secret generic carvault-secret --from-literal=DB_PASSWORD=$DB_PASSWORD \
  --from-literal=DB_ROOT_PASSWORD=$DB_ROOT_PASSWORD --from-literal=JWT_SECRET=$JWT_SECRET --from-literal=DEMO_PASSWORD=$DEMO_PASSWORD
kubectl apply -f k8s/03-db.yaml -f k8s/04-backend.yaml -f k8s/05-frontend.yaml -f k8s/06-hpa.yaml
minikube service frontend -n carvault --url          # open the URL
minikube dashboard --url                             # Kubernetes dashboard
```
**Scaling:** `kubectl -n carvault scale deploy/backend --replicas=4` · HPA: `kubectl -n carvault get hpa -w`
(load: `kubectl -n carvault run load --rm -it --image=busybox -- sh -c "while true; do wget -qO- http://backend:3000/health; done"`).
**Self-healing:** `kubectl -n carvault delete pod -l app=backend --wait=false; kubectl -n carvault get pods -w`.

## 4. Cloud: Terraform + Ansible
```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars   # set my_ip_cidr
cd terraform && terraform init && terraform plan && terraform apply   # prints IPs/URLs, writes ansible inventory
cd .. && bash scripts/init-secrets.sh        # random admin passwords -> ansible vault (asks for Docker Hub token)
cd ansible && ansible-playbook site.yml      # idempotent; safe to re-run
bash ../scripts/write-access.sh              # docs/ACCESS.md with URLs + logins (git-ignored)
```
Admin ports (22, 8080, 9000, 9090, 3000, 9100, 8082) are limited to `my_ip_cidr`; port 80 is public;
8080 is additionally open to GitHub's webhook ranges. Destroy when done: `terraform destroy`.

## 5. CI/CD
* **Jenkins** (`Jenkinsfile`) runs as a **Multibranch Pipeline** (`carvault`): it discovers `main`, `dev`, `demo/*` and every pull request (`PR-*`) and builds what changed.
  Stages: Checkout → Jest → SonarQube + quality gate → build → Trivy (fails on CRITICAL) → Playwright → push to Docker Hub → deploy to app-server (push/deploy only on `main`).
  Trigger: GitHub webhook `http://<ci-ip>:8080/github-webhook/` (`scripts/create-webhook.sh`), plus a 30-minute folder scan as fallback.
  A GitHub token (no scopes) lifts the anonymous API limit of 60 requests/hour: `scripts/set-github-token.sh`, then `cd ansible && ansible-playbook site.yml --limit ci`.
* **GitHub Actions** (`.github/workflows/ci.yml`): test → build → Trivy → compose stack → Playwright + Selenium → push on `main`.
  Secrets: `gh secret set DOCKERHUB_USERNAME`, `gh secret set DOCKERHUB_TOKEN`.
* Prove it stops on failure: on a `demo/...` branch change an expected string in `tests/playwright/carvault.spec.js`, open a pull request, watch both pipelines go red (push and deploy are skipped); close the PR without merging.
* Git workflow: `feature/*` → pull request → `dev` → pull request → `main` (`main` is protected: changes only through pull requests).

## 6. Monitoring (independent of Jenkins)
Prometheus scrapes node-exporter, cAdvisor and backend `/metrics`; Grafana dashboard "CarVault Overview" is provisioned as code
(`monitoring/`). Alert rules in `ansible/roles/monitoring/files/alerts.yml` (AppDown, HighCPU, HighMemory, HighErrorRate).
Show an alert firing: `ssh ubuntu@<app-ip> docker stop carvault-backend-1`, wait 1–2 min, open Prometheus → Alerts.

## 7. Testing
Jest (15 unit tests): `cd backend && npm ci && npm test`. Playwright (9 UI tests) and Selenium (2 UI tests) run against a freshly started compose stack in both pipelines; see `tests/`.

## 8. Stop for the night / start for a demo (keeps all data)
```bash
scripts/aws-stop.sh      # stops local compose + minikube + the 3 EC2 instances (disks kept)
scripts/aws-start.sh     # starts them again; refreshes IPs, Jenkins URL, GitHub webhook, docs/ACCESS.md
```
Public IPs change after a stop/start; the start script handles everything that depends on them.
Use `terraform destroy` only when the project is finished.

## 9. Documents and evidence
* `docs/architecture.png` + `docs/architecture.md` - architecture.
* `docs/CarVault-DevOps-Report.docx` - report with screenshots of every module (`python scripts/make_report.py`).
* `docs/CarVault-Operating-Guide.docx` (source `docs/GUIDE.md`) - how everything works, shutdown/startup, Git/Actions/Jenkins, troubleshooting.
* `docs/CarVault-Demo-Commands.docx` (source `docs/DEMO_COMMANDS.md`) - what runs where, commands to show every tool, and the commit-triggers-pipeline demo (no passwords).
* `docs/CarVault-Logins-PRIVATE.docx` - logins + demo walkthrough (contains passwords, git-ignored; `scripts/make_private_guide.sh`).
* `docs/screenshots/` (`scripts/capture_screens.sh`) and `docs/terminal/` (raw command output).

## Secrets
Nothing secret is committed: `.env`, `terraform.tfvars`, `ansible/group_vars/all/vault.yml`, `ansible/.vault_pass` and `docs/ACCESS.md` are git-ignored.
