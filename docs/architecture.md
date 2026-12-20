# CarVault - Architecture

![Architecture diagram](architecture.png)

## The three tiers (each in its own container)
| Tier | Technology | Port | Notes |
|---|---|---|---|
| Frontend | nginx-unprivileged serving plain HTML/CSS/JS | 80 (8080 in the container) | Login, Create account, add / edit / status / delete cars. Proxies `/api` to the backend |
| Backend | Node.js 22 + Express | 3000 | `POST /api/register`, `POST /api/login`, `GET/POST /api/items`, `PUT/DELETE /api/items/:id`, `GET /health`, `GET /metrics` (prom-client). JWT + bcrypt |
| Database | MySQL 8.4 | 3306 (internal only) | Tables `users`, `items`; named volume so data survives restarts; demo user seeded from env vars |

All configuration (DB host, user, password, JWT secret, ports) comes from environment variables. Images are multi-stage and run as a non-root user; Trivy scans them for CRITICAL vulnerabilities.

## Request flow
Browser -> `http://<app-ip>:80` -> nginx -> `/api/*` -> Express -> MySQL. Express exposes `/metrics`, which Prometheus scrapes.

## CI/CD flow (two independent pipelines)
1. A developer pushes a `feature/*` branch and opens a pull request into `dev` (later `dev` -> `main`).
2. GitHub sends a webhook to Jenkins (`:8080/github-webhook/`) and starts GitHub Actions.
3. **Jenkins** (Multibranch Pipeline on the ci-server): Checkout -> Jest -> SonarQube analysis + quality gate -> build images -> Trivy scan (fails on CRITICAL) -> Playwright UI tests -> push to Docker Hub (main only) -> deploy to the app-server over SSH (main only).
4. **GitHub Actions**: unit tests -> build -> Trivy gate -> compose stack -> Playwright + Selenium -> push to Docker Hub (main only).
5. Any failing test, failed quality gate or CRITICAL vulnerability stops the pipeline; later stages are skipped.

## Infrastructure flow
- **Terraform** creates: VPC, public subnet, internet gateway, route table, 3 security groups, key pair, and 3 EC2 instances (ci-server, app-server, monitoring-server; Ubuntu 24.04, encrypted gp3 disks, IMDSv2). It also writes the Ansible inventory and prints the IPs.
- **Ansible** configures every server (roles: common, docker, node_exporter + cAdvisor, trivy, sonarqube, jenkins, app_deploy, monitoring). Playbooks are idempotent. Secrets live in an encrypted Ansible Vault file that is never committed.
- Nothing on the servers is set up by hand.

## Monitoring (separate from CI/CD)
Prometheus (monitoring-server) scrapes node-exporter (CPU, memory), cAdvisor (containers) and the backend `/metrics` (request count, latency). Grafana has a provisioned data source and the dashboard "CarVault Overview". Alert rules: AppDown, HighCPU, HighMemory, HighErrorRate. Monitoring keeps working if Jenkins is stopped.

## Network and security
| Port | Open to | Used for |
|---|---|---|
| 80 | everyone | the app |
| 22, 9000, 9090, 3000, 9100, 8082 | only the owner's IP (`my_ip_cidr`) | SSH, SonarQube, Prometheus, Grafana, exporters |
| 8080 | owner's IP + GitHub webhook ranges | Jenkins |
| all ports | inside the VPC | server-to-server traffic (scraping, deploy) |

Secrets: Ansible Vault, Jenkins Credentials, GitHub Secrets. `.env`, `terraform.tfvars`, `*.tfstate*`, `*.pem`, `vault.yml` and `docs/ACCESS.md` are git-ignored.

## Local Kubernetes (Minikube)
The same three tiers as Deployments and Services in the `carvault` namespace, a ConfigMap, a Secret created from `.env` at deploy time, a PersistentVolumeClaim for the database and a HorizontalPodAutoscaler for the backend. Scaling (`kubectl scale`, 2 -> 4 -> 2) and self-healing (delete a pod, it is recreated) are demonstrated in the report.
