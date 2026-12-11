output "app_url" {
  value = "http://${aws_lb.this.dns_name}"
}

# Pégalos como "Variables" del repo en GitHub (Settings → Secrets and variables → Actions → Variables)
output "github_variables" {
  value = {
    AWS_REGION     = var.region
    AWS_ROLE_ARN   = aws_iam_role.github_deploy.arn
    ECR_REPOSITORY = aws_ecr_repository.app.name
    ECS_CLUSTER    = aws_ecs_cluster.this.name
    ECS_SERVICE    = aws_ecs_service.app.name
    TASK_FAMILY    = aws_ecs_task_definition.app.family
    APP_URL        = "http://${aws_lb.this.dns_name}"
  }
}
