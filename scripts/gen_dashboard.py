#!/usr/bin/env python3
"""Generates monitoring/grafana/dashboards/carvault.json (dashboard as code).

Rows: App overview | Servers (node-exporter) | Docker containers (cAdvisor) | Kubernetes pods (Minikube) | Requests.
"""
import json, pathlib

DS = {"type": "prometheus", "uid": "prom"}
panels, pid = [], 0
APP_CONTAINERS = 'id=~"/system.slice/docker-.*scope"'      # cAdvisor series of Docker containers
K8S = 'namespace="carvault"'                                 # the app's namespace in Minikube


def panel(title, exprs, x, y, w=12, h=8, ptype="timeseries", unit="short", legends=None, thresholds=None,
          instant=False, table=False, desc=None):
    global pid
    pid += 1
    p = {"id": pid, "title": title, "type": ptype, "datasource": DS,
         "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "targets": [{"refId": chr(65 + i), "expr": e, "legendFormat": (legends or ["{{host}}"] * len(exprs))[i],
                      "instant": instant or table, "range": not (instant or table),
                      **({"format": "table"} if table else {})} for i, e in enumerate(exprs)],
         "fieldConfig": {"defaults": {"unit": unit}, "overrides": []}, "options": {}}
    if desc:
        p["description"] = desc
    if ptype in ("stat", "bargauge", "gauge"):
        p["fieldConfig"]["defaults"]["thresholds"] = {"mode": "absolute",
                                                      "steps": thresholds or [{"color": "green", "value": None}]}
        p["fieldConfig"]["defaults"]["color"] = {"mode": "thresholds"}
    if ptype == "bargauge":
        p["options"] = {"orientation": "horizontal", "displayMode": "gradient", "showUnfilled": True,
                        "reduceOptions": {"calcs": ["lastNotNull"], "values": False}}
    if table:
        p["transformations"] = [{"id": "organize", "options": {"excludeByName": {
            "Time": True, "Value": True, "__name__": True, "instance": True, "job": True, "cluster": True, "uid": True}}}]
    return p


def row(title, y):
    global pid
    pid += 1
    return {"id": pid, "type": "row", "title": title, "collapsed": False, "panels": [],
            "gridPos": {"x": 0, "y": y, "w": 24, "h": 1}}


RED_GREEN = [{"color": "red", "value": None}, {"color": "green", "value": 1}]
GREEN_RED = [{"color": "green", "value": None}, {"color": "red", "value": 1}]

panels += [
    # ---------- App overview ----------
    row("App overview (CarVault on the AWS app-server)", 0),
    panel("Backend up", ['up{job="carvault-backend"}'], 0, 1, 3, 4, "stat", legends=["backend"], thresholds=RED_GREEN),
    panel("Availability (1h)", ['avg_over_time(up{job="carvault-backend"}[1h]) * 100'], 3, 1, 4, 4, "stat", "percent",
          ["availability"], [{"color": "red", "value": None}, {"color": "orange", "value": 95}, {"color": "green", "value": 99}]),
    panel("Requests / sec", ['sum(rate(http_requests_total[1m]))'], 7, 1, 4, 4, "stat", "reqps", ["req/s"]),
    panel("Total requests", ['sum(http_requests_total)'], 11, 1, 3, 4, "stat", legends=["total"]),
    panel("5xx errors / sec", ['sum(rate(http_requests_total{status=~"5.."}[2m])) or vector(0)'], 14, 1, 3, 4, "stat",
          "reqps", ["5xx"], [{"color": "green", "value": None}, {"color": "red", "value": 0.01}]),
    panel("Firing alerts", ['count(ALERTS{alertstate="firing"}) or vector(0)'], 17, 1, 3, 4, "stat", legends=["alerts"],
          thresholds=GREEN_RED),
    panel("Prometheus targets up", ['count(up == 1)'], 20, 1, 4, 4, "stat", legends=["up"]),

    # ---------- Servers ----------
    row("Servers (node-exporter on the 3 EC2 instances)", 5),
    panel("CPU usage % (per server)", ['100 - (avg by (host) (rate(node_cpu_seconds_total{mode="idle"}[2m])) * 100)'],
          0, 6, 12, 7, unit="percent"),
    panel("Memory usage % (per server)", ['(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100'],
          12, 6, 12, 7, unit="percent"),

    # ---------- Docker containers ----------
    row("Docker containers (cAdvisor)", 13),
    panel("Containers running (all servers)", [f'count(container_memory_working_set_bytes{{{APP_CONTAINERS}}})'],
          0, 14, 4, 7, "stat", legends=["containers"]),
    panel("Containers running per server", [f'count by (host) (container_memory_working_set_bytes{{{APP_CONTAINERS}}})'],
          4, 14, 8, 7, "bargauge", desc="ci-server: Jenkins build containers, SonarQube, Postgres, cAdvisor. "
          "app-server: frontend, backend, MySQL, cAdvisor. monitoring-server: Prometheus, Grafana, cAdvisor."),
    panel("Containers running over time", [f'count by (host) (container_memory_working_set_bytes{{{APP_CONTAINERS}}})'],
          12, 14, 12, 7),
    panel("Container CPU (cores)", [f'sum by (host, container) (label_replace(rate(container_cpu_usage_seconds_total{{{APP_CONTAINERS}}}[2m]), "container", "$1", "id", ".*docker-(.{{12}}).*"))'],
          0, 21, 12, 7, legends=["{{host}} {{container}}"]),
    panel("Container memory", [f'sum by (host, container) (label_replace(container_memory_working_set_bytes{{{APP_CONTAINERS}}}, "container", "$1", "id", ".*docker-(.{{12}}).*"))'],
          12, 21, 12, 7, unit="bytes", legends=["{{host}} {{container}}"]),

    # ---------- Kubernetes ----------
    row("Kubernetes pods (Minikube, namespace carvault)", 28),
    panel("Pods running", [f'sum(kube_pod_status_phase{{{K8S},phase="Running"}})'], 0, 29, 4, 4, "stat",
          legends=["running"], thresholds=RED_GREEN),
    panel("Pods not running", [f'sum(kube_pod_status_phase{{{K8S},phase=~"Pending|Failed|Unknown"}}) or vector(0)'],
          0, 33, 4, 4, "stat", legends=["not running"], thresholds=GREEN_RED),
    panel("Deployments: ready / desired replicas", [
        f'kube_deployment_status_replicas_available{{{K8S}}}', f'kube_deployment_spec_replicas{{{K8S}}}'],
          4, 29, 8, 8, "bargauge", legends=["{{deployment}} ready", "{{deployment}} desired"]),
    panel("Pods (name and status)", [f'kube_pod_status_phase{{{K8S}}} == 1'], 12, 29, 12, 8, "table", table=True),
    panel("Pods by status over time", [f'sum by (phase) (kube_pod_status_phase{{{K8S}}})'], 0, 37, 8, 7,
          legends=["{{phase}}"]),
    panel("Backend autoscaler (HPA) replicas", [
        f'kube_horizontalpodautoscaler_status_current_replicas{{{K8S}}}',
        f'kube_horizontalpodautoscaler_spec_max_replicas{{{K8S}}}',
        f'kube_horizontalpodautoscaler_spec_min_replicas{{{K8S}}}'], 8, 37, 8, 7,
          legends=["current", "max", "min"]),
    panel("Pod restarts (self-healing)", [f'sum by (pod) (kube_pod_container_status_restarts_total{{{K8S}}})'],
          16, 37, 8, 7, "bargauge", legends=["{{pod}}"]),

    # ---------- Requests ----------
    row("Requests (backend /metrics)", 44),
    panel("Request rate by route", ['sum by (route, status) (rate(http_requests_total[1m]))'], 0, 45, 12, 8,
          unit="reqps", legends=["{{route}} {{status}}"]),
    panel("Latency p50 / p95 / p99", [
        'histogram_quantile(0.50, sum by (le) (rate(http_request_duration_seconds_bucket[2m])))',
        'histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[2m])))',
        'histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket[2m])))'],
          12, 45, 12, 8, unit="s", legends=["p50", "p95", "p99"]),
]
dash = {"uid": "carvault", "title": "CarVault Overview", "tags": ["carvault"], "timezone": "browser",
        "schemaVersion": 39, "version": 2, "refresh": "10s", "time": {"from": "now-1h", "to": "now"},
        "panels": panels}
out = pathlib.Path(__file__).resolve().parent.parent / "monitoring/grafana/dashboards/carvault.json"
out.write_text(json.dumps(dash, indent=2))
print("wrote", out)
