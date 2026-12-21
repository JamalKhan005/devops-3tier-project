# ---------- Network ----------
resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  tags                 = { Name = "carvault-vpc" }
}

resource "aws_internet_gateway" "igw" {
  vpc_id = aws_vpc.main.id
  tags   = { Name = "carvault-igw" }
}

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = var.subnet_cidr
  map_public_ip_on_launch = true
  tags                    = { Name = "carvault-public-subnet" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.igw.id
  }
  tags = { Name = "carvault-public-rt" }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# ---------- GitHub webhook ranges (IPv4 only) ----------
data "http" "github_meta" {
  url = "https://api.github.com/meta"
}

locals {
  # Last known GitHub webhook ranges. Used only if api.github.com/meta cannot be read
  # (for example "API rate limit exceeded" on a shared network), so terraform plan/apply never breaks.
  github_hooks_fallback = [
    "9.234.106.48/28", "9.234.98.160/28", "9.234.98.176/28",
    "192.30.252.0/22", "185.199.108.0/22", "140.82.112.0/20", "143.55.64.0/20",
  ]
  github_hooks = var.allow_github_webhooks ? try(
    [for c in jsondecode(data.http.github_meta.response_body).hooks : c if !strcontains(c, ":")],
    local.github_hooks_fallback
  ) : []
}

# ---------- Security groups ----------
# Shared rule: all traffic between our own servers (Jenkins -> app deploy, Prometheus scraping).
resource "aws_security_group" "internal" {
  name        = "carvault-internal"
  description = "Traffic between CarVault servers"
  vpc_id      = aws_vpc.main.id
  ingress {
    description = "all from VPC"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = [var.vpc_cidr]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "carvault-internal" }
}

resource "aws_security_group" "admin" {
  name        = "carvault-admin"
  description = "SSH and admin UIs from my IP only; app port 80 public"
  vpc_id      = aws_vpc.main.id

  dynamic "ingress" {
    for_each = { ssh = 22, jenkins = 8080, sonarqube = 9000, prometheus = 9090, grafana = 3000, node_exporter = 9100, cadvisor = 8082 }
    content {
      description = ingress.key
      from_port   = ingress.value
      to_port     = ingress.value
      protocol    = "tcp"
      cidr_blocks = [var.my_ip_cidr]
    }
  }

  ingress {
    description = "app (public)"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "carvault-admin" }
}

resource "aws_security_group" "github_webhook" {
  count       = length(local.github_hooks) > 0 ? 1 : 0
  name        = "carvault-github-webhook"
  description = "GitHub webhook IPs to Jenkins 8080"
  vpc_id      = aws_vpc.main.id
  ingress {
    description = "GitHub hooks to Jenkins"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = local.github_hooks
  }
  tags = { Name = "carvault-github-webhook" }
}

# ---------- Key pair (public key only) ----------
resource "aws_key_pair" "devops" {
  key_name   = "carvault-devops-key"
  public_key = file(pathexpand(var.public_key_path))
}

# ---------- AMI: Ubuntu 24.04 LTS ----------
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}

# ---------- Instances ----------
locals {
  servers = {
    "ci-server"         = { type = var.ci_instance_type, disk = 30, extra_sg = true }
    "app-server"        = { type = var.app_instance_type, disk = 20, extra_sg = false }
    "monitoring-server" = { type = var.monitoring_instance_type, disk = 20, extra_sg = false }
  }
}

resource "aws_instance" "server" {
  for_each      = local.servers
  ami           = data.aws_ami.ubuntu.id
  instance_type = each.value.type
  subnet_id     = aws_subnet.public.id
  key_name      = aws_key_pair.devops.key_name
  vpc_security_group_ids = concat(
    [aws_security_group.admin.id, aws_security_group.internal.id],
    each.value.extra_sg ? aws_security_group.github_webhook[*].id : []
  )
  metadata_options {
    http_tokens = "required" # IMDSv2
  }
  root_block_device {
    volume_type = "gp3"
    volume_size = each.value.disk
    encrypted   = true
  }
  tags = { Name = each.key, Role = each.key }
}

# ---------- Ansible inventory (generated, git-ignored) ----------
resource "local_file" "ansible_inventory" {
  filename        = "${path.module}/../ansible/inventory/hosts.ini"
  file_permission = "0644"
  content         = <<-EOT
    [ci]
    ci-server ansible_host=${aws_instance.server["ci-server"].public_ip} private_ip=${aws_instance.server["ci-server"].private_ip}

    [app]
    app-server ansible_host=${aws_instance.server["app-server"].public_ip} private_ip=${aws_instance.server["app-server"].private_ip}

    [monitoring]
    monitoring-server ansible_host=${aws_instance.server["monitoring-server"].public_ip} private_ip=${aws_instance.server["monitoring-server"].private_ip}

    [all:vars]
    ansible_user=ubuntu
    ansible_ssh_private_key_file=~/.ssh/devops-key
    ansible_python_interpreter=/usr/bin/python3
  EOT
}
