#!/usr/bin/env python3
"""Draws docs/architecture.png (the system architecture) with Pillow. Run: .venv/bin/python scripts/make_architecture.py"""
import pathlib
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs/architecture.png"
FD = "/usr/share/fonts/truetype/dejavu/"
F = lambda s, b=False: ImageFont.truetype(FD + ("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"), s)
W, H = 2000, 1245
img = Image.new("RGB", (W, H), "#ffffff")
d = ImageDraw.Draw(img)

def wrap(text, font, width):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split(" "):
            t = (cur + " " + w).strip()
            if font.getlength(t) <= width: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
    return lines

def box(x1, y1, x2, y2, fill, outline, title=None, body=None, tsize=21, bsize=17, radius=14, tcolor="#111"):
    d.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=3)
    y = y1 + 12
    if title:
        for l in wrap(title, F(tsize, True), x2 - x1 - 28):
            d.text((x1 + 14, y), l, font=F(tsize, True), fill=tcolor); y += tsize + 6
        y += 2
    if body:
        for l in wrap(body, F(bsize), x2 - x1 - 28):
            d.text((x1 + 14, y), l, font=F(bsize), fill="#333"); y += bsize + 5

def arrow(pts, color, label=None, lpos=None, width=4, lsize=15, L=18):
    d.line(pts, fill=color, width=width, joint="curve")
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    p = [(x2, y2), (x2 - L * math.cos(a - 0.4), y2 - L * math.sin(a - 0.4)), (x2 - L * math.cos(a + 0.4), y2 - L * math.sin(a + 0.4))]
    d.polygon(p, fill=color)
    if label:
        lx, ly = lpos
        f = F(lsize, True)
        ls = wrap(label, f, 330)
        w = max(f.getlength(l) for l in ls) + 12; h = len(ls) * (lsize + 4) + 8
        d.rectangle([lx, ly, lx + w, ly + h], fill="#ffffff", outline=color)
        for i, l in enumerate(ls):
            d.text((lx + 6, ly + 4 + i * (lsize + 4)), l, font=f, fill=color)

# title
d.text((40, 24), "CarVault - system architecture (3-tier app + DevOps toolchain)", font=F(34, True), fill="#111")
d.text((40, 66), "AWS eu-north-1 · created by Terraform · configured by Ansible · monitored separately from CI/CD", font=F(18), fill="#555")

# row 1
box(40, 110, 470, 330, "#e8f1ff", "#2b6cb0", "Developer laptop", "Windows + WSL2 Ubuntu\nGit · Docker Desktop · Minikube\nTerraform · Ansible\nJest · Playwright · Selenium")
box(650, 110, 1290, 330, "#f1f1f4", "#444", "GitHub  (JamalKhan005/devops-3tier-project)",
    "Branches: main · dev · feature/*  (pull requests)\nGitHub Actions: unit tests → build → Trivy gate → compose stack → Playwright + Selenium → push (main)")
box(1470, 110, 1960, 330, "#e6f4ff", "#0b6fb8", "Docker Hub  (jk0005)", "carvault-backend:<tag>\ncarvault-frontend:<tag>\nVersion tags + latest")
box(1010, 350, 1290, 410, "#fff8e1", "#b7791f", "Users (browser)", None, tsize=19)

# VPC
d.rounded_rectangle([40, 440, 1960, 1070], radius=18, outline="#2f855a", width=4, fill="#f7fffa")
d.text((1400, 450), "AWS VPC 10.0.0.0/16 · public subnet", font=F(19, True), fill="#2f855a")

X = [(70, 610), (730, 1270), (1390, 1930)]
Y1, Y2 = 540, 1028
box(X[0][0], Y1, X[0][1], Y2, "#fff4e6", "#dd6b20", "ci-server  (m7i-flex.large, 8 GB)", None)
box(X[1][0], Y1, X[1][1], Y2, "#eaf7ea", "#2f855a", "app-server  (c7i-flex.large)", None)
box(X[2][0], Y1, X[2][1], Y2, "#f3ecff", "#6b46c1", "monitoring-server  (t3.small, 2 GB)", None)

def comp(col, i, title, body, fill="#ffffff", out="#999"):
    x1, x2 = X[col]; y = 595 + i * 150
    box(x1 + 18, y, x2 - 18, y + 118, fill, out, title, body, tsize=18, bsize=15, radius=10)
    return (x1 + 18, y, x2 - 18, y + 118)

c1 = comp(0, 0, "Jenkins :8080", "Multibranch pipeline (JCasC). Webhook-triggered: Sonar gate → build → Trivy → Playwright → push → deploy")
c2 = comp(0, 1, "SonarQube :9000", "Code quality + quality gate (Sonar way)")
c3 = comp(0, 2, "Trivy · Docker · exporters", "Image scan (fails on CRITICAL), build host, node-exporter :9100, cAdvisor :8082")
a1 = comp(1, 0, "nginx frontend :80", "HTML/CSS/JS (login, sign-up, add/edit/delete cars). Proxies /api to the backend")
a2 = comp(1, 1, "Node.js / Express backend :3000", "REST /api, /health, /metrics (prom-client), JWT + bcrypt")
a3 = comp(1, 2, "MySQL 8.4", "Tables: users, items · named volume (data survives restarts) · docker compose + healthchecks")
m1 = comp(2, 0, "Prometheus :9090", "Scrapes app, node-exporter, cAdvisor. Alert rules: AppDown, HighCPU, HighMemory, HighErrorRate")
m2 = comp(2, 1, "Grafana :3000", "Dashboard 'CarVault Overview' provisioned as code (CPU, memory, containers, requests, latency)")
m3 = comp(2, 2, "node-exporter · cAdvisor", "Host and container metrics of this server")

# inside-app arrows
cx = (X[1][0] + X[1][1]) // 2
mx = (X[2][0] + X[2][1]) // 2
arrow([(cx, a1[3]), (cx, a2[1])], "#2f855a", width=3, L=12)
arrow([(cx, a2[3]), (cx, a3[1])], "#2f855a", width=3, L=12)
arrow([(mx, m2[1]), (mx, m1[3])], "#6b46c1", width=3, L=12)
arrow([(X[0][0] + 270, c1[3]), (X[0][0] + 270, c2[1])], "#dd6b20", width=3, L=12)

# note under VPC
box(40, 1090, 1960, 1225, "#fffdf2", "#b7791f", "Terraform + Ansible (nothing is set up by hand)",
    "Terraform (13 resources): VPC, subnet, internet gateway, route table, 3 security groups, key pair, 3 EC2 (Ubuntu 24.04, gp3 encrypted, IMDSv2), generated Ansible inventory.\n"
    "Ansible roles: common · docker · node_exporter (+cAdvisor) · trivy · sonarqube · jenkins · app_deploy · monitoring. Secrets: Ansible Vault (never in Git), Jenkins Credentials, GitHub Secrets.\n"
    "Security groups: SSH + 8080 + 9000 + 9090 + 3000 + 9100 only from my IP; port 80 public; 8080 also open to GitHub webhook ranges. Kubernetes (Minikube, local): same 3 tiers with PVC, HPA, scaling and self-healing.",
    tsize=19, bsize=16)

# arrows
BL, GR, OR, PU = "#2b6cb0", "#444", "#dd6b20", "#6b46c1"
arrow([(470, 220), (650, 220)], BL, "git push / PR", (480, 150))
arrow([(180, 330), (180, 440)], BL, "Terraform creates · Ansible configures (SSH)", (200, 345), lsize=14)
arrow([(760, 330), (760, 405), (520, 405), (520, 595)], GR, "webhook (push, pull_request)", (545, 372))
arrow([(585, 595), (585, 425), (1700, 425), (1700, 330)], OR, "docker push (main only)", (1330, 392))
arrow([(1840, 330), (1840, 505), (1180, 505), (1180, 595)], OR, "docker pull (deploy)", (1470, 478))
arrow([(610, 654), (730, 654)], OR, None)
d.text((616, 612), "ssh", font=F(15, True), fill=OR); d.text((616, 628), "deploy", font=F(15, True), fill=OR)
arrow([(1245, 410), (1245, 595)], "#b7791f", "HTTP :80", (1262, 440))
arrow([(1390, 654), (1270, 654)], PU, None)
d.text((1282, 596), "scrape", font=F(15, True), fill=PU); d.text((1278, 612), ":3000/metrics", font=F(14, True), fill=PU)
d.text((1280, 684), ":9100 :8082", font=F(14, True), fill=PU)
arrow([(1760, Y2), (1760, 1049), (340, 1049), (340, Y2)], PU, "scrape ci-server :9100 / :8082", (900, 1036), lsize=14)

img.save(OUT)
print("wrote", OUT)
