#!/usr/bin/env bash
# End-of-day shutdown that KEEPS everything (Jenkins history, Sonar analyses, Grafana, app data).
# Stops the 3 EC2 instances (you pay only for their small disks) and the local containers/Minikube.
# To remove AWS completely instead, use: cd terraform && terraform destroy
set -uo pipefail
cd "$(dirname "$0")/.."
echo "== local: docker compose down (database volume is kept)"; docker compose down 2>&1 | tail -3
echo "== local: minikube stop"; minikube stop 2>&1 | tail -2
echo "== AWS: stopping the 3 instances"
IDS=$(aws ec2 describe-instances --region eu-north-1 \
  --filters Name=instance-state-name,Values=running Name=tag:Name,Values=ci-server,app-server,monitoring-server \
  --query 'Reservations[].Instances[].InstanceId' --output text)
if [ -z "$IDS" ]; then echo "no running instances found"; exit 0; fi
aws ec2 stop-instances --region eu-north-1 --instance-ids $IDS --query 'StoppingInstances[].[InstanceId,CurrentState.Name]' --output text
aws ec2 wait instance-stopped --region eu-north-1 --instance-ids $IDS
echo "All stopped. Start again with: scripts/aws-start.sh"
