variable "project" {
  type    = string
  default = "deploy-pipeline"
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "github_repo" {
  type        = string
  description = "Repositorio autorizado a desplegar vía OIDC, formato owner/repo"
}

variable "create_github_oidc_provider" {
  type        = bool
  default     = true
  description = "false si la cuenta AWS ya tiene el proveedor OIDC de GitHub"
}

variable "container_port" {
  type    = number
  default = 8000
}

variable "cpu" {
  type    = number
  default = 256
}

variable "memory" {
  type    = number
  default = 512
}

variable "desired_count" {
  type    = number
  default = 1
}

variable "image_tag" {
  type        = string
  default     = "bootstrap"
  description = "Tag inicial; después lo gestiona el pipeline de CI/CD"
}
