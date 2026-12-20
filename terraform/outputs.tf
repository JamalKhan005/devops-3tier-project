output "ci_server_ip" { value = aws_instance.server["ci-server"].public_ip }
output "app_server_ip" { value = aws_instance.server["app-server"].public_ip }
output "monitoring_server_ip" { value = aws_instance.server["monitoring-server"].public_ip }

output "urls" {
  value = {
    app        = "http://${aws_instance.server["app-server"].public_ip}"
    jenkins    = "http://${aws_instance.server["ci-server"].public_ip}:8080"
    sonarqube  = "http://${aws_instance.server["ci-server"].public_ip}:9000"
    prometheus = "http://${aws_instance.server["monitoring-server"].public_ip}:9090"
    grafana    = "http://${aws_instance.server["monitoring-server"].public_ip}:3000"
  }
}

output "ssh_commands" {
  value = { for k, v in aws_instance.server : k => "ssh -i ~/.ssh/devops-key ubuntu@${v.public_ip}" }
}
