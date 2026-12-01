terraform {
  required_providers {
    aws = {
      source = "hashicorp/aws"
    }
  }
}

provider "aws" {
  region = var.aws_region
  # BENCHMARK_CASE: TN003
  access_key = var.aws_access_key_id
  secret_key = var.aws_secret_access_key
}

resource "aws_ssm_parameter" "db_password" {
  # BENCHMARK_CASE: TN007
  name  = "/benchmark/prod/db/password"
  type  = "SecureString"
  value = var.db_password
}
