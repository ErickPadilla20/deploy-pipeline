# Infraestructura del proyecto en Vercel como código.
#
# La aplica el pipeline (infra/reconcile.sh) en cada despliegue: si el proyecto ya
# existe lo importa y luego hace `apply`, así no hace falta un backend de estado
# remoto y cualquier cambio manual en el dashboard se revierte al estado del código.
# Token: variable de entorno VERCEL_API_TOKEN.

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

  # Demo pública: sin login de Vercel en ningún despliegue, para que el pipeline
  # pueda verificar la URL exacta de cada despliegue
  vercel_authentication = {
    deployment_type = "none"
  }
}

output "project_id" {
  value = vercel_project.app.id
}
