#!/usr/bin/env python3
"""Generates monitoring/grafana/dashboards/carvault.json (dashboard as code)."""
import json, pathlib

DS = {"type": "prometheus", "uid": "prom"}
panels, pid = [], 0

def panel(title, exprs, x, y, w=12, h=8, ptype="timeseries", unit="short", legends=None, thresholds=None):
    global pid
    pid += 1
    p = {"id": pid, "title": title, "type": ptype, "datasource": DS,
         "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "targets": [{"refId": chr(65 + i), "expr": e, "legendFormat": (legends or ["{{host}}"])[i]} for i, e in enumerate(exprs)],
         "fieldConfig": {"defaults": {"unit": unit}, "overrides": []}}
    if ptype == "stat":
        p["fieldConfig"]["defaults"]["thresholds"] = {"mode": "absolute", "steps": thresholds or [{"color": "green", "value": None}]}
    return p

panels += [
    panel("Backend up", ['up{job="carvault-backend"}'], 0, 0, 4, 4, "stat", "short", ["backend"],
          [{"color": "red", "value": None}, {"color": "green", "value": 1}]),
    panel("Requests / sec", ['sum(rate(http_requests_total[1m]))'], 4, 0, 5, 4, "stat", "reqps", ["req/s"]),
    panel("Total requests", ['sum(http_requests_total)'], 9, 0, 5, 4, "stat", "short", ["total"]),
    panel("Firing alerts", ['count(ALERTS{alertstate="firing"}) or vector(0)'], 14, 0, 5, 4, "stat", "short", ["alerts"],
          [{"color": "green", "value": None}, {"color": "red", "value": 1}]),
    panel("Targets up", ['count(up == 1)'], 19, 0, 5, 4, "stat", "short", ["up"]),
    panel("CPU usage % (per host)", ['100 - (avg by (host) (rate(node_cpu_seconds_total{mode="idle"}[2m])) * 100)'], 0, 4, 12, 8, unit="percent"),
    panel("Memory usage % (per host)", ['(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100'], 12, 4, 12, 8, unit="percent"),
    panel("Container CPU (cores)", ['sum by (host, container) (label_replace(rate(container_cpu_usage_seconds_total{id=~"/system.slice/docker-.*scope"}[2m]), "container", "$1", "id", ".*docker-(.{12}).*"))'], 0, 12, 12, 8, legends=["{{host}} {{container}}"]),
    panel("Container memory", ['sum by (host, container) (label_replace(container_memory_working_set_bytes{id=~"/system.slice/docker-.*scope"}, "container", "$1", "id", ".*docker-(.{12}).*"))'], 12, 12, 12, 8, unit="bytes", legends=["{{host}} {{container}}"]),
    panel("Request rate by route", ['sum by (route, status) (rate(http_requests_total[1m]))'], 0, 20, 12, 8, unit="reqps", legends=["{{route}} {{status}}"]),
    panel("Latency p50 / p95 / p99", [
        'histogram_quantile(0.50, sum by (le) (rate(http_request_duration_seconds_bucket[2m])))',
        'histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[2m])))',
        'histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket[2m])))'],
        12, 20, 12, 8, unit="s", legends=["p50", "p95", "p99"]),
]
dash = {"uid": "carvault", "title": "CarVault Overview", "tags": ["carvault"], "timezone": "browser",
        "schemaVersion": 39, "version": 1, "refresh": "10s", "time": {"from": "now-30m", "to": "now"},
        "panels": panels}
out = pathlib.Path(__file__).resolve().parent.parent / "monitoring/grafana/dashboards/carvault.json"
out.write_text(json.dumps(dash, indent=2))
print("wrote", out)
