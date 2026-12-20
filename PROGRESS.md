# PROGRESS

## Done
- Preflight: git/terraform/aws/gh/kubectl/minikube/ansible/node OK; AWS creds OK (eu-north-1, terraform-admin); gh OK; SSH key ~/.ssh/devops-key exists.
- Free-tier types in eu-north-1: c7i-flex.large, m7i-flex.large, t3.micro, t3.small, t4g.* -> plan types all eligible.
- App (CarVault car inventory): backend (Express+MySQL+prom-client+Jest, 9 tests pass), frontend (nginx, animated UI), db/init.sql, docker-compose.yml, Dockerfiles. PR #1 open (feature/app -> dev).
- Terraform (feature/infra): VPC, subnet, IGW, SGs (admin ports = my IP, GitHub hook ranges on 8080), key pair, 3 EC2, inventory + outputs. `terraform validate` OK, `plan` = 13 to add. NOT applied (approval gate).
- Ansible (feature/infra, partial): roles common, docker, node_exporter(+cAdvisor), trivy, sonarqube, app_deploy, monitoring written; site.yml written.

## Done since Docker fix
- M2 local: images built (1.0.0), compose stack healthy, smoke test OK. Trivy: initial CRITICALs fixed (apk upgrade, npm removed from runtime) -> 0 CRITICAL both images.
- Tests: Jest 9/9, Playwright 4/4, Selenium 2/2 against compose stack.
- M3: Minikube running, all pods Running, HPA working, scaling 2->4->2 and self-healing demonstrated (logs in docs/terminal/).
- Branches pushed: feature/app, feature/infra, feature/cicd-tests, feature/k8s (PRs: #1 open; others to open).

## WAITING ON YOU
1. `docker login -u jk0005` (type token yourself) -> then I push images with version tags.
2. Review/approve `terraform apply` (plan: 13 resources, 3 EC2 + VPC/SG/key pair).
3. Run `bash scripts/init-secrets.sh` yourself if you want to type your Docker Hub token into the vault (I created the vault with random passwords and Docker Hub token = CHANGE_ME).

## Not yet done
- Docker Hub push; terraform apply; ansible-playbook run; Jenkins/Sonar first runs; GitHub webhook + Actions secrets; Grafana/Prometheus live check; alert firing demo; docs/ACCESS.md; screenshots docx.
