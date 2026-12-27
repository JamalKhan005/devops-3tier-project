# PROGRESS

## Done
- Preflight: git/terraform/aws/gh/kubectl/minikube/ansible/node OK; AWS creds OK (eu-north-1, terraform-admin); gh OK; SSH key ~/.ssh/devops-key exists.
- Free-tier types in eu-north-1: c7i-flex.large, m7i-flex.large, t3.micro, t3.small, t4g.* -> plan types all eligible.
- App (CarVault car inventory): backend (Express+MySQL+prom-client+Jest, 9 tests pass), frontend (nginx, animated UI), db/init.sql, docker-compose.yml, Dockerfiles. PR #1 open (feature/app -> dev).
- Terraform (feature/infra): VPC, subnet, IGW, SGs (admin ports = my IP, GitHub hook ranges on 8080), key pair, 3 EC2, inventory + outputs. `terraform validate` OK, `plan` = 13 to add. NOT applied (approval gate).
- Ansible (feature/infra, partial): roles common, docker, node_exporter(+cAdvisor), trivy, sonarqube, app_deploy, monitoring written; site.yml written.

## Status (2026-12-20, evening)
- All PRs #1-#10 merged (dev and main). main = app v1.2.0 (sign-up + full CRUD) + full DevOps stack.
- Jenkins build #2 on main FAILED at SonarQube gate (as designed); fixed in PR #9/#10 (gate verified PASSED).
- Jenkins build #3 on main SUCCESS: Jest 15/15, Sonar PASSED, Trivy 0 CRITICAL, Playwright 9/9, pushed jk0005/*:3-e3c8fcb + latest, deployed to EC2 (healthy).
- GitHub Actions on main: success.
- Webhook reaches Jenkins (HTTP 200, Jenkins logs "Poked carvault") but did not auto-start a build after the merge push; build #3 was started manually. SCM polling (every 5 min) is the fallback. Re-check on next push to main.

## Waiting on you
1. Optional: untrack backend/coverage + backend/junit.xml (committed by mistake) and add to .gitignore.
2. Screenshots: Jenkins green + one deliberately failing run, Docker Hub tags, AWS console, GitHub PRs/Actions.
3. When done: `cd terraform && terraform destroy` (I show the plan first).

## Update: automatic CI triggering (Multibranch)
- Jenkins job `carvault` is now a Multibranch Pipeline (branches main, dev, demo/*, PR-*). Verified: merging PR #11 into dev started dev build #2 by itself ("Push event to branch dev") and it passed.
- Failing demo: PR #12 (`demo/failing-test`, broken Playwright assertion). GitHub Actions went RED automatically. Jenkins PR job is waiting on the GitHub API quota (anonymous = 60/h, exhausted by scans).
- Fix: run `scripts/set-github-token.sh` (hidden prompt) then `cd ansible && ansible-playbook site.yml --limit ci`. After the demo: close PR #12 without merging and delete branch `demo/failing-test`.
- Branch `feature/multibranch-ci` pushed (not yet PR'd to dev for the filter + token changes).

## Update (2026-12-21): final evidence, guides, restart scripts
- dev -> main merged (PR #14); Jenkins `main` build #2 green end to end (Sonar gate passed, Trivy 0 CRITICAL, Playwright, images pushed `2-13acffa`, deployed to EC2).
- Jenkins Multibranch is webhook-triggered (proof: docs/terminal/m5-jenkins-auto-trigger.txt). Failing demo = PR #12 (closed, not merged).
- New: scripts/capture_screens.sh (browser screenshots of every tool), scripts/aws-stop.sh / aws-start.sh (stop keeps data; start fixes IPs + webhook), scripts/make_private_guide.sh -> docs/CarVault-Logins-PRIVATE.docx (git-ignored, has passwords).
- Report rebuilt (docs/CarVault-DevOps-Report.docx). Operating guide updated (docs/GUIDE.md + .docx).
- Known: dev build #4 failed once on a checkout race (GitHub tip changed mid-checkout); #5 passed. Docker Hub web pages block headless browsers, so tags are shown from the Docker Hub API.
- Next: tomorrow's demo -> run scripts/aws-start.sh. At the end of the project: terraform destroy (with approval).

## Update (2026-12-28): monitoring of containers + pods, report links, submission files
- All 8 modules done and demonstrated. Branch cleanup: only main, dev, feature/multibranch-ci remain.
- Grafana "CarVault Overview" (28 panels, as code): app overview, servers, Docker containers running per server (cAdvisor: app 4, ci 3, monitoring 3), Kubernetes pods (Minikube: 5 Running, deployments ready/desired, HPA, restarts), requests/latency.
- Minikube pods reach the AWS Prometheus through k8s/monitoring (kube-state-metrics + Prometheus agent, remote write); scripts/k8s-monitoring.sh, run by aws-start.sh.
- Report: clickable links (GitHub, Google Drive, Docker Hub, Actions, PRs), AWS servers/network and new Grafana screenshots. Code guide docs/CarVault-Code-Guide.docx.
- Submission files in Windows Downloads\CarVault-submission (report, code guide, project zip without secrets). Upload to Drive by hand: the Drive connector account cannot write to the jkha8142 folder.
- GitHub Actions on dev bc35994: success. Jenkins builds it after the next aws-start.sh.
- State: AWS servers, local compose and Minikube are STOPPED (data kept). Restart: Docker Desktop, then scripts/aws-start.sh.
- At the end of the project: terraform destroy (show plan, wait for approval).
