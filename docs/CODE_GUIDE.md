# CarVault - Code and File Guide (every tool, every file)

Written for: you (to explain the project in the viva) and for the examiners (to see why each file exists).
No passwords are in this document.

## 1. The big picture

CarVault is a small car-inventory web app with three tiers (frontend, backend, database). Around it I built a full DevOps toolchain:

- **Git/GitHub** keeps the code and runs GitHub Actions.
- **Docker** packages each tier into an image; **docker-compose** runs the three together.
- **Docker Hub** stores the images (user jk0005).
- **Kubernetes (Minikube)** runs the same app locally with scaling and self-healing.
- **Terraform** creates the AWS servers and network.
- **Ansible** configures the servers (Docker, Jenkins, SonarQube, Trivy, app, monitoring).
- **Jenkins** and **GitHub Actions** are the two CI/CD pipelines.
- **Playwright, Selenium, Jest** are the tests.
- **SonarQube** and **Trivy** are the security and quality checks.
- **Prometheus** and **Grafana** monitor the running app.

### 1.1 What is local, what is on AWS, what is automated

| Part | Where it runs | How it gets there | Automated? |
|---|---|---|---|
| Source code, branches, pull requests | GitHub | git push | Yes, push starts the pipelines |
| Local app (docker-compose) | Your laptop (WSL + Docker Desktop), http://localhost:8081 | docker compose up -d | One command |
| Kubernetes app | Minikube on your laptop | kubectl apply -f k8s/ | One command |
| AWS network and 3 EC2 servers | AWS eu-north-1 (Stockholm) | Terraform | Yes (terraform apply) |
| Docker, Jenkins, SonarQube, Trivy, app, Prometheus, Grafana on the servers | The 3 EC2 servers | Ansible | Yes (ansible-playbook site.yml) |
| Real running app | app-server on AWS, port 80 | Jenkins deploy stage (SSH + docker compose) | Yes, on every push to main |
| Jenkins pipeline | ci-server on AWS | GitHub webhook | Yes |
| GitHub Actions pipeline | GitHub's own runners | .github/workflows/ci.yml | Yes |
| Docker Hub images | Docker Hub (cloud) | docker push from the pipelines | Yes, on main |
| Monitoring | monitoring-server on AWS | Ansible | Yes |

Important: there are **three separate copies of the app**, each with its own database: the AWS one (the real one, deployed by the pipeline), the local docker-compose one, and the Minikube one.

### 1.2 The flow in one line

git push -> GitHub webhook -> Jenkins -> unit tests -> SonarQube quality gate -> build images -> Trivy scan -> Playwright UI tests -> push to Docker Hub -> deploy to app-server -> Prometheus/Grafana watch it.

If any stage fails, the later stages do not run.

### 1.3 The three AWS servers

| Server | Type | Runs |
|---|---|---|
| ci-server | m7i-flex.large | Jenkins (8080), SonarQube (9000), Trivy, Docker |
| app-server | c7i-flex.large | The app via docker-compose (port 80), node-exporter, cAdvisor |
| monitoring-server | t3.small | Prometheus (9090), Grafana (3000), node-exporter |

## 2. Repository map

| Path | Purpose |
|---|---|
| backend/ | Node.js API, its Dockerfile and Jest tests |
| frontend/ | The web page served by nginx, its Dockerfile |
| db/ | SQL schema |
| docker-compose.yml | Runs all three tiers |
| k8s/ | Kubernetes manifests |
| terraform/ | AWS infrastructure as code |
| ansible/ | Server configuration as code |
| monitoring/ | Grafana dashboard and provisioning |
| tests/ | Playwright and Selenium tests |
| Jenkinsfile, .github/workflows/ci.yml | The two pipelines |
| sonar-project.properties | SonarQube settings |
| scripts/ | Helper scripts (start/stop, webhook, documents) |
| docs/ | Guides, diagram, screenshots |

## 3. The application (3 tiers)

### 3.1 backend/src/app.js - the REST API
Why it exists: this is the business logic. It is written as a function `createApp(pool)` so tests can pass a fake database.

What it does:
- `POST /api/login` checks the bcrypt password hash and returns a JWT token.
- `POST /api/register` creates a user (validates username and password length).
- `GET/POST /api/items`, `PUT/DELETE /api/items/:id` manage cars (need a valid token).
- `GET /health` checks the database (used by Docker, Kubernetes and the pipeline).
- `GET /metrics` exposes Prometheus metrics (request count and response time).

Code inside:

```
const requestCount = new client.Counter({
  name: 'http_requests_total',
  labelNames: ['method', 'route', 'status'],
});
```

This counter is what Prometheus and Grafana graph as "requests per second".

### 3.2 backend/src/server.js - the entry point
Why: connects to MySQL (retries up to 30 times because the database starts slower), creates the tables if missing, seeds the demo user from environment variables (never hardcoded) and starts the server.

```
const pass = process.env.DEMO_PASSWORD;
const hash = await bcrypt.hash(pass, 10);
```

### 3.3 backend/package.json
Lists the pinned dependencies (express, mysql2, bcryptjs, jsonwebtoken, prom-client) and the test script (`jest --coverage` with a JUnit report). Versions are pinned on purpose so builds are repeatable.

### 3.4 backend/tests/app.test.js
15 Jest unit tests. They use a fake database pool so no MySQL is needed. They check login, register, item CRUD, health and metrics.

### 3.5 frontend/index.html, style.css, app.js
Plain HTML/CSS/JavaScript (no framework). Pages: login/sign-up, add car, list cars, edit and delete. `app.js` calls `/api/...` and stores the token in the browser.

### 3.6 db/init.sql
Creates the `users` and `items` tables on the first start of an empty MySQL volume.

```
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) UNIQUE NOT NULL,
  password_hash VARCHAR(100) NOT NULL ...
```

Database: **MySQL 8.4** (the app). SonarQube has its own separate PostgreSQL.

### 3.7 .env.example
Template of the environment variables (DB name, user, passwords, JWT secret). The real `.env` is git-ignored. It shows how all config is passed through environment variables.

## 4. Docker part (9 files)

| File | Why it exists |
|---|---|
| backend/Dockerfile | Builds the backend image |
| frontend/Dockerfile | Builds the frontend (nginx) image |
| docker-compose.yml | Runs db + backend + frontend together |
| .dockerignore, backend/.dockerignore, frontend/.dockerignore | Keep junk (node_modules, tests, .env) out of the images |
| ansible/roles/sonarqube/templates/docker-compose.yml.j2 | Runs SonarQube + its PostgreSQL on the ci-server |
| ansible/roles/monitoring/templates/docker-compose.yml.j2 | Runs Prometheus + Grafana on the monitoring-server |

**Dockerfile vs docker-compose.yml:** a Dockerfile is the recipe for ONE image. docker-compose.yml describes how to RUN several containers together (network, volume, ports, environment, start order).

### 4.1 backend/Dockerfile
Multi-stage: the first stage installs dependencies, the second stage copies only what is needed. This keeps the image small. It runs as the non-root `node` user, patches OS packages, removes npm (fewer vulnerabilities for Trivy) and has a healthcheck.

```
FROM node:22-alpine3.21 AS build
RUN npm ci --omit=dev
...
FROM node:22-alpine3.21
USER node
HEALTHCHECK CMD wget -qO- http://127.0.0.1:3000/health || exit 1
CMD ["node", "src/server.js"]
```

### 4.2 frontend/Dockerfile
Uses `nginx-unprivileged` (runs as non-root on port 8080), copies the static files and the nginx config.

### 4.3 frontend/nginx.conf - what nginx does here
nginx is a web server. Here it does two jobs: it serves the HTML/CSS/JS files, and it acts as a reverse proxy that forwards `/api/` and `/health` to the backend container. That is why the browser only talks to one address and there is no CORS trouble.

```
location /api/ { proxy_pass http://backend:3000; }
location /     { try_files $uri $uri/ /index.html; }
```

`backend` is the service name; Docker (and Kubernetes) DNS resolves it.

### 4.4 docker-compose.yml
Why: one command starts the whole app. Key points:
- **db** uses `mysql:8.4` with a named volume `db_data` so data survives restarts, and `init.sql` is mounted into the init folder.
- **backend** waits for a healthy db (`depends_on: condition: service_healthy`).
- **frontend** waits for a healthy backend and publishes the port (80 on AWS, 8081 locally).
- A user-defined network `appnet` lets containers find each other by name.
- Passwords come from `.env` (`${DB_PASSWORD:?set in .env}` fails loudly if missing).
- `restart: unless-stopped` brings containers back after a reboot.

```
backend:
  image: ${DOCKERHUB_USER:-jk0005}/carvault-backend:${IMAGE_TAG:-latest}
  depends_on:
    db: { condition: service_healthy }
```

### 4.5 Docker Hub
Images are pushed as `jk0005/carvault-backend` and `jk0005/carvault-frontend` with version tags (1.0.0, 1.1.0, 1.2.0, Jenkins tags like 5-6e0eec6, GitHub Actions tags like gha-57) and `latest`.

## 5. Kubernetes part (Minikube, local) - 7 files in k8s/

Why: to show orchestration - scaling, self-healing and health checks. It runs on your laptop only. Apply order is the file number.

| File | What it does |
|---|---|
| 00-namespace.yaml | Creates the `carvault` namespace (a separate room for the app) |
| 01-configmap.yaml | Non-secret settings (DB host, name, user) |
| 02-secret.example.yaml | Template for secrets. The real secret is created with `kubectl create secret` from environment variables and never committed |
| 03-db.yaml | MySQL Deployment + 1Gi PersistentVolumeClaim + Service |
| 04-backend.yaml | Backend Deployment (2 replicas) + Service |
| 05-frontend.yaml | Frontend Deployment (2 replicas) + NodePort Service (30080) |
| 06-hpa.yaml | HorizontalPodAutoscaler for the backend |

### 5.1 Key code

Secret from environment (not committed):

```
kubectl -n carvault create secret generic carvault-secret \
  --from-literal=DB_PASSWORD=$DB_PASSWORD ...
```

Backend deployment - replicas, probes and resource limits:

```
spec:
  replicas: 2
  ...
  readinessProbe: { httpGet: { path: /health, port: 3000 } }
  livenessProbe:  { httpGet: { path: /health, port: 3000 } }
  resources: { requests: { cpu: 50m, memory: 96Mi }, limits: { cpu: 500m, memory: 256Mi } }
```

- **Readiness probe:** traffic is only sent to a pod when /health says OK.
- **Liveness probe:** if /health keeps failing, Kubernetes restarts the pod.

Autoscaling:

```
minReplicas: 2
maxReplicas: 5
averageUtilization: 60     # add pods when average CPU is above 60%
```

### 5.2 Demonstrations
- **Self-healing:** `kubectl delete pod <backend-pod> -n carvault` then `kubectl get pods -n carvault -w` - a new pod appears by itself.
- **Scaling:** `kubectl scale deployment backend --replicas=4 -n carvault`.
- **HPA:** `kubectl get hpa -n carvault`.
- **Open the app:** `minikube service frontend -n carvault --url`.

Note: after a Minikube start the frontend pods may restart once or twice (nginx cannot find the backend yet). They recover by themselves in about 2 minutes.

## 6. Terraform part (AWS infrastructure) - terraform/

Why: Terraform creates the servers and network from code, so nothing is clicked by hand and everything can be rebuilt or destroyed with one command. It creates 13 resources.

| File | What it does |
|---|---|
| versions.tf | Pins Terraform and provider versions (aws, http, local); sets region and default tags |
| variables.tf | Inputs: region, my_ip_cidr, instance types, network ranges, key path |
| main.tf | All resources (below) |
| outputs.tf | Prints the public IPs and URLs after apply |
| terraform.tfvars.example | Template; the real terraform.tfvars (with my IP) is git-ignored |
| .terraform.lock.hcl | Locks provider versions |

### 6.1 main.tf resources
- VPC, public subnet, internet gateway, route table and association.
- Security groups: **admin** (SSH and admin ports only from my IP, port 80 public), **internal** (servers talk to each other), **github_webhook** (GitHub's IP ranges to Jenkins 8080).
- Key pair (only the PUBLIC key is registered).
- Three EC2 instances created with one `for_each` loop (ci-server, app-server, monitoring-server), encrypted gp3 disks, IMDSv2 required.
- A generated Ansible inventory file (`ansible/inventory/hosts.ini`).

```
resource "aws_instance" "server" {
  for_each      = local.servers
  instance_type = each.value.type
  metadata_options { http_tokens = "required" }
  root_block_device { volume_type = "gp3"  encrypted = true }
}
```

Security rule: admin ports are limited to `var.my_ip_cidr`:

```
dynamic "ingress" {
  for_each = { ssh = 22, jenkins = 8080, sonarqube = 9000, prometheus = 9090, grafana = 3000 }
  ...
  cidr_blocks = [var.my_ip_cidr]
```

The inventory file is generated so Terraform hands the IPs straight to Ansible:

```
ci-server ansible_host=${aws_instance.server["ci-server"].public_ip} private_ip=...
```

### 6.2 Why terraform apply is needed after each restart
Stopped EC2 servers get new public IPs on start (no Elastic IP, which would cost money). Terraform refreshes the new IPs into the inventory file. The servers' private IPs never change, and the servers talk to each other over those.

## 7. Ansible part (server configuration) - ansible/

Why: Ansible turns the empty servers into working ones. It is idempotent - running it twice changes nothing the second time. 24 tracked files.

### 7.1 Top-level files

| File | What it does |
|---|---|
| ansible.cfg | Inventory path, vault password file, SSH speed-ups |
| site.yml | The master playbook: runs roles in the right order on the right servers |
| requirements.yml | Extra collections (community.docker, ansible.posix, community.general) |
| group_vars/all/vars.yml | Non-secret settings (Docker Hub user, folders, Jenkins plugin list) |
| group_vars/all/vault.yml.example | Template for the encrypted secrets file. The real vault.yml is encrypted and git-ignored |
| inventory/hosts.ini | Generated by Terraform (git-ignored) |

site.yml order:

```
- hosts: all        roles: common, docker, node_exporter
- hosts: ci         Jenkins deploy key
- hosts: app        roles: app_deploy
- hosts: monitoring roles: monitoring
- hosts: ci         roles: trivy, sonarqube, jenkins
```

### 7.2 The 8 roles

| Role | Files | What it does |
|---|---|---|
| common | tasks/main.yml | apt update, base packages, 2 GB swap file, kernel settings (`vm.max_map_count=262144` needed by SonarQube) |
| docker | tasks/main.yml | Installs Docker and compose, enables the service, Docker Hub login |
| node_exporter | tasks/main.yml | Installs node-exporter (:9100) and runs cAdvisor (:8082) for container metrics |
| trivy | tasks/main.yml, defaults/main.yml | Installs the pinned Trivy version (0.77.0) |
| sonarqube | tasks/main.yml, templates/docker-compose.yml.j2 | Runs SonarQube + PostgreSQL in Docker, changes the default admin password, makes a token for Jenkins |
| jenkins | tasks/main.yml, tasks/deploy_key.yml, handlers/main.yml, defaults/main.yml, templates/casc.yaml.j2 | Installs Jenkins, its plugins and its whole configuration as code |
| app_deploy | tasks/main.yml, templates/env.j2 | Copies compose file and schema, writes .env from the vault, starts the app |
| monitoring | tasks/main.yml, handlers/main.yml, files/alerts.yml, templates/prometheus.yml.j2, templates/docker-compose.yml.j2 | Runs Prometheus + Grafana, loads alert rules and the dashboard |

### 7.3 Code examples

Swap file that is only created once (`creates:` makes it idempotent):

```
- name: Create swap file
  ansible.builtin.command: fallocate -l {{ swap_size_mb }}M /swapfile
  args: { creates: /swapfile }
```

Secrets are written from the encrypted vault with `no_log` so they never show in output:

```
- name: Write .env with secrets from the vault
  ansible.builtin.template: { src: env.j2, dest: "{{ app_dir }}/.env", mode: "0600" }
  no_log: true
```

Jenkins is configured as code (JCasC), so no one clicks through a setup wizard. The template creates the admin user, the credentials (Docker Hub, SonarQube token, SSH key to app-server) and the Multibranch pipeline job:

```
multibranchPipelineJob('carvault') {
  ...
  headWildcardFilter { includes('main dev demo/* PR-*') }
  factory { workflowBranchProjectFactory { scriptPath('Jenkinsfile') } }
}
```

Prometheus targets are generated from the inventory, so a new server is monitored automatically:

```
{% for h in groups['all'] %}
  - targets: ['{{ hostvars[h].private_ip }}:9100']
{% endfor %}
```

Ansible Vault: secrets live in `ansible/group_vars/all/vault.yml` (encrypted, password in `ansible/.vault_pass`, both git-ignored).

## 8. Jenkins (CI/CD on the ci-server)

### 8.1 Jenkinsfile - the pipeline
Why: it defines the full flow as code, in the repo. Every tool runs inside a container so the server needs only Docker and Trivy.

| Stage | What it does | Stops the pipeline when |
|---|---|---|
| Checkout | Gets the code | - |
| Backend unit tests | Jest in a Node container | a test fails |
| SonarQube analysis + quality gate | Scans the code and waits for the gate | the gate fails |
| Build images | docker build for backend and frontend | the build fails |
| Trivy scan | Lists HIGH and CRITICAL, fails on CRITICAL | a CRITICAL vulnerability exists |
| UI tests (Playwright) | Starts the stack with compose and runs the browser tests | a UI test fails |
| Push to Docker Hub | Pushes tagged images (main only) | - |
| Deploy to app-server | SSH, pull new images, compose up (main only) | health check fails |

```
trivy image --severity CRITICAL --exit-code 1 $DOCKERHUB_USER/carvault-$i:$IMAGE_TAG
```

```
stage('Push to Docker Hub') {
  when { expression { env.GIT_BRANCH in ['origin/main', 'main'] } }
```

Credentials come from Jenkins Credentials (dockerhub, sonar-token, app-server-ssh, github-token) - never from the repo.

### 8.2 Multibranch behaviour
The Jenkins job `carvault` is a Multibranch Pipeline: it builds `main`, `dev`, `demo/*` branches and pull requests (`PR-*`). A GitHub webhook (`http://<ci-ip>:8080/github-webhook/`) triggers it on every push and pull request; a 30-minute scan is the fallback. Only `main` pushes images and deploys.

## 9. GitHub Actions - .github/workflows/ci.yml
Why: the second pipeline, run on GitHub's own servers. It triggers on pushes to main, dev, feature/** and on pull requests.

Steps: checkout -> backend unit tests -> build images -> Trivy scan (fail on CRITICAL) -> start the stack with compose -> Playwright -> Selenium -> upload the report -> push images to Docker Hub (main only).

```
- uses: aquasecurity/trivy-action@v0.36.0
  with: { image-ref: "jk0005/carvault-backend:ci", severity: CRITICAL, exit-code: "1" }
```

Secrets (`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`) are GitHub Secrets, never in the file.

## 10. Testing - tests/ and backend/tests/

| File | Tool | What it checks |
|---|---|---|
| backend/tests/app.test.js | Jest (15 tests) | API logic with a fake database |
| tests/playwright/carvault.spec.js | Playwright (9 tests) | Browser: wrong password, login, add car, search, sign-up, change status, edit, delete, form layout |
| tests/playwright/playwright.config.js | Playwright | Headless mode, HTML and JUnit reports |
| tests/playwright/package.json | Playwright | Dependencies |
| tests/playwright/shoot.js, shoot_all.js | Playwright | Not tests - they take the documentation screenshots |
| tests/selenium/test_carvault.py | Selenium + pytest (2 tests) | Login and add-car flows |
| tests/selenium/requirements.txt | Selenium | Pinned dependencies |

```
await page.fill('#username', USER);
await page.click('#login-btn');
await expect(page.locator('#app-view')).toBeVisible();
```

Test passwords come from environment variables.

## 11. DevSecOps

### 11.1 sonar-project.properties - SonarQube
Tells the scanner what to analyse (`backend/src` and `frontend`), where the coverage report is, and `sonar.qualitygate.wait=true` so the pipeline stops if the quality gate fails. SonarQube Community 10.7 runs on the ci-server (port 9000) using the standard "Sonar way" gate.

### 11.2 Trivy
Installed on the ci-server by the `trivy` Ansible role and run in the Jenkinsfile and in GitHub Actions. It scans the built images for known vulnerabilities. Rule: any CRITICAL fails the build; HIGH is reported. Last result: 0 CRITICAL, 3 HIGH.

## 12. Monitoring - monitoring/ and the monitoring role

| File | What it does |
|---|---|
| monitoring/grafana/dashboards/carvault.json | The "CarVault Overview" dashboard as code (app, servers, containers, pods, requests) |
| monitoring/grafana/provisioning/datasources/datasource.yml | Auto-connects Grafana to Prometheus |
| monitoring/grafana/provisioning/dashboards/dashboards.yml | Auto-loads the dashboard files |
| ansible/roles/monitoring/files/alerts.yml | Alert rules |
| ansible/roles/monitoring/templates/prometheus.yml.j2 | What Prometheus scrapes |
| scripts/gen_dashboard.py | Generates the dashboard JSON (28 panels) |

Prometheus scrapes 8 targets: itself, node-exporter on 3 servers (CPU and memory), cAdvisor on 3 servers (container health) and the backend `/metrics` (request count and response time).

Alert rules: AppDown (backend unreachable for 1 minute), HighCPU (above 80%), HighMemory (above 90%), HighErrorRate (5xx errors).

```
- alert: AppDown
  expr: up{job="carvault-backend"} == 0
  for: 1m
```

Monitoring runs on its own server, so it keeps working if Jenkins is stopped.

### 12.1 Containers and Kubernetes pods in Grafana
The dashboard "CarVault Overview" has 5 rows: App overview, Servers, Docker containers, Kubernetes pods, Requests.

- **Containers running per server** come from cAdvisor (runs on every server, port 8082):
```
count by (host) (container_memory_working_set_bytes{id=~"/system.slice/docker-.*scope"})
```
- **Kubernetes pods** live in Minikube on the laptop, which the AWS Prometheus cannot reach. So two small pods run in a separate `monitoring` namespace in Minikube:

| File | What it does |
|---|---|
| k8s/monitoring/kube-state-metrics.yaml | kube-state-metrics + read-only RBAC: turns pods, deployments and the HPA into metrics |
| k8s/monitoring/prometheus-agent.yaml | Prometheus in agent mode: scrapes kube-state-metrics and pushes (remote_write) to the AWS Prometheus |
| scripts/k8s-monitoring.sh | Creates the agent config with the current monitoring-server IP and applies both files (run by aws-start.sh) |

The AWS Prometheus accepts the pushed data because of the flag `--web.enable-remote-write-receiver` in `ansible/roles/monitoring/templates/docker-compose.yml.j2`. Port 9090 is open only to my IP.

Pod panels use queries such as:
```
sum(kube_pod_status_phase{namespace="carvault",phase="Running"})
kube_deployment_status_replicas_available{namespace="carvault"}
```

## 13. Helper scripts - scripts/

| Script | What it does |
|---|---|
| aws-start.sh | One command to restart everything: updates my IP, starts servers, terraform apply, Ansible on the ci-server, new webhook, local app, Minikube, health checks |
| aws-stop.sh | Stops the compose app, Minikube and the 3 EC2 servers (data kept) |
| create-webhook.sh | Creates the GitHub webhook to Jenkins (removes the old one) and the Actions secrets |
| init-secrets.sh | Generates random passwords into the encrypted vault |
| set-github-token.sh | Stores a GitHub token typed by you (hidden input) into the vault |
| write-access.sh | Builds the git-ignored access table docs/ACCESS.md |
| make_private_guide.sh | Builds the git-ignored private logins Word document |
| capture_screens.sh | Takes screenshots of every tool |
| gen_dashboard.py | Generates the Grafana dashboard JSON |
| make_architecture.py | Draws docs/architecture.png |
| make_report.py | Builds the project report Word document |
| md_to_docx.py | Converts a Markdown guide into Word |

## 14. Other files

| File | Why it exists |
|---|---|
| README.md | How to set up and run everything |
| PROGRESS.md | Progress log (done / next / known issues) |
| CLAUDE.md | The project brief and rules I followed |
| .gitignore | Keeps secrets out of Git: .env, tfstate, terraform.tfvars, vault files, *.pem |
| docs/architecture.md, architecture.png | The architecture explanation and diagram |
| docs/GUIDE.md, DEMO_COMMANDS.md, LOGINS_TEMPLATE.md | Operating guide, demo commands, logins template (the real logins file is git-ignored) |

## 15. Secrets policy (viva answer)
- Committed: only templates (`.env.example`, `terraform.tfvars.example`, `vault.yml.example`, `02-secret.example.yaml`).
- Never committed: `.env`, `terraform.tfvars`, `*.tfstate`, `vault.yml`, `.vault_pass`, SSH keys, tokens.
- At run time: Ansible Vault (servers), Jenkins Credentials, GitHub Secrets, Kubernetes Secrets created from environment variables.

## 16. Quick answers for the viva
- **Why multi-stage Docker builds?** Small images with fewer vulnerabilities.
- **Why nginx?** Serves the static site and proxies /api to the backend.
- **Why a named volume?** Database data survives container restarts.
- **Why Kubernetes if compose works?** Self-healing, scaling, health probes, rolling updates.
- **Why Terraform and Ansible?** Terraform creates the servers, Ansible configures them; both are repeatable code.
- **What does idempotent mean?** Running it again changes nothing if everything is already right.
- **Why two pipelines?** Jenkins is the self-hosted pipeline that deploys to AWS; GitHub Actions is the cloud pipeline that checks every push and pull request.
- **How does a push become a deployment?** Webhook -> Jenkins -> tests, Sonar, Trivy, UI tests -> push images -> SSH deploy on main.
- **Where is the app?** The real one runs on the AWS app-server; the local compose and Minikube copies are for development and the Kubernetes demo.
