# Infraestructura del proyecto en Vercel como código.
#
#   $env:VERCEL_API_TOKEN = "<token>"      # PowerShell (bash: export VERCEL_API_TOKEN=...)
#   terraform -chdir=infra init
#   terraform -chdir=infra apply
#
# El estado queda local (infra/terraform.tfstate, ignorado por git): para un
# proyecto personal es suficiente. Para equipo, usar un backend remoto.

terraform {
  required_version = ">= 1.6"
  required_providers {
    vercel = {
      source  = "vercel/vercel"
      version = ">= 2.0"
    }
  }
}

provider "vercel" {
  # Lee el token de la variable de entorno VERCEL_API_TOKEN.
  team = var.team_id
}

variable "project_name" {
  type    = string
  default = "deploy-pipeline"
}

variable "team_id" {
  type        = string
  default     = null
  description = "Solo si usas un equipo de Vercel; en cuenta personal déjalo vacío"
}

resource "vercel_project" "app" {
  name = var.project_name

  # Producción pública; los previews quedan protegidos
  vercel_authentication = {
    deployment_type = "standard_protection_new"
  }
}

resource "vercel_project_environment_variable" "app_env" {
  project_id = vercel_project.app.id
  key        = "APP_ENV"
  value      = "production"
  target     = ["production"]
  sensitive  = false
}

output "project_id" {
  description = "Va en el secreto VERCEL_PROJECT_ID de GitHub"
  value       = vercel_project.app.id
}
