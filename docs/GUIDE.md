# CarVault DevOps Project - Operating Guide

This guide tells you how to shut everything down, bring it back up, log in to every tool, find the frontend/backend/database code, and understand what Git, GitHub and GitHub Actions do in this project. It contains no passwords: logins are in `docs/ACCESS.md` (local file, git-ignored).

## 1. Big picture

![Architecture](architecture.png)

| Where | What runs | Created by |
|---|---|---|
| Your laptop (WSL + Docker Desktop) | App via docker compose, Minikube (Kubernetes), all your tools | you / this repo |
| AWS ci-server | Jenkins, SonarQube, Trivy, Docker | Terraform + Ansible |
| AWS app-server | The app (3 containers), node-exporter, cAdvisor | Terraform + Ansible |
| AWS monitoring-server | Prometheus, Grafana, node-exporter, cAdvisor | Terraform + Ansible |
| GitHub | Code, PRs, GitHub Actions CI, webhook to Jenkins | you / gh CLI |
| Docker Hub (jk0005) | Images carvault-backend and carvault-frontend | pushed by you / pipelines |

Nothing on the servers was set up by hand. Terraform creates the machines, Ansible configures them.

## 2. Current addresses (valid until you run terraform destroy)

| Tool | URL | Login |
|---|---|---|
| CarVault app (EC2) | http://51.20.189.127 | admin + password in docs/ACCESS.md |
| Jenkins | http://16.170.217.103:8080 | admin + password in docs/ACCESS.md |
| SonarQube | http://16.170.217.103:9000 | admin + password in docs/ACCESS.md |
| Prometheus | http://51.20.103.221:9090 | none |
| Grafana | http://51.20.103.221:3000 | admin + password in docs/ACCESS.md (dashboard: CarVault Overview) |
| Backend metrics | http://51.20.189.127:3000/metrics | none (your IP only) |
| Local app (docker compose) | http://localhost:8081 | admin + DEMO_PASSWORD from `.env` |
| Minikube app | `minikube service frontend -n carvault --url` | same demo login as local |
| Minikube dashboard | `minikube dashboard --url` | none |

The AWS IPs change every time you destroy and re-create the servers. Run `bash scripts/write-access.sh` after an apply and it rewrites `docs/ACCESS.md` with the new IPs and passwords.

Admin ports (22, 8080, 9000, 9090, 3000, 9100, 8082) accept connections only from your public IP. Port 80 (the app) is public. Port 8080 is also open to GitHub's webhook IP ranges. If your home IP changes, nothing will open: update `my_ip_cidr` in `terraform/terraform.tfvars` and run `terraform apply` again. Find your IP with `curl -s https://checkip.amazonaws.com`.

## 3. Sign-ups and logins

**The CarVault app has two ways in:**
1. The initial (demo) user. Username `admin`. The password is random and generated for you; it is in the first row of `docs/ACCESS.md` for the EC2 app, and in `.env` (`DEMO_PASSWORD`) for the local copy. The backend creates this user at startup from the `DEMO_USER` / `DEMO_PASSWORD` environment variables, so no password is stored in Git.
2. Self-service sign-up. On the login card click the **Create account** tab, choose a username (3-30 letters, numbers, `.` `_` `-`) and a password (8-72 characters) and press the button. The account is saved in MySQL (password stored as a bcrypt hash, never in plain text) and you are logged in straight away. A taken username shows "Username already taken". This is the `POST /api/register` endpoint (added in version 1.1.0).

**The other tools have no sign-up**: Ansible creates their admin accounts automatically with random passwords kept in an encrypted Ansible Vault file.

| Account | Where it comes from | How to see the password |
|---|---|---|
| App user `admin` (initial login) | Backend creates it at startup from env var DEMO_PASSWORD | `docs/ACCESS.md` (EC2) or `.env` (local) |
| Any other app user | Created by the Create account tab | The user chose it |
| Jenkins `admin` | Jenkins Configuration as Code, from the vault | `docs/ACCESS.md` |
| SonarQube `admin` | Ansible changes the default admin/admin password | `docs/ACCESS.md` |
| Grafana `admin` | Container env var from the vault | `docs/ACCESS.md` |
| Prometheus, Minikube dashboard | No login | - |
| AWS, GitHub, Docker Hub | Your own accounts (already logged in: `aws configure`, `gh auth login`, `docker login`) | - |

To read any vault password directly:
```bash
cd ~/devops-3tier-project/ansible
ansible-vault view group_vars/all/vault.yml
```
The vault password itself is in `ansible/.vault_pass`. Both files are git-ignored. Never paste them into chat or commit them. If `docs/ACCESS.md` is missing, run `bash scripts/write-access.sh`.

## 4. Using the app (full CRUD)
After logging in you can: **Create** a car with the Add a car form; **Read** the list (with live search and the three stat tiles); **Update** a car by clicking the pencil on its row (the form switches to "Edit car", press Save changes or Cancel edit) or change just its status with the dropdown on the row (Available / Reserved / Sold); **Delete** a car with the trash button (asks for confirmation).

## 4b. Where the project code is

```
devops-3tier-project/
  frontend/    the website: index.html, style.css, app.js, nginx.conf, Dockerfile
  backend/     the API: src/app.js (routes + metrics), src/server.js (start, DB connect, seed), tests/, Dockerfile
  db/          init.sql (tables users + items). MySQL 8.4 runs as its own container with a named volume
  docker-compose.yml   runs frontend + backend + db together
  k8s/         Kubernetes manifests (namespace, configmap, db, backend, frontend, hpa)
  terraform/   AWS infrastructure (VPC, security groups, 3 EC2, key pair, inventory output)
  ansible/     site.yml and roles: common, docker, node_exporter, jenkins, sonarqube, trivy, app_deploy, monitoring
  monitoring/  Grafana provisioning + dashboard JSON (generated by scripts/gen_dashboard.py)
  tests/       playwright/ (9 UI tests), selenium/ (2 UI tests)
  Jenkinsfile  Jenkins pipeline          .github/workflows/ci.yml  GitHub Actions pipeline
  scripts/     init-secrets.sh, write-access.sh, create-webhook.sh, make_report.py
```

How the three tiers talk: browser -> nginx frontend (port 8080 inside the container) -> `/api/...` is proxied by nginx to the backend (port 3000) -> backend talks to MySQL (port 3306). Config (DB host, user, password, JWT secret, demo password) comes only from environment variables (`.env` locally, Ansible template on EC2, ConfigMap/Secret in Kubernetes).

Backend endpoints: `POST /api/register`, `POST /api/login`, `GET /api/items`, `POST /api/items`, `PUT /api/items/:id` (edit or change status), `DELETE /api/items/:id`, `GET /health`, `GET /metrics` (Prometheus format).

## 5. Shutting everything down (end of the day)

**Option A - stop, keep everything for tomorrow (recommended before a demonstration):**
```bash
cd ~/devops-3tier-project && scripts/aws-stop.sh
```
It runs `docker compose down`, `minikube stop` and stops the 3 EC2 instances (their disks, and therefore Jenkins history, SonarQube analyses, Grafana data and the app database, are kept; you pay only for the disks). Public IPs change on the next start, see section 6.

**Option B - delete AWS completely (when you are finished with the project):** the manual steps below.

Manual steps for option B, in order. Stopping AWS is the important one because it costs credits.

1. Local app: `cd ~/devops-3tier-project && docker compose down` (add `-v` only if you want to delete the local database).
2. Minikube: `minikube stop` (cluster and pods return on `minikube start`; `minikube delete` removes it completely).
3. AWS: `cd terraform && terraform plan` then `terraform destroy`. Read the plan: it should remove the 13 resources and nothing else. Type `yes` only if it matches.
4. Close browser tabs for the AWS IPs (they will stop working).

What survives a destroy: all code and history on GitHub, images on Docker Hub, the Ansible vault and `.env` on your laptop, GitHub Actions secrets, the report and screenshots. What is lost: Jenkins job history, SonarQube analyses, Grafana/Prometheus history, and the EC2 database contents. They are rebuilt by Ansible and by running the pipeline again.

## 6. Bringing everything back up

### 6a. Local (no AWS, no cost)
```bash
cd ~/devops-3tier-project
docker compose up -d                 # needs .env (copy from .env.example if missing)
# open http://localhost:8081
minikube start                       # then: kubectl -n carvault get pods
minikube service frontend -n carvault --url
```
If the Minikube cluster was deleted: follow README section 3 (load images with `minikube image load` or let it pull from Docker Hub, create the secret from `.env`, apply the manifests).

### 6a2. AWS after Option A (stopped servers) - the normal morning-of-the-demo case
```bash
cd ~/devops-3tier-project && scripts/aws-start.sh     # about 10-15 minutes
docker compose up -d && minikube start               # local parts
```
It starts the instances, runs `terraform apply` (new IPs; read the plan and type yes), re-runs Ansible on the ci-server (Jenkins' own URL), replaces the GitHub webhook so pushes keep triggering Jenkins, rewrites `docs/ACCESS.md` and prints health checks. If your own public IP changed, edit `my_ip_cidr` in `terraform/terraform.tfvars` first (the script reminds you).

### 6b. AWS (full rebuild from zero, only after Option B)
```bash
cd ~/devops-3tier-project/terraform
terraform init
terraform plan            # review: 13 to add
terraform apply           # type yes; prints the 3 new IPs and URLs
cd ../ansible
ansible-playbook site.yml                      # configures all servers (about 15-25 minutes)
cd .. && bash scripts/create-webhook.sh        # the Jenkins IP changed, so update the GitHub webhook
bash scripts/write-access.sh                   # rewrites docs/ACCESS.md with the new IPs
```
Then open Jenkins and press Build Now (or push a commit) so Jenkins and SonarQube have a run to show. The app pulls its images from Docker Hub, so the images must be pushed there first (a green `main` pipeline does that).

Checks after Ansible finishes:
```bash
curl http://<app-ip>/health                          # {"status":"ok"}
curl http://<monitoring-ip>:9090/api/v1/targets      # all targets "up"
ssh -i ~/.ssh/devops-key ubuntu@<ci-ip>              # SSH works with your key
```

### 6c. Showing the monitoring alert
```bash
ssh -i ~/.ssh/devops-key ubuntu@<app-ip> docker stop carvault-backend-1
# wait 1-2 minutes, open Prometheus -> Alerts: AppDown is firing (also the Grafana "Firing alerts" tile)
ssh -i ~/.ssh/devops-key ubuntu@<app-ip> docker start carvault-backend-1
```

## 7. Running pieces separately (for development or the viva)

- Backend tests: `cd backend && npm ci && npm test` (15 Jest tests, no database needed, the DB is mocked).
- UI tests against the local stack: start compose, then run Playwright in its container:
  `docker run --rm --network host -e BASE_URL=http://localhost:8081 -e APP_PASSWORD=<DEMO_PASSWORD from .env> -v $PWD/tests/playwright:/work -w /work mcr.microsoft.com/playwright:v1.49.1-noble sh -c "npm install && npx playwright test"`
- Only the database: `docker compose up -d db`. Only rebuild one image: `docker compose build backend`.
- Trivy scan of an image: `trivy image --severity CRITICAL --exit-code 1 jk0005/carvault-backend:1.0.0`.

## 8. Git and GitHub: what is happening

Git records every change as a commit (a snapshot with a message). GitHub is the remote copy of the repository at `JamalKhan005/devops-3tier-project`. A branch is an independent line of work. A pull request (PR) asks to merge one branch into another and is where review happens.

Branch layout used:

| Branch | Purpose |
|---|---|
| `main` | Stable branch. The pipelines push images and deploy only from here. Branch protection is ON: changes arrive only through pull requests (no direct pushes, no force-push, no deletion) |
| `dev` | Integration branch. Feature branches are merged here first |
| `feature/app` | The app (backend, frontend, DB schema, compose) - PR #1 |
| `feature/infra` | Terraform, Ansible, monitoring as code - PR #2 |
| `feature/cicd-tests` | Jenkinsfile, GitHub Actions, Sonar config, Playwright and Selenium tests - PR #3 |
| `feature/k8s` | Kubernetes manifests, README, image CVE fixes - PR #4 |
| `feature/evidence-and-fixes` | Ansible fixes found during deployment, dashboard fixes, screenshots, report, this guide - PR #5 |
| `feature/registration`, `feature/crud` | Sign-up, then edit / status / delete cars - PRs #6, #7 (release to main: #8) |
| `feature/sonar-gate-fixes` | Fixes for the SonarQube quality gate - PR #9 (release: #10) |
| `feature/multibranch-ci` | Jenkins Multibranch pipeline, webhook automation, GitHub token credential - PRs #11, #13 |
| `demo/failing-test` | Deliberately failing pull request (#12), closed without merging, branch deleted |
| `feature/untrack-build-artifacts`, `feature/final-evidence` | Housekeeping and final evidence - PRs #15, #16 (releases to main: #14, #17) |

Workflow: create a feature branch, commit, push, open a PR into `dev`, review, merge. When `dev` is stable, open a PR from `dev` into `main` and merge. The feature branches were stacked (each started from the previous one), so merge the PRs in numeric order. I have not merged anything: merging into `main` is your decision.

Everyday commands:
```bash
git status                       # what changed
git checkout -b feature/my-change
git add <files> && git commit -m "clear message"
git push -u origin feature/my-change
gh pr create --base dev          # open a PR
gh pr list                       # see PRs
git checkout dev && git pull     # update your local dev
```
Files that must never be committed (the `.gitignore` blocks them): `.env`, `terraform.tfvars`, `*.tfstate*`, `ansible/group_vars/all/vault.yml`, `ansible/.vault_pass`, `docs/ACCESS.md`, kubeconfig, `*.pem`.

## 9. GitHub Actions

File: `.github/workflows/ci.yml`. Runs on a GitHub-hosted Ubuntu machine, free for a public repo.

Triggers: push to `main`, `dev` or `feature/**`, and pull requests into `main` or `dev`.

Steps, in order (a failing step stops the job):
1. Check out the code and set up Node 22.
2. Backend unit tests (Jest).
3. Build the backend and frontend Docker images.
4. Trivy scans both images and fails on any CRITICAL vulnerability.
5. Start the stack with docker compose.
6. Playwright UI tests, then Selenium tests, against that stack.
7. Upload the Playwright report as an artifact.
8. On a push to `main` only: log in to Docker Hub and push the images tagged `gha-<run number>` and `latest`.

Secrets used (repo Settings > Secrets and variables > Actions): `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`. They are set, and GitHub never shows their values again. To see runs: the Actions tab on GitHub or `gh run list`. To read a failure: `gh run view <id> --log-failed`.

## 10. Jenkins, SonarQube, Trivy: the other pipeline

Jenkins (on ci-server) runs a **Multibranch Pipeline** named `carvault`. A GitHub webhook (`http://<ci-ip>:8080/github-webhook/`, events push and pull_request) tells Jenkins when something changed; Jenkins then discovers branches (`main`, `dev`, `demo/*`) and pull requests (`PR-*`) from the repository and builds each one that changed, with no button pressed. A folder scan every 30 minutes is the fallback if a webhook is missed. The `Jenkinsfile` stages: Checkout, backend unit tests, SonarQube analysis with quality gate, build images, Trivy scan (fails on CRITICAL), Playwright tests, push to Docker Hub (main only), deploy to app-server over SSH (main only). Credentials (Docker Hub, Sonar token, SSH deploy key, GitHub token) live in Jenkins Credentials, created by Ansible from the encrypted vault, never in Git.

Why a GitHub token: without one, Jenkins calls the GitHub API anonymously (60 requests per hour), which stalls branch scanning. Create a token with no scopes at https://github.com/settings/tokens/new, run `scripts/set-github-token.sh` (hidden input) and then `cd ansible && ansible-playbook site.yml --limit ci`.

Proof that it is automatic: `docs/terminal/m5-jenkins-auto-trigger.txt` lists the cause of each build ("Push event to branch dev", "Push event to branch main").

GitHub Actions and Jenkins do the same job in two tools, which the project brief requires. Prometheus and Grafana are separate: they only watch the running app and keep working if Jenkins is stopped.

## 11. Proving the pipeline stops on failure

- Failing test: change an expected string in `tests/playwright/carvault.spec.js` on a `demo/...` branch and open a pull request. Jenkins and GitHub Actions both start by themselves and the Playwright stage turns red; push and deploy are skipped (this was done with PR #12, evidence in `docs/terminal/m5-jenkins-failing-pr12.txt`). Close the pull request without merging.
- Vulnerability gate: Trivy uses `--exit-code 1 --severity CRITICAL`, so any CRITICAL finding fails the build (this actually happened on the first scan and was fixed by patching the Dockerfiles).
- Quality gate: if SonarQube's gate fails, the scanner exits non-zero and the pipeline stops.

## 12. Troubleshooting

| Problem | Fix |
|---|---|
| `docker ps` says permission denied | Open a new WSL terminal; if it persists run `wsl --shutdown` in PowerShell and reopen |
| AWS URL does not load | Your public IP changed: update `my_ip_cidr` in `terraform/terraform.tfvars`, `terraform apply` |
| Jenkins does not start a build on push | Webhook points at an old IP: `bash scripts/create-webhook.sh`. Check GitHub repo Settings > Webhooks > Recent deliveries |
| Ansible cannot connect | Servers are still booting (wait 1-2 min) or inventory is stale (run `terraform apply` again to refresh it) |
| SonarQube slow after start | First start takes 3-5 minutes; check `http://<ci-ip>:9000/api/system/status` shows UP |
| Grafana shows "No data" | Prometheus needs about a minute of scrapes; check Prometheus > Status > Targets |
| Minikube pod `ImagePullBackOff` | Run `minikube image load jk0005/carvault-backend:1.0.0` (and frontend), or push the images to Docker Hub |
| Terraform plan wants to replace servers | Do not apply blindly; read why. Changing the AMI or key pair forces replacement |
| Forgot which password | `bash scripts/write-access.sh` or `ansible-vault view group_vars/all/vault.yml` in the `ansible` folder |

## 13. Cost safety
- Always run `terraform destroy` when you finish for the day.
- Create an AWS Budget alert (Billing > Budgets) so you are warned early.
- Do not create resources in the AWS console by hand: anything outside Terraform will not be destroyed by it.
- No NAT gateways, load balancers, RDS or Elastic IPs are used.

## 14. Viva cheat sheet (one line each)
- Terraform: describes AWS infrastructure as code (VPC, subnet, security groups, 3 EC2); `plan` previews, `apply` creates, `destroy` removes.
- Ansible: configures the servers over SSH; idempotent, so re-running changes nothing if already correct; secrets in Ansible Vault.
- Docker: packages each tier with its dependencies; compose runs all three with a network and a named DB volume.
- Kubernetes: Deployments keep pods running (self-healing), Services give stable names, the HPA scales the backend on CPU, the PVC keeps DB data.
- Jenkins and Actions: automatic build/test/scan/push/deploy on every push.
- SonarQube: static code analysis with a pass/fail quality gate. Trivy: vulnerability scan of images.
- Prometheus: collects metrics (node-exporter = machine, cAdvisor = containers, `/metrics` = app). Grafana: dashboards. Alert rules fire, for example AppDown after 1 minute.

## 15. What each module delivers and where to see it

| Module | What was built | Where to see it |
|---|---|---|
| 1 Version control | Git repo, branches main/dev/feature/*, 5 pull requests, README | GitHub > Pull requests; `git branch -r` |
| 2 Containerization | Multi-stage non-root Dockerfiles, docker-compose with health checks and a DB volume, images on Docker Hub with version tags, app running on EC2 | `docker compose ps`; hub.docker.com/u/jk0005; http://<app-ip> |
| 3 Kubernetes | Minikube manifests (namespace, configmap, secret from env, PVC, deployments, services, HPA); scaling and self-healing demo | `kubectl -n carvault get pods,svc,hpa`; `docs/terminal/m3-*.txt` |
| 4 Terraform + Ansible | 13 AWS resources from code; 8 Ansible roles that configure 3 servers from zero | `terraform output`; Ansible recap in the report |
| 5 CI/CD | Jenkins pipeline and GitHub Actions workflow, webhook, credentials in Jenkins/GitHub secrets | Jenkins job `carvault`; GitHub Actions tab |
| 6 Testing | Jest (15), Playwright (9), Selenium (2); reports published | Jenkins "Playwright Report"; Actions artifact |
| 7 Monitoring | Prometheus targets, provisioned Grafana dashboard, 4 alert rules (AppDown, HighCPU, HighMemory, HighErrorRate) | Prometheus > Alerts; Grafana "CarVault Overview" |
| 8 DevSecOps | SonarQube analysis with quality gate; Trivy gate that fails on CRITICAL | SonarQube project `carvault`; Jenkins console "Trivy scan" |

## 16. Where the evidence is
- `docs/CarVault-DevOps-Report.docx`: screenshots (terminal output and browser dashboards).
- `docs/screenshots/`: the same images as PNG files. `docs/terminal/`: the raw command output behind them.
- Regenerate the report any time: `.venv/bin/python scripts/make_report.py`; regenerate this guide as Word: `.venv/bin/python scripts/md_to_docx.py docs/GUIDE.md docs/CarVault-Operating-Guide.docx`.
