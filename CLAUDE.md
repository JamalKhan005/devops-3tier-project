# CLAUDE.md — DevOps Semester Project

## 0. Who I am and how to work with me
- I am a student completing a graded DevOps semester project. I must be able to explain everything in a viva.
- **AUTONOMOUS MODE:** I want the whole project built end to end from this file. Follow Section 12 (Autonomous run protocol) and keep going module by module without asking me for permission on routine work (creating files, installing packages inside WSL, running docker/minikube/ansible/tests, git commits, branches, PRs via `gh`). Only stop at the approval gates and manual steps listed in Section 12.
- After each module: (1) summarize in plain language what you built and why, (2) tell me how to verify it, (3) list the screenshots I need to take, (4) commit and update `PROGRESS.md`. Then continue to the next module.
- Before `terraform apply` or `terraform destroy` (anything that creates/deletes AWS resources), show me the plan and **wait for my approval**.
- Never ask me to paste passwords, AWS secret keys or tokens into chat. Never write secrets into any file that is committed to Git (see Section 8).
- Keep `PROGRESS.md` updated at the end of every task (done / in progress / next / known issues). At the start of every session, read `PROGRESS.md` first.
- Prefer simple, readable code with comments over clever code. Pin versions of images and tools.
- If something I ask conflicts with this file or the project brief, tell me before doing it.

## 1. Project brief (summary of the official description)
Take an existing 3-tier web app (frontend, backend, database), put it on GitHub, and build a full DevOps setup around it. Every tool below must be used:

| # | Area | Tools |
|---|------|-------|
| 1 | Version control | Git, GitHub |
| 2 | Containerization | Docker, docker-compose, Docker Hub, AWS EC2 (ECS optional) |
| 3 | Orchestration | Kubernetes, Minikube |
| 4 | Automation | Terraform (IaC), Ansible (config mgmt) |
| 5 | CI/CD | Jenkins AND GitHub Actions |
| 6 | Testing | Playwright (main), Selenium (1–2 tests), Pylenium optional |
| 7 | Monitoring | Prometheus, Grafana (separate from CI/CD) |
| 8 | DevSecOps | SonarQube, Trivy |

Pipeline flow: push to GitHub -> pipeline starts -> SonarQube scan -> build Docker images -> Trivy scan -> UI tests -> push images to registry -> deploy (Docker on EC2 and/or Kubernetes). Infra is created by Terraform and configured by Ansible. Prometheus/Grafana monitor the running app separately.

**Rule: nothing on the servers is set up by hand.** All server setup goes through Terraform + Ansible.

Submission: 50% first (default plan: Modules 1–4), then the full project. (I will confirm the exact 50% scope with my instructor.)

## 2. Accounts and environment (facts)
- GitHub username: `JamalKhan005`. Repo name: `devops-3tier-project` (public is fine for free GitHub Actions minutes).
- Docker Hub username: jk0005
- AWS: account name JK_005 ,account id 726583840574 server is europe stockholm
  `aws ec2 describe-instance-types --filters Name=free-tier-eligible,Values=true --query "InstanceTypes[*].[InstanceType]" --output text | sort`
  Only use types from that output. If my intended types are not available in my region, propose alternatives and ask me.
- Local machine: **Windows 10/11 with WSL2 (Ubuntu) and Docker Desktop (WSL integration on)**. I work **inside the WSL Ubuntu terminal**, with the repo in the Linux home folder (`~/devops-3tier-project`, NOT under `/mnt/c`). All tools (git, terraform, aws, gh, kubectl, minikube, ansible, node) are installed in WSL by `setup-tools.sh`. Run `bash`-style commands only; do not use PowerShell syntax.
- SSH key for EC2 must be generated inside WSL (`~/.ssh/devops-key`, `chmod 600`) so Ansible accepts it.
- Manual steps that only I do: creating accounts, 2-factor setup, `aws configure`, `docker login`, `gh auth login`, taking screenshots. These should already be done before you start (see Section 12 preflight). Do not try to do them for me or ask me to paste secrets.

## 3. The application (3 tiers, each in its own container)
Build a small app (unless I say I'm forking an existing one):
- **Frontend:** simple React or plain HTML/CSS/JS served by Nginx. Pages: login, add item, list items.
- **Backend:** Node.js (Express) REST API: `POST /api/login`, `POST /api/items`, `GET /api/items`, `GET /health`, and `GET /metrics` (Prometheus format, e.g. `prom-client`: request count, response time).
- **Database:** MySQL or PostgreSQL with a persistent volume. Tables: users, items. Seed one demo user via an init script (password from env var, not hardcoded in committed files).
- Include a few backend unit tests (Jest) in addition to UI tests.
- All config (DB host/user/password, ports) via environment variables.

## 4. Repository layout
```
devops-3tier-project/
├── CLAUDE.md
├── PROGRESS.md
├── README.md                  # how to set up and run everything
├── frontend/                  # + Dockerfile
├── backend/                   # + Dockerfile, tests/
├── db/                        # init.sql
├── docker-compose.yml
├── k8s/                       # namespace, deployments, services, configmap, secret (template), pvc, hpa
├── terraform/                 # main.tf, variables.tf, outputs.tf, versions.tf, terraform.tfvars.example
├── ansible/                   # ansible.cfg, inventory (generated), site.yml, roles/
├── monitoring/                # prometheus.yml, alert rules, grafana dashboards/provisioning
├── tests/                     # playwright/ (+ selenium/ , pylenium/ optional)
├── Jenkinsfile
├── .github/workflows/ci.yml
├── sonar-project.properties
├── docs/
│   ├── architecture.md / architecture.png
│   └── screenshots/           # named by module, e.g. m2-docker-ps.png
└── .gitignore                 # MUST ignore: *.tfstate*, .terraform/, *.pem, .env, terraform.tfvars, kubeconfig, secrets
```

## 5. Modules and definition of done

### Module 1 — Version control
- Branches: `main` (protected/stable), `dev`, `feature/*`. Work each module on a feature branch -> PR into `dev` -> PR `dev` into `main`.
- At least several real PRs with review comments (I will review/merge them myself on GitHub). Meaningful commit messages.
- README with prerequisites, setup, run, architecture, and how to run the pipeline.
- Done when: repo pushed, branches + merged PRs visible, README complete.

### Module 2 — Containerization
- Multi-stage, small Dockerfiles for frontend and backend; non-root user where practical; `.dockerignore`.
- `docker-compose.yml` runs all 3 tiers locally with a named volume for the DB and a user-defined network; healthchecks.
- Push images to Docker Hub with version tags (not only `latest`).
- Run the containers on the cloud app-server (EC2) via Ansible + compose. (ECS is optional.)
- Done when: `docker compose up` works locally and on EC2; images visible on Docker Hub.

### Module 3 — Orchestration (Minikube, local)
- Manifests in `k8s/`: Namespace, Deployments (frontend, backend, db), Services, ConfigMap, Secret (commit only a template/example, create the real one via kubectl from env), PersistentVolumeClaim for the DB.
- Show **scaling** (`kubectl scale` and an HPA) and **self-healing** (delete a pod -> it restarts). Document the exact commands in README.
- Done when: all pods Running, app reachable (`minikube service`/port-forward), scaling + self-healing demonstrated.

### Module 4 — Terraform + Ansible
- **Terraform** creates: VPC, public subnet, internet gateway, route table, security groups, key pair (public key from my machine), and 3 EC2 instances (see Section 6). Use variables, outputs (public IPs), tags. Output an Ansible inventory file or the IPs for it.
- **Ansible** roles: `common` (updates, packages, swap file, sysctl e.g. `vm.max_map_count=262144`), `docker`, `jenkins`, `sonarqube` (container), `trivy`, `app_deploy` (pull images + compose up), `node_exporter`, `monitoring` (Prometheus + Grafana containers). Playbooks must be **idempotent**.
- Done when: `terraform apply` + `ansible-playbook site.yml` give me working servers from zero with no manual SSH steps.

### Module 5 — CI/CD
- **Jenkins** (on ci-server) `Jenkinsfile` stages: Checkout -> SonarQube analysis (+ quality gate) -> Build images -> Trivy scan -> UI tests -> Push to Docker Hub -> Deploy to app-server. Triggered by GitHub webhook on push/PR.
- **GitHub Actions** `ci.yml`: on push/PR: build, unit tests, Playwright tests, Trivy scan, push image on `main`.
- Pipeline must **stop on failure** (tests failing, quality gate failing, CRITICAL vulnerabilities).
- Credentials live in Jenkins Credentials / GitHub Secrets only.
- Done when: a push triggers both pipelines and the full flow is green; I also have one deliberately failing run as a screenshot.

### Module 6 — Testing
- Playwright tests for: login, add item, view list (headless in CI). 1–2 Selenium tests for the same flows. Pylenium optional.
- Tests run in Jenkins and GitHub Actions against a freshly started stack (docker compose) and publish a report (HTML/JUnit).

### Module 7 — Monitoring (separate from CI/CD)
- Runs on the dedicated monitoring-server (or a separate namespace/container if I choose the 2-instance option).
- Prometheus scrapes: node-exporter (CPU, memory), cAdvisor (container health), backend `/metrics` (request count, response time).
- Grafana with provisioned datasource + dashboard(s) as code.
- At least one alert rule (e.g. app down for 1m, CPU > 80%). Show it firing.
- Must keep working if Jenkins is stopped.

### Module 8 — DevSecOps
- SonarQube analyzes backend + frontend (`sonar-project.properties`); quality gate enforced in the pipeline.
- Trivy scans the built images; **fail the build on CRITICAL** (`--exit-code 1 --severity CRITICAL`). Report HIGH/CRITICAL in the output. If the base image causes unfixable findings, update/switch base image and tell me.

## 6. Cloud infrastructure plan (AWS)
Three Ubuntu 22.04/24.04 instances created by Terraform (types must be free-plan eligible; confirm with the command in Section 2 first):

| Instance | Suggested type | Runs |
|----------|----------------|------|
| ci-server | m7i-flex.large (8 GB) | Jenkins, SonarQube, Trivy, Docker |
| app-server | c7i-flex.large (4 GB) | App via docker-compose (and Minikube if wanted) |
| monitoring-server | t3.small (2 GB) | Prometheus, Grafana, node-exporter |

- Storage: gp3, 30 GB ci-server, 20 GB others.
- Security group ports: 22 (SSH), 8080 (Jenkins), 9000 (SonarQube), 80 (app), 9090 (Prometheus), 3000 (Grafana), 9100 (node-exporter). **SSH and admin ports restricted to `my_ip_cidr` variable**, not 0.0.0.0/0 (only the app's port 80 may be public).
- Fallback if credits are tight: 2 instances (ci-server + app-server), monitoring in its own containers/namespace on app-server.
- **Cost control:** remind me at the end of every session to run `terraform destroy` (after approval) if I'm done for the day. Suggest AWS Budget alerts. Never create resources outside Terraform (no click-ops), no NAT gateways, no load balancers, no RDS, no unused Elastic IPs.

## 7. How AWS access works (do not skip)
- I create the AWS account and an **IAM user** with programmatic access myself (not root keys). I run `aws configure` locally so credentials are stored in `~/.aws/credentials`.
- Terraform uses those local credentials. Never put access keys in `.tf` files, tfvars that are committed, or chat.
- Generate an SSH key pair locally (`ssh-keygen`), Terraform registers the **public** key; the private key stays on my machine and is git-ignored.

## 8. Secrets policy
- Committed to Git: only templates (`*.example`) with placeholder values.
- Never committed: `.env`, `*.pem`, `terraform.tfvars`, `*.tfstate*`, kubeconfig, tokens, passwords.
- Runtime secrets: environment variables, Jenkins Credentials, GitHub Actions Secrets, Kubernetes Secrets (created from env at deploy time), Ansible Vault for anything Ansible needs.
- If you ever see a secret about to be committed, stop and tell me. If one was committed, tell me to rotate it.

## 9. Suggested working order
1. Setup check (tools installed, accounts/auth working) -> create repo skeleton + `PROGRESS.md`.
2. M1 (app + Git workflow) -> M2 local (Docker, compose, Docker Hub) -> M3 (Minikube).
3. M4 (Terraform + Ansible, which also gives M2's cloud part) — **50% submission point**.
4. M5 + M6 + M8 (pipelines, tests, Sonar, Trivy).
5. M7 (Prometheus/Grafana + alert).
6. Final: README polish, architecture diagram (`docs/architecture.png`), screenshots checklist, full clean run from zero (`terraform apply` -> Ansible -> push -> pipeline green).

## 10. Screenshots checklist (I take these; remind me after each module)
`docs/screenshots/` — running containers (`docker ps`), Docker Hub repo, Kubernetes pods/services, scaling + self-healing, `terraform apply` output + AWS console instances, Ansible run recap, Jenkins pipeline runs (green + one failing), GitHub Actions runs, Playwright/Selenium results, SonarQube dashboard, Trivy report, Prometheus targets, Grafana dashboards, alert firing, GitHub PRs/branches.

## 11. Definition of "project done"
All 8 modules demonstrated; a fresh `terraform apply` + `ansible-playbook` rebuilds everything; pipelines green; dashboards live; README lets someone else reproduce it; all deliverables (repo, README, screenshots, architecture diagram) are present.

## 12. Autonomous run protocol

### Preflight (do this first, before any module)
Run and check each, then report a table of OK/missing. If something is missing, give me the exact fix and wait; if all OK, continue automatically.
- `git --version`, `terraform -version`, `aws --version`, `gh --version`, `docker --version` (and `docker ps` works), `kubectl version --client`, `minikube version`, `ansible --version`, `node --version`.
- `aws sts get-caller-identity` succeeds (AWS credentials configured).
- `gh auth status` succeeds (GitHub logged in).
- `docker info` shows I am logged in to Docker Hub, or `docker login` was done.
- `~/.ssh/devops-key` and `.pub` exist (create with `ssh-keygen -t ed25519 -f ~/.ssh/devops-key -N ""` if missing; this is allowed).
- Detect my public IP with `curl -s https://checkip.amazonaws.com` and use `<ip>/32` as `my_ip_cidr`.
- Run the free-tier instance-type check from Section 2 and choose the instance types from its output.
- Docker Hub username and AWS region: read from Section 2; if still `<FILL_IN>`, ask me once.

### Setup actions you may do yourself
- Create the GitHub repo: `gh repo create JamalKhan005/devops-3tier-project --public --clone` (if it does not exist), set up branches `main` and `dev`, open and (with my later review) merge PRs with `gh pr create`.
- Set GitHub Actions secrets with `gh secret set` only by reading values from my environment/prompting me to type them into the terminal; never echo or store them.
- Create the SSH key pair (above) and the Terraform code that registers its public key.

### Approval gates (STOP and wait for me)
1. `terraform apply` and `terraform destroy` (show the plan first).
2. Anything that would exceed the free-plan instance types or add paid resources (NAT gateway, load balancer, RDS, extra Elastic IPs).
3. Merging PRs into `main` (I review them on GitHub).
4. Any step that needs me to log in or type a secret (aws configure, docker login, Docker Hub/GitHub tokens).
5. Final end-of-session reminder to destroy cloud resources if I am done for the day.

### Everything else: keep going
After the preflight passes, continue through Modules 1 -> 8 in the order of Section 9 without waiting between modules. If a step fails, diagnose and fix it yourself (up to 3 attempts), then report what failed and what you tried. Keep `PROGRESS.md` accurate so I can resume in a new session (read it first, then continue from the next unfinished item).

### Screenshots
add screenshots of commands ran in the terminal or . At the end of each module print exactly which screenshots to take and what filename to save them under in `docs/screenshots/`.
### dashboards 
i need dashboards eg graphana , sonar qube etc 
