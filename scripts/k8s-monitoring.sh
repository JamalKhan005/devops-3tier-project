#!/usr/bin/env bash
# Sends Minikube pod/deployment metrics to the Prometheus on the AWS monitoring-server, so Grafana
# can show the Kubernetes pods next to the EC2 servers and containers.
# Usage: scripts/k8s-monitoring.sh            (reads the monitoring-server IP from terraform output)
set -euo pipefail
cd "$(dirname "$0")/.."
MON=${1:-$(terraform -chdir=terraform output -raw monitoring_server_ip)}

kubectl apply -f k8s/monitoring/kube-state-metrics.yaml

# Agent config: scrape kube-state-metrics every 15s, push everything to the monitoring-server.
cat <<EOF | kubectl -n monitoring create configmap prometheus-agent-config --from-file=prometheus.yml=/dev/stdin --dry-run=client -o yaml | kubectl apply -f -
global:
  scrape_interval: 15s
  external_labels: { cluster: minikube }
scrape_configs:
  - job_name: kube-state-metrics
    static_configs: [{ targets: ['kube-state-metrics.monitoring.svc:8080'] }]
remote_write:
  - url: http://$MON:9090/api/v1/write
EOF

kubectl apply -f k8s/monitoring/prometheus-agent.yaml
# Restart so a changed IP in the ConfigMap is picked up.
kubectl -n monitoring rollout restart deployment/prometheus-agent >/dev/null
kubectl -n monitoring rollout status deployment/prometheus-agent --timeout=120s
echo "Minikube metrics -> http://$MON:9090 (Grafana: Kubernetes row of CarVault Overview)"
