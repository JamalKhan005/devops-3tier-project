# CarVault - Logins, Demo Walkthrough and Stop/Start Guide

PRIVATE COPY. This document contains real passwords. Keep it on your laptop. Do not email it, upload it or commit it (it is git-ignored). If you show it to someone, show them the screen, not the file.

Generated: {{DATE}}

## 1. What was built (30-second summary for your viva)

A 3-tier web app called CarVault (a car inventory: nginx + HTML/CSS/JS frontend, Node.js/Express backend, MySQL database) with a complete DevOps toolchain around it:

- Git and GitHub: branches main, dev and feature/*, 17 pull requests, protected flow feature -> dev -> main (main only accepts pull requests).
- Docker, docker-compose and Docker Hub: multi-stage non-root images, versioned tags, pushed by the pipelines.
- Kubernetes (Minikube): namespace, deployments, services, PVC, HPA, scaling and self-healing demonstrated.
- Terraform: VPC, subnet, security groups, key pair and 3 EC2 servers. Ansible: configures every server (no manual setup).
- Jenkins (webhook-triggered Multibranch pipeline) and GitHub Actions: SonarQube gate, Trivy scan, Playwright UI tests, push to Docker Hub, deploy to EC2. The pipeline stops on failing tests, a failed quality gate or CRITICAL vulnerabilities.
- Playwright (9 tests) and Selenium (2 tests), Jest (15 unit tests).
- Prometheus, Grafana (dashboard as code) and an alert, running on their own server, independent of Jenkins.
- SonarQube (quality gate) and Trivy (image scanning).

![Architecture](architecture.png)

## 2. Logins for every tool

| Tool | URL | Username | Password | What to show |
|---|---|---|---|---|
| CarVault app (on EC2) | http://{{APP_IP}} | admin | {{APP_PW}} | Login, add / edit / delete cars, status change |
| CarVault sign-up | http://{{APP_IP}} | click "Create account" | choose your own (8+ characters) | Self-service registration |
| Jenkins | http://{{CI_IP}}:8080 | admin | {{JENKINS_PW}} | Job "CarVault CI/CD": branches main, dev and PR builds |
| SonarQube | http://{{CI_IP}}:9000 | admin | {{SONAR_PW}} | Project "carvault": quality gate Passed |
| Prometheus | http://{{MON_IP}}:9090 | no login | - | Status > Targets (all up), Alerts |
| Grafana | http://{{MON_IP}}:3000 | admin | {{GRAFANA_PW}} | Dashboard "CarVault Overview" |
| GitHub repository | https://github.com/JamalKhan005/devops-3tier-project | your GitHub account | your own | Branches, Pull requests, Actions |
| Docker Hub | https://hub.docker.com/u/jk0005 | jk0005 | your own | Repositories carvault-backend and carvault-frontend, tags |
| Local app (docker compose) | http://localhost:8081 | admin | see `.env` (DEMO_PASSWORD) | Same app running on your laptop |
| Minikube app | run `minikube service frontend -n carvault --url` | admin | see `.env` (DEMO_PASSWORD) | Kubernetes copy of the app |
| AWS console | https://eu-north-1.console.aws.amazon.com/ec2 | IAM user JK_005 | your own | 3 instances (ci-server, app-server, monitoring-server) |
| SSH to a server | `ssh -i ~/.ssh/devops-key ubuntu@<ip>` | ubuntu | key file, no password | Only from your own IP address |

Why there is no sign-up page for most tools: Ansible creates the admin accounts automatically with random passwords kept in an encrypted Ansible Vault file (ansible/group_vars/all/vault.yml). Only the CarVault app has a Create account tab for ordinary users.

Important: the server addresses (IPs) change every time you stop and start the servers. After a restart, run `bash scripts/write-access.sh` (the start script does it for you) and use the new docs/ACCESS.md.

## 3. Demo walkthrough (about 10 minutes, in this order)

### Step 1 - The application
Open the app URL, show the login card (Sign in and Create account tabs). Log in as admin. Add a car, change its status in the list, edit it with the pencil, delete it with the bin.

![App login page](screenshots/app-login.png)
![Create account tab](screenshots/app-signup.png)
![Inventory with CRUD](screenshots/app-inventory.png)

### Step 2 - Git and GitHub (Module 1)
Open the repository. Show the branches, the closed and merged pull requests, and the commit history.

![Repository home](screenshots/m1-github-repo.png)
![Branches](screenshots/m1-github-branches.png)
![Pull requests](screenshots/m1-github-prs.png)

### Step 3 - Docker and Docker Hub (Module 2)
Run `docker compose ps` locally and show the images with version tags. Open Docker Hub and show the tags (1.0.0, 1.1.0, 1.2.0, latest and the pipeline tags such as 2-13acffa).

![docker compose ps and images](screenshots/term-m2-docker-ps.png)
![Docker Hub tags](screenshots/term-m2-dockerhub-tags.png)

### Step 4 - Kubernetes (Module 3)
Start Minikube (`minikube start`), show `kubectl -n carvault get pods,svc`, scale the backend (`kubectl -n carvault scale deploy/backend --replicas=4`) and delete a pod to show self-healing.

![Pods and services](screenshots/term-m3-pods-services.png)
![Scaling](screenshots/term-m3-scaling.png)
![Self-healing](screenshots/term-m3-self-healing.png)

### Step 5 - Terraform and Ansible (Module 4)
Show the AWS console with the 3 instances, `terraform output` and the Ansible recap (failed=0).

![terraform output](screenshots/term-m4-terraform-output.png)
![Ansible recap](screenshots/term-m4-ansible-recap.png)

### Step 6 - Jenkins and GitHub Actions (Module 5)
Open Jenkins. The job is a Multibranch pipeline: it discovers branches and pull requests and builds them when GitHub sends a webhook. Show the main run (all stages green, images pushed, deployed), then the deliberately failing pull request (red at the Playwright stage, push and deploy skipped). Then show GitHub Actions doing the same job.

![Jenkins branches and pull requests](screenshots/m5-jenkins-multibranch.png)
![Jenkins main run, all green](screenshots/m5-jenkins-main-run.png)
![Build started by the webhook](screenshots/m5-jenkins-webhook-cause.png)
![Failing pull request stops at Playwright](screenshots/m5-jenkins-failing-run.png)
![GitHub Actions runs](screenshots/m5-github-actions.png)
![Failed Actions run (demo)](screenshots/m5-github-actions-failing-run.png)
![Who started each build](screenshots/term-m5-jenkins-auto-trigger.png)

Live automation demo: change a line in the code on a feature branch, push, and watch Jenkins and GitHub Actions start by themselves within seconds (no button pressed).

### Step 7 - Testing (Module 6)
Playwright (9 tests) and Selenium (2 tests) results.

![Playwright](screenshots/term-m6-playwright.png)
![Selenium](screenshots/term-m6-selenium.png)

### Step 8 - Monitoring (Module 7)
Prometheus targets (all up), the Grafana dashboard (CPU, memory, containers, request count, latency), and the AppDown alert that fired when the backend was stopped.

![Prometheus targets](screenshots/m7-prometheus-targets.png)
![Grafana dashboard](screenshots/m7-grafana-dashboard.png)
![Alert firing](screenshots/m7-prometheus-alerts.png)

### Step 9 - DevSecOps (Module 8)
SonarQube dashboard (quality gate Passed) and the Trivy result (0 CRITICAL, 3 HIGH in a base-image library, not blocking).

![SonarQube](screenshots/m8-sonarqube-dashboard.png)
![Trivy](screenshots/term-m8-trivy.png)

## 4. Stopping everything correctly (end of the day, keep it for tomorrow)

Recommended: stop, do not destroy. Stopping the 3 servers keeps their disks, so Jenkins history, SonarQube analyses, Grafana data and the app database are all still there tomorrow. You pay only for the small disks (a few cents a day) instead of the server time.

Run one command in the WSL Ubuntu terminal:
```bash
cd ~/devops-3tier-project
scripts/aws-stop.sh
```
It does these steps (you can also do them by hand):
1. `docker compose down` - stops the local app (the database volume is kept).
2. `minikube stop` - stops the local Kubernetes cluster.
3. Stops the 3 EC2 instances with the AWS CLI and waits until they are stopped.

Then close the browser tabs that point to the AWS addresses; they stop working while the servers are off.

Do NOT run `terraform destroy` unless you want to delete AWS completely. A destroy removes the servers and all their data. It is only needed when you are finished with the whole project, and Terraform + Ansible will rebuild everything from zero (about 30-40 minutes), but Jenkins history and SonarQube analyses are lost.

## 5. Starting everything again tomorrow (before the demonstration)

Allow about 15 minutes, and do this at least 30 minutes before you present.

Run in the WSL Ubuntu terminal:
```bash
cd ~/devops-3tier-project
scripts/aws-start.sh
```
What it does, in order:
1. Shows your current public IP. If your home or college network changed it, edit `my_ip_cidr` in `terraform/terraform.tfvars` to the new IP followed by /32 (this is what lets you reach Jenkins, SonarQube, Grafana and SSH), then continue.
2. Starts the 3 EC2 instances. They get NEW public IP addresses. The containers, Jenkins and the exporters start by themselves (all have restart policies / are enabled).
3. `terraform apply` - refreshes the new IPs and the Ansible inventory. Read the plan (only small in-place changes), type yes.
4. Ansible on the ci-server (about 5 minutes) - updates Jenkins' own address.
5. Replaces the GitHub webhook so GitHub notifies the new Jenkins address (this is what makes pushes trigger builds automatically).
6. Rewrites docs/ACCESS.md with the new URLs and passwords and prints health checks (app health, Jenkins, SonarQube, Grafana, Prometheus targets up).

Then start the local parts:
```bash
cd ~/devops-3tier-project
docker compose up -d              # local app at http://localhost:8081
minikube start                    # then: kubectl -n carvault get pods
```

Before the demo, check:
- The app opens and you can log in (admin).
- Jenkins shows the carvault job with the main build green. If you want a fresh run, push a small change on a feature branch and watch it start by itself.
- SonarQube project "carvault" shows Passed.
- Prometheus Status > Targets are all UP, and Grafana shows data (give it 2-3 minutes after the start).

To regenerate this document with the new IPs: `bash scripts/make_private_guide.sh`.

## 6. If something does not come up

| Symptom | Fix |
|---|---|
| A page does not load from your laptop | Your public IP changed. Edit `my_ip_cidr` in terraform/terraform.tfvars, then `cd terraform && terraform apply` |
| Jenkins shows the login page but the job has no new builds after a push | The webhook points at the old IP. Run `bash scripts/create-webhook.sh` |
| Jenkins page says it is starting | Wait 2-3 minutes after the instance starts |
| SSH says "REMOTE HOST IDENTIFICATION HAS CHANGED" | `ssh-keygen -R <ip>` and connect again |
| Grafana panels empty | Wait 2-3 minutes; check Prometheus targets are UP |
| `docker` permission denied in WSL | Close all terminals, run `wsl --shutdown` in PowerShell once, reopen Ubuntu |
| Jenkins cannot read GitHub (indexing stuck) | The GitHub token expired. Create a new one, run `scripts/set-github-token.sh`, then `cd ansible && ansible-playbook site.yml --limit ci` |

## 7. One-line answers for the viva

- Why Multibranch? One job automatically creates a sub-job per branch and pull request, so every change is tested before it can reach main.
- How does a push start Jenkins? GitHub sends a webhook (an HTTP POST) to /github-webhook/ on Jenkins, which re-scans the repository and builds what changed.
- What stops a bad change? Failing tests, a failed SonarQube quality gate or a CRITICAL vulnerability makes the stage fail, and later stages (push, deploy) are skipped.
- Where do secrets live? Ansible Vault (encrypted), Jenkins Credentials and GitHub Secrets. Never in Git.
- Why Terraform and Ansible? Terraform creates the servers (infrastructure), Ansible configures them. Nothing is set up by hand, so the whole environment can be rebuilt from the repository.
- Why Prometheus and Grafana on a separate server? Monitoring must keep working when the CI server is stopped or broken.
