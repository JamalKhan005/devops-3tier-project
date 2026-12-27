#!/usr/bin/env python3
"""Renders docs/terminal/*.txt as terminal-style PNGs (docs/screenshots/) and builds the Word report."""
import pathlib
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parent.parent
TERM, SHOTS = ROOT / "docs/terminal", ROOT / "docs/screenshots"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

# (file stem, module heading, caption)
TERMINAL = [
    ("m1-git-prs", "Module 1 - Version control", "Branches and pull requests (git and gh output)"),
    ("m1-git-log", "Module 1 - Version control", "Commit history of main (merge commits from pull requests)"),
    ("m2-docker-ps", "Module 2 - Containerization", "docker compose ps and built images"),
    ("m2-docker-push", "Module 2 - Containerization", "Images pushed to Docker Hub with version tags"),
    ("m2-dockerhub-tags", "Module 2 - Containerization", "Docker Hub tags (queried from the Docker Hub API)"),
    ("m3-pods-services", "Module 3 - Kubernetes (Minikube)", "Pods and services"),
    ("m3-scaling", "Module 3 - Kubernetes (Minikube)", "Scaling the backend 2 -> 4 -> 2"),
    ("m3-self-healing", "Module 3 - Kubernetes (Minikube)", "Self-healing: deleted pod is replaced"),
    ("m7-k8s-monitoring", "Module 7 - Monitoring", "Minikube pod metrics sent to Prometheus (kube-state-metrics + Prometheus agent)"),
    ("m4-terraform-apply", "Module 4 - Terraform", "terraform apply: 13 resources and outputs"),
    ("m4-terraform-output", "Module 4 - Terraform", "terraform output: IPs and URLs"),
    ("m4-aws-servers", "Module 4 - Terraform", "The 3 EC2 servers on AWS (aws ec2 describe-instances)"),
    ("m4-aws-network", "Module 4 - Terraform", "VPC, subnet and security groups created by Terraform (AWS CLI)"),
    ("m4-ansible-recap", "Module 4 - Ansible", "ansible-playbook recap"),
    ("m5-jenkins-build1", "Module 5 - CI/CD", "Jenkins pipeline stages (build #1)"),
    ("m5-jenkins-auto-trigger", "Module 5 - CI/CD", "Builds started automatically by GitHub push events (webhook)"),
    ("m5-jenkins-failing-pr12", "Module 5 - CI/CD", "Deliberately failing pull request: pipeline stops at Playwright, push and deploy skipped"),
    ("m5-github-actions-runs", "Module 5 - CI/CD", "GitHub Actions runs (success and the deliberate failure)"),
    ("m6-playwright", "Module 6 - Testing", "Playwright results"),
    ("m6-selenium", "Module 6 - Testing", "Selenium results"),
    ("m7-prometheus-targets", "Module 7 - Monitoring", "Prometheus targets and app health on EC2"),
    ("m7-alert-trigger", "Module 7 - Monitoring", "Stopping the backend to trigger the alert"),
    ("m7-alert-firing", "Module 7 - Monitoring", "AppDown alert firing"),
    ("m8-sonarqube", "Module 8 - DevSecOps", "SonarQube quality gate and metrics"),
    ("m8-trivy", "Module 8 - DevSecOps", "Trivy: 0 CRITICAL after patching base images"),
]
BROWSER = [
    ("app-login", "App", "CarVault login page (EC2)"), ("app-signup", "App", "Create account tab (self-service sign-up)"),
    ("app-inventory", "App", "CarVault inventory with status, edit and delete (EC2)"),
    ("m1-github-repo", "Module 1 - Version control", "GitHub repository"),
    ("m1-github-branches", "Module 1 - Version control", "Branches"),
    ("m1-github-prs", "Module 1 - Version control", "Pull requests (merged, plus the closed failing demo)"),
    ("m1-github-commits", "Module 1 - Version control", "Commit history on main"),
    ("m5-jenkins-multibranch", "Module 5 - CI/CD", "Jenkins Multibranch job: branches and pull requests"),
    ("m5-jenkins-main-run", "Module 5 - CI/CD", "Jenkins main branch: all stages green"),
    ("m5-jenkins-main-console", "Module 5 - CI/CD", "Jenkins main console output (Finished: SUCCESS)"),
    ("m5-jenkins-webhook-cause", "Module 5 - CI/CD", "dev build started by a GitHub push event"),
    ("m5-jenkins-failing-run", "Module 5 - CI/CD", "Failing pull request: red at UI tests, push and deploy skipped"),
    ("m5-jenkins-failing-console", "Module 5 - CI/CD", "Failing pull request console output"),
    ("m5-jenkins-credentials", "Module 5 - CI/CD", "Jenkins credentials (created by Ansible, not in Git)"),
    ("m5-github-actions", "Module 5 - CI/CD", "GitHub Actions workflow runs"),
    ("m5-github-actions-failing-run", "Module 5 - CI/CD", "GitHub Actions: the deliberately failing run"),
    ("m8-sonarqube-dashboard", "Module 8 - DevSecOps", "SonarQube dashboard (quality gate)"),
    ("m8-sonarqube-projects", "Module 8 - DevSecOps", "SonarQube projects overview"),
    ("m7-prometheus-targets", "Module 7 - Monitoring", "Prometheus targets (browser)"),
    ("m7-prometheus-alerts", "Module 7 - Monitoring", "Prometheus alerts (AppDown firing)"),
    ("m4-aws-console", "Module 4 - Terraform", "AWS console: the 3 EC2 instances"),
    ("m7-grafana-dashboard", "Module 7 - Monitoring", "Grafana: CarVault Overview - app overview, servers and containers"),
    ("m7-grafana-containers", "Module 7 - Monitoring", "Grafana: Docker containers running per server (cAdvisor)"),
    ("m7-grafana-pods", "Module 7 - Monitoring", "Grafana: Kubernetes pods, deployments, HPA and restarts (Minikube)"),
    ("m7-grafana-requests", "Module 7 - Monitoring", "Grafana: request rate and latency"),
    ("m7-grafana-datasource", "Module 7 - Monitoring", "Grafana provisioned data source"),
]

def render(txt: pathlib.Path, out: pathlib.Path):
    lines = txt.read_text(errors="replace").rstrip().splitlines()[:60]
    lines = [l.replace("\t", "    ")[:150] for l in lines]
    f = ImageFont.truetype(FONT, 15)
    w = max(60, max(len(l) for l in lines)) * 9 + 40
    h = len(lines) * 21 + 70
    img = Image.new("RGB", (w, h), "#0c0c0c")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 30], fill="#2d2d2d")
    for i, c in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        d.ellipse([12 + i * 22, 9, 24 + i * 22, 21], fill=c)
    d.text((100, 7), "WSL Ubuntu - ~/devops-3tier-project", font=f, fill="#cccccc")
    for n, l in enumerate(lines):
        col = "#7ee787" if l.startswith("$") else "#d0d0d0"
        d.text((20, 45 + n * 21), l, font=f, fill=col)
    img.save(out)

doc = Document()
doc.add_heading("CarVault - DevOps Semester Project Report", 0)
doc.add_paragraph("3-tier car inventory app with Git/GitHub, Docker, Kubernetes (Minikube), Terraform, Ansible, "
                  "Jenkins, GitHub Actions, Playwright/Selenium, Prometheus/Grafana, SonarQube and Trivy. "
                  "Screenshots below are generated from real command output and live dashboards.")
def link(par, url, text=None):
    """Adds a real, clickable hyperlink (blue, underlined) to a paragraph."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    rid = par.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
    r = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
    c = OxmlElement("w:color"); c.set(qn("w:val"), "0563C1"); rpr.append(c)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
    r.append(rpr); tx = OxmlElement("w:t"); tx.text = text or url; r.append(tx); h.append(r)
    par._p.append(h)

LINKS = [
    ("GitHub repository", "https://github.com/JamalKhan005/devops-3tier-project"),
    ("Google Drive (project submission folder)", "https://drive.google.com/drive/folders/1eot-pTfpbsyEFQrz1ldbbK7K4Xvgk7OB?usp=drive_link"),
    ("Google Drive (project zip: Project (CarVault))", "https://drive.google.com/drive/folders/1OnpVZL7AcSgQMuc20P6Z41_4dnVnMCV6"),
    ("Docker Hub - backend image", "https://hub.docker.com/r/jk0005/carvault-backend"),
    ("Docker Hub - frontend image", "https://hub.docker.com/r/jk0005/carvault-frontend"),
    ("GitHub Actions runs", "https://github.com/JamalKhan005/devops-3tier-project/actions"),
    ("Pull requests", "https://github.com/JamalKhan005/devops-3tier-project/pulls?q=is%3Apr"),
]
doc.add_heading("Links", 1)
for label, url in LINKS:
    par = doc.add_paragraph(style="List Bullet"); par.add_run(label + ": ").bold = True; link(par, url)
doc.add_heading("Summary of results", 1)
rows = [("Module", "Result"),
    ("1 Git/GitHub", "main, dev and feature branches; 23 pull requests (merged through dev to main); commit history"),
    ("2 Docker", "Multi-stage non-root images; compose with healthchecks and volume; tagged images on Docker Hub; app running on EC2"),
    ("3 Kubernetes", "Minikube: deployments, services, PVC, HPA; scaling 2->4->2 and self-healing demonstrated"),
    ("4 Terraform/Ansible", "13 AWS resources created; 3 servers configured by 8 Ansible roles with no manual steps"),
    ("5 CI/CD", "Jenkins Multibranch + GitHub Actions, started automatically by push events; deliberate failure stops at Playwright"),
    ("6 Testing", "Jest 15 tests, Playwright 9 tests, Selenium 2 tests; reports from the pipelines"),
    ("7 Monitoring", "Prometheus (8 targets + Minikube pods via remote write), Grafana dashboard as code: app health, servers, containers running per server, Kubernetes pods; AppDown alert demonstrated"),
    ("8 DevSecOps", "SonarQube quality gate Passed; Trivy 0 CRITICAL (3 HIGH in a base-image library)")]
t = doc.add_table(rows=len(rows), cols=2); t.style = "Light Grid Accent 1"
for i, (a, b) in enumerate(rows):
    t.cell(i, 0).text, t.cell(i, 1).text = a, b
doc.add_heading("Architecture", 1)
doc.add_picture(str(ROOT / "docs/architecture.png"), width=Inches(6.5))
doc.add_paragraph("Three tiers (nginx frontend, Express backend, MySQL), deployed to three AWS servers created by Terraform and configured by Ansible. "
                  "Jenkins and GitHub Actions run the pipeline; Prometheus and Grafana monitor from a separate server.")
last = None
def add(img, head, cap):
    global last
    if head != last:
        doc.add_heading(head, 1); last = head
    doc.add_paragraph(cap).runs[0].bold = True
    doc.add_picture(str(img), width=Inches(6.3))

for stem, head, cap in sorted(TERMINAL, key=lambda x: x[1]):
    t = TERM / f"{stem}.txt"
    if not t.exists():
        continue
    out = SHOTS / f"term-{stem}.png"
    render(t, out)
    add(out, head, cap)
for stem, head, cap in sorted(BROWSER, key=lambda x: x[1]):
    p = SHOTS / f"{stem}.png"
    if p.exists():
        add(p, head + " (browser)", cap)
dest = ROOT / "docs/CarVault-DevOps-Report.docx"
doc.save(dest)
print("wrote", dest)
