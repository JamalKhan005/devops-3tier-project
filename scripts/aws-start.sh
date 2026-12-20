#!/usr/bin/env bash
# Brings the stopped AWS environment back and fixes everything that depends on the (changed) public IPs.
set -euo pipefail
cd "$(dirname "$0")/.."
MYIP=$(curl -s https://checkip.amazonaws.com)
echo "Your current public IP: $MYIP  (terraform.tfvars has: $(grep my_ip_cidr terraform/terraform.tfvars))"
echo "If they differ, edit my_ip_cidr in terraform/terraform.tfvars to $MYIP/32 first (Ctrl+C now), otherwise press Enter."
read -r _
echo "== 1/6 starting the 3 instances"
IDS=$(aws ec2 describe-instances --region eu-north-1 \
  --filters Name=instance-state-name,Values=stopped Name=tag:Name,Values=ci-server,app-server,monitoring-server \
  --query 'Reservations[].Instances[].InstanceId' --output text)
[ -n "$IDS" ] && { aws ec2 start-instances --region eu-north-1 --instance-ids $IDS >/dev/null; aws ec2 wait instance-running --region eu-north-1 --instance-ids $IDS; }
echo "== 2/6 terraform apply (refreshes the new IPs; expect only small in-place changes - read the plan, type yes)"
(cd terraform && terraform apply)
echo "== 3/6 waiting for SSH on the ci-server"
CI=$(cd terraform && terraform output -raw ci_server_ip)
for i in $(seq 1 30); do ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 -i ~/.ssh/devops-key ubuntu@$CI true 2>/dev/null && break; sleep 10; done
echo "== 4/6 ansible (updates Jenkins' own URL; idempotent, ~5 minutes)"
(cd ansible && ansible-playbook site.yml --limit ci)
echo "== 5/6 GitHub webhook -> new Jenkins IP"
bash scripts/create-webhook.sh
echo "== 6/6 access table"
bash scripts/write-access.sh
APP=$(cd terraform && terraform output -raw app_server_ip); MON=$(cd terraform && terraform output -raw monitoring_server_ip)
echo; echo "Checks:"; curl -s -m 10 http://$APP/health; echo
curl -s -m 10 -o /dev/null -w "Jenkins %{http_code}\n" http://$CI:8080/login
curl -s -m 10 -o /dev/null -w "SonarQube %{http_code}\n" http://$CI:9000/api/system/status
curl -s -m 10 -o /dev/null -w "Grafana %{http_code}\n" http://$MON:3000/login
curl -s -m 10 http://$MON:9090/api/v1/targets | python3 -c "import sys,json;t=json.load(sys.stdin)['data']['activeTargets'];print('Prometheus targets up: %d/%d'%(sum(x['health']=='up' for x in t),len(t)))"
echo "Done. Open docs/ACCESS.md for the new URLs and logins."
