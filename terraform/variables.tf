variable "region" {
  type    = string
  default = "eu-north-1"
}

variable "my_ip_cidr" {
  description = "Your public IP in CIDR form (x.x.x.x/32). SSH and admin ports are restricted to this."
  type        = string
}

variable "public_key_path" {
  type    = string
  default = "~/.ssh/devops-key.pub"
}

variable "ci_instance_type" {
  type    = string
  default = "m7i-flex.large"
}

variable "app_instance_type" {
  type    = string
  default = "c7i-flex.large"
}

variable "monitoring_instance_type" {
  type    = string
  default = "t3.small"
}

variable "vpc_cidr" {
  type    = string
  default = "10.0.0.0/16"
}

variable "subnet_cidr" {
  type    = string
  default = "10.0.1.0/24"
}

variable "allow_github_webhooks" {
  description = "Open Jenkins port 8080 to GitHub's webhook IP ranges (api.github.com/meta)."
  type        = bool
  default     = true
}
