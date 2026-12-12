# This repo's own GitHub settings, provisioned by the todofixthis module
# (ADR 012). Change them only here, never in the UI or through gh
terraform {
  required_version = ">= 1.9"

  required_providers {
    github = {
      source  = "integrations/github"
      version = "~> 6.0"
    }
  }
}

provider "github" {
  owner = "todofixthis"
}

module "repository" {
  source = "github.com/todofixthis/terraform-github-repository?ref=v1.3.0"

  description = "Cookiecutter template for browser plugin projects"
  name        = "cookiecutter-browser-plugin"
}
