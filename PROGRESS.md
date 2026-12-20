# PROGRESS

## Done
- Preflight: git/terraform/aws/gh/kubectl/minikube/ansible/node OK; AWS creds OK (eu-north-1, terraform-admin); gh OK; SSH key ~/.ssh/devops-key exists.
- Free-tier types in eu-north-1: c7i-flex.large, m7i-flex.large, t3.micro, t3.small, t4g.* -> plan types all eligible.
- App (CarVault car inventory): backend (Express+MySQL+prom-client+Jest, 9 tests pass), frontend (nginx, animated UI), db/init.sql, docker-compose.yml, Dockerfiles. PR #1 open (feature/app -> dev).
- Terraform (feature/infra): VPC, subnet, IGW, SGs (admin ports = my IP, GitHub hook ranges on 8080), key pair, 3 EC2, inventory + outputs. `terraform validate` OK, `plan` = 13 to add. NOT applied (approval gate).
- Ansible (feature/infra, partial): roles common, docker, node_exporter(+cAdvisor), trivy, sonarqube, app_deploy, monitoring written; site.yml written.

## Status (2026-12-20): ALL 8 MODULES DEMONSTRATED
- Local: compose OK, Jest 9/9, Playwright 4/4, Selenium 2/2, Trivy 0 CRITICAL; Minikube scaling + self-healing shown.
- Cloud: terraform apply done (13 resources, eu-north-1). Ansible done (3 servers). Jenkins build #1 SUCCESS (feature/k8s branch): tests, Sonar gate PASSED, Trivy, Playwright. Push/Deploy skipped (non-main).
- Docker Hub: jk0005/carvault-{backend,frontend}:1.0.0 + latest pushed. App live on EC2 port 80.
- Monitoring: all 8 Prometheus targets up, Grafana dashboard provisioned, AppDown alert fired and recovered.
- GitHub Actions CI green on feature/evidence-and-fixes (trivy-action pinned to v0.36.0).
- GitHub webhook -> Jenkins created; Actions secrets DOCKERHUB_USERNAME/TOKEN set.
- docs/ACCESS.md (git-ignored) and docs/CarVault-DevOps-Report.docx generated (scripts/make_report.py).

## Added: sign-up (v1.1.0 live on EC2, PR #6)

## Waiting on you
1. Review + merge PRs #1-#4 (and the new evidence PR) into dev, then dev -> main on GitHub.
2. After main has the Jenkinsfile: `cd ansible && ansible-playbook site.yml --limit ci` (job tracks main) then push to main -> full pipeline incl. push + deploy. GitHub Actions also runs.
3. One deliberately failing run for the screenshot (see README section 5).
4. Browser screenshot of Minikube dashboard (`minikube dashboard`).
5. When done for the day: `cd terraform && terraform destroy` (I will show the plan first).

## Known issues
- Jenkins job currently tracks feature/k8s (Ansible var jenkins_job_branch); default is main.
- cAdvisor has no container `name` label on this Docker version; dashboard uses cgroup ids.
