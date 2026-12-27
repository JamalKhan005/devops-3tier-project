#!/usr/bin/env bash
# ONE command to bring everything back after scripts/aws-stop.sh:   scripts/aws-start.sh
# Starts the 3 EC2 servers, fixes everything that depends on the changed IPs, starts the local app + Minikube.
# You only need to type "yes" once (the terraform apply that refreshes the IPs and firewall).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 1/8 your current public IP -> firewall setting"
MYIP=$(curl -s https://checkip.amazonaws.com)
if grep -q "\"$MYIP/32\"" terraform/terraform.tfvars; then echo "IP unchanged ($MYIP)"; else
  sed -i -E "s|^my_ip_cidr *=.*|my_ip_cidr = \"$MYIP/32\"|" terraform/terraform.tfvars
  echo "IP changed - terraform.tfvars updated to $MYIP/32"
fi

echo "== 2/8 starting the 3 EC2 instances"
IDS=$(aws ec2 describe-instances --region eu-north-1 \
  --filters Name=instance-state-name,Values=stopped Name=tag:Name,Values=ci-server,app-server,monitoring-server \
  --query 'Reservations[].Instances[].InstanceId' --output text)
if [ -n "$IDS" ]; then aws ec2 start-instances --region eu-north-1 --instance-ids $IDS >/dev/null; aws ec2 wait instance-running --region eu-north-1 --instance-ids $IDS; fi

echo "== 3/8 terraform apply (new IPs + firewall; read the plan, type yes)"
(cd terraform && terraform apply)

CI=$(cd terraform && terraform output -raw ci_server_ip)
APP=$(cd terraform && terraform output -raw app_server_ip)
MON=$(cd terraform && terraform output -raw monitoring_server_ip)

echo "== 4/8 waiting for SSH on the ci-server ($CI)"
for i in $(seq 1 40); do ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 -i ~/.ssh/devops-key ubuntu@$CI true 2>/dev/null && break; sleep 10; done

echo "== 5/8 ansible on the ci-server (updates Jenkins' own URL; ~5 minutes)"
(cd ansible && ansible-playbook site.yml --limit ci)

echo "== 6/8 GitHub webhook -> new Jenkins address"
bash scripts/create-webhook.sh | grep -E "webhook" || true

echo "== 7/8 local app + Minikube"
docker compose up -d
minikube start >/dev/null 2>&1 && echo "minikube started (frontend pods may restart once or twice, then become Running)"
bash scripts/k8s-monitoring.sh "$MON" >/dev/null 2>&1 && echo "Minikube pod metrics -> Prometheus on $MON"

echo "== 8/8 access table + private guide"
bash scripts/write-access.sh >/dev/null 2>&1 && echo "docs/ACCESS.md updated"
scripts/make_private_guide.sh >/dev/null 2>&1 && echo "docs/CarVault-Logins-PRIVATE.docx updated"

echo; echo "== checks"
echo "app:        $(curl -s -m 10 http://$APP/health)"
echo "jenkins:    $(curl -s -m 15 -o /dev/null -w '%{http_code}' http://$CI:8080/login)"
echo "sonarqube:  $(curl -s -m 15 http://$CI:9000/api/system/status | python3 -c 'import sys,json;print(json.load(sys.stdin)["status"])' 2>/dev/null)"
echo "grafana:    $(curl -s -m 15 -o /dev/null -w '%{http_code}' http://$MON:3000/login)"
curl -s -m 15 http://$MON:9090/api/v1/targets | python3 -c "import sys,json;t=json.load(sys.stdin)['data']['activeTargets'];print('prometheus: targets up %d/%d'%(sum(x['health']=='up' for x in t),len(t)))" 2>/dev/null || echo "prometheus: not ready yet (wait 2 minutes)"
echo
echo "Done. New addresses:  app http://$APP   jenkins http://$CI:8080   sonarqube http://$CI:9000   prometheus http://$MON:9090   grafana http://$MON:3000"
echo "Logins: docs/ACCESS.md (or docs/CarVault-Logins-PRIVATE.docx). Grafana: set the time range to 'Last 1 hour'."
