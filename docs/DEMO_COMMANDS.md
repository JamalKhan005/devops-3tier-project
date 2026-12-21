# CarVault - Demo Commands: what runs where, and how to show it

This document has no passwords. Server addresses (IPs) change every time the servers are stopped and started: use the values in `docs/ACCESS.md` (or run `cd ~/devops-3tier-project/terraform && terraform output`). In the commands below, replace `<APP_IP>`, `<CI_IP>` and `<MON_IP>` with the addresses from `terraform output` (app_server_ip, ci_server_ip, monitoring_server_ip).

Open a WSL Ubuntu terminal and start every session with:
```bash
cd ~/devops-3tier-project
```

## 1. What is on what

| Part | Where it runs | Address / how to reach it |
|---|---|---|
| Source code, branches, pull requests | GitHub (cloud) | https://github.com/JamalKhan005/devops-3tier-project |
| GitHub Actions pipeline | GitHub-hosted runner (cloud) | Repo > Actions tab |
| Docker images (carvault-backend, carvault-frontend) | Docker Hub (cloud) | https://hub.docker.com/u/jk0005 |
| App on your laptop (docker compose) | WSL + Docker Desktop | http://localhost:8081 |
| Kubernetes (Minikube) | Your laptop | `minikube service frontend -n carvault --url` |
| The app in the cloud (frontend, backend, MySQL) | AWS app-server | http://<APP_IP> |
| Jenkins pipeline | AWS ci-server | http://<CI_IP>:8080 |
| SonarQube (code quality) | AWS ci-server | http://<CI_IP>:9000 |
| Trivy (image vulnerability scan) | AWS ci-server (command line) | `ssh` to the ci-server |
| Prometheus | AWS monitoring-server | http://<MON_IP>:9090 |
| Grafana | AWS monitoring-server | http://<MON_IP>:3000 |
| Terraform (creates the servers) and Ansible (configures them) | Your laptop | folders `terraform/` and `ansible/` |

The three servers were created by Terraform and configured by Ansible; nothing was set up by hand.

![Architecture](architecture.png)

## 2. Show each part by command

### 2.1 Git and GitHub
```bash
git branch -r                      # all branches on GitHub (main, dev, feature/*)
git log --oneline --graph -n 15 origin/main      # history with merge commits from pull requests
gh pr list --state all --limit 10  # pull requests (merged = done through the review workflow)
gh run list --limit 5              # GitHub Actions runs (success / failure)
```
What to say: work happens on feature branches, goes into `dev` by pull request, then into `main` by pull request. `main` is protected: it only accepts pull requests.

### 2.2 Docker (local)
```bash
docker compose ps                  # 3 containers: frontend, backend, db - all "healthy"
docker images | grep carvault      # images with version tags (1.0.0, 1.1.0, 1.2.0, latest)
curl -s http://localhost:8081/health      # {"status":"ok"}
```
Open http://localhost:8081 and log in as `admin` (password in `.env`).

### 2.3 Docker Hub
Open https://hub.docker.com/r/jk0005/carvault-backend/tags in the browser (tags such as `5-6e0eec6` are pushed by Jenkins, `gha-57` by GitHub Actions). Or by command:
```bash
curl -s "https://hub.docker.com/v2/repositories/jk0005/carvault-backend/tags?page_size=6" | python3 -c "import sys,json;print([t['name'] for t in json.load(sys.stdin)['results']])"
```

### 2.4 Kubernetes (Minikube)
```bash
kubectl -n carvault get pods,svc,hpa             # pods Running, services, autoscaler
minikube service frontend -n carvault --url      # address of the app inside Kubernetes
kubectl -n carvault scale deploy/backend --replicas=4     # scaling
kubectl -n carvault get pods -l app=backend               # 4 pods
kubectl -n carvault scale deploy/backend --replicas=2     # back to 2
kubectl -n carvault delete pod -l app=backend --wait=false; kubectl -n carvault get pods -w    # self-healing (Ctrl+C to stop watching)
```
What to say: Kubernetes keeps the desired number of pods; delete one and a new one is created at once.

### 2.5 Terraform and Ansible (infrastructure)
```bash
cd terraform && terraform output && cd ..        # the 3 server IPs and URLs
terraform -chdir=terraform state list            # the 13 resources Terraform manages
aws ec2 describe-instances --region eu-north-1 --query 'Reservations[].Instances[].[Tags[?Key==`Name`]|[0].Value,State.Name,PublicIpAddress]' --output table
ls ansible/roles                                 # common docker jenkins sonarqube trivy app_deploy node_exporter monitoring
cd ansible && ansible-playbook site.yml --check --limit app 2>&1 | tail -5; cd ..     # idempotent: shows "changed=0" when nothing needs doing
```
What to say: Terraform creates the VPC, firewall rules and three servers; Ansible installs and configures everything on them; running it again changes nothing (idempotent).

### 2.6 The app in the cloud (EC2)
```bash
curl -s http://<APP_IP>/health                                       # {"status":"ok"}
ssh -i ~/.ssh/devops-key ubuntu@<APP_IP> 'docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}"'
```
The image tag on the server (for example `5-6e0eec6`) is the Jenkins build number and commit that was deployed.

### 2.7 DevSecOps: Trivy and SonarQube

![SonarQube quality gate](screenshots/m8-sonarqube-dashboard.png)

```bash
ssh -i ~/.ssh/devops-key ubuntu@<CI_IP> 'trivy image --severity CRITICAL,HIGH --scanners vuln jk0005/carvault-backend:latest | grep -E "Total|jk0005"'
```
Expected: `CRITICAL: 0` (the pipeline fails the build on any CRITICAL finding). SonarQube: open http://<CI_IP>:9000 > Projects > CarVault > main: **Quality Gate: Passed**.

### 2.8 Monitoring: Prometheus and Grafana

![Grafana dashboard](screenshots/m7-grafana-dashboard.png)

```bash
curl -s "http://<MON_IP>:9090/api/v1/query?query=up" | python3 -c "import sys,json;r=json.load(sys.stdin)['data']['result'];print('targets up:',sum(x['value'][1]=='1' for x in r),'/',len(r))"
```
In the browser: Prometheus http://<MON_IP>:9090/targets (all UP) and /alerts; Grafana http://<MON_IP>:3000 > Dashboards > CarVault Overview (set the time range to "Last 1 hour").

Show the alert firing (optional, takes about 2 minutes):
```bash
ssh -i ~/.ssh/devops-key ubuntu@<APP_IP> docker stop carvault-backend-1       # app goes down
# wait 1-2 minutes, open Prometheus > Alerts: AppDown is FIRING, and the Grafana "Firing alerts" tile turns red
ssh -i ~/.ssh/devops-key ubuntu@<APP_IP> docker start carvault-backend-1      # restore the app
```

## 3. Live demo: change code in a branch, commit, and the pipeline starts by itself

Both Jenkins and GitHub Actions start automatically when GitHub receives your push or pull request. Nobody presses a button.

### Step 1 - make a small change on a new branch
```bash
cd ~/devops-3tier-project
git checkout dev && git pull
git checkout -b demo/live                          # branches starting with demo/ are picked up by Jenkins
echo "live demo $(date)" >> docs/live-demo.txt     # any small change
git add docs/live-demo.txt
git commit -m "Live demo: small change to trigger the pipeline"
git push -u origin demo/live
```

### Step 2 - open a pull request (this starts both pipelines)
```bash
gh pr create --base dev --title "LIVE DEMO (do not merge)" --body "Viva demo"
```

### Step 3 - watch the pipelines start by themselves

What you should see in Jenkins (example from an earlier run):

![Jenkins branches and pull requests](screenshots/m5-jenkins-multibranch.png)

- Jenkins: open http://<CI_IP>:8080/job/carvault/ > the **Pull Requests** tab. A new `PR-<number>` job appears within seconds and runs the stages: Checkout, Backend unit tests, SonarQube analysis + quality gate, Build images, Trivy scan, UI tests (Playwright). Push to Docker Hub and Deploy are skipped on pull requests (only `main` does those). It takes about 3-4 minutes.
- GitHub Actions: open the repository > **Actions** tab. A new "CI" run is already running.
- By command: `gh run list --limit 3` and `gh pr checks <number>`.

To prove it was automatic: open the build and look at the cause at the top, for example "Pull request #20 opened" (it was started by GitHub, not by a user clicking Build). In the test of this walkthrough, Jenkins started within a minute and the run passed in about 2.5 minutes; GitHub Actions passed in a similar time.

### Step 4 - show it stops on failure (optional)
Change an expected string in the test, push, and watch the pipeline go red at "UI tests (Playwright)" with Push and Deploy skipped:
```bash
sed -i "s/Invalid credentials/Wrong password/" tests/playwright/carvault.spec.js
git commit -am "Demo: break a test on purpose" && git push
```
Revert with `git revert HEAD --no-edit && git push` to go green again.

### Step 5 - clean up (never merge the demo)
```bash
gh pr close <number> --delete-branch
git checkout dev && git branch -D demo/live
```

### If the pipeline does not start
1. Jenkins > CarVault CI/CD folder > **Scan Repository Now** (shows the same automation through a scan).
2. GitHub > Settings > Webhooks > Recent Deliveries should show a green tick; if the URL is an old IP run `bash scripts/create-webhook.sh`.

## 4. Where the pipeline is defined (for the viva)

| File | What it does |
|---|---|
| `Jenkinsfile` | Jenkins stages: checkout, unit tests, SonarQube + quality gate, build images, Trivy, Playwright, push to Docker Hub (main only), deploy to EC2 (main only) |
| `.github/workflows/ci.yml` | GitHub Actions: unit tests, build, Trivy gate, compose stack, Playwright + Selenium, push (main only) |
| `sonar-project.properties` | SonarQube analysis settings |
| `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile` | The three tiers and their images |
| `k8s/` | Kubernetes manifests (namespace, deployments, services, volume claim, autoscaler) |
| `terraform/` | AWS infrastructure as code |
| `ansible/` | Server configuration as code (roles) |
| `monitoring/` | Prometheus and Grafana configuration as code |
| `tests/` | Playwright (9) and Selenium (2) UI tests; Jest (15) unit tests are in `backend/tests/` |
