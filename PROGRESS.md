# PROGRESS

## Done
- Preflight: git/terraform/aws/gh/kubectl/minikube/ansible/node OK; AWS creds OK (eu-north-1, terraform-admin); gh OK; SSH key ~/.ssh/devops-key exists.
- Free-tier types in eu-north-1: c7i-flex.large, m7i-flex.large, t3.micro, t3.small, t4g.* -> plan types all eligible.
- App (CarVault car inventory): backend (Express+MySQL+prom-client+Jest, 9 tests pass), frontend (nginx, animated UI), db/init.sql, docker-compose.yml, Dockerfiles. PR #1 open (feature/app -> dev).
- Terraform (feature/infra): VPC, subnet, IGW, SGs (admin ports = my IP, GitHub hook ranges on 8080), key pair, 3 EC2, inventory + outputs. `terraform validate` OK, `plan` = 13 to add. NOT applied (approval gate).
- Ansible (feature/infra, partial): roles common, docker, node_exporter(+cAdvisor), trivy, sonarqube, app_deploy, monitoring written; site.yml written.

## BLOCKED - Docker (needs YOU)
Docker Desktop WSL integration is on, but this Claude session was started before your user was added to the `docker` group, so /var/run/docker.sock gives "permission denied" (no sudo/newgrp available to me).
Fix: in Windows PowerShell run `wsl --shutdown`, reopen the WSL Ubuntu terminal, confirm `docker ps` works WITHOUT sudo, then `docker login -u jk0005` (type the token yourself), then restart Claude Code in ~/devops-3tier-project and say "continue".

## Not yet done (waiting on Docker unless noted)
- M2: build images, compose up locally test, push to Docker Hub with version tags.
- M3: Minikube + k8s manifests (manifests can be written without Docker; deploy needs it).
- Test stages: Playwright/Selenium against compose stack.
- No-Docker work still to write: ansible jenkins role + vault/secrets scripts, monitoring dashboards/provisioning, Jenkinsfile, GitHub Actions, k8s manifests, tests code, README, docx.
- terraform apply: needs your approval after plan review.

## Known issues
- Ansible jenkins role referenced in site.yml but not written yet.
