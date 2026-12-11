terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.80"
    }
  }

  # Configuración parcial: bucket y región se pasan en `terraform init`
  #   terraform -chdir=infra init -backend-config="bucket=<tu-bucket>" -backend-config="region=us-east-1"
  backend "s3" {
    key          = "deploy-pipeline/terraform.tfstate"
    encrypt      = true
    use_lockfile = true # bloqueo nativo en S3 (Terraform >= 1.10), sin DynamoDB
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project   = var.project
      ManagedBy = "terraform"
    }
  }
}
