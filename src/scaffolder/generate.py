"""Generate a new service repository from the golden-path template.

The generated tree is everything a team needs to go from "we need a service"
to "we are writing business logic" in one step:

* a Gradle/Java service skeleton that builds with the wrapper,
* CODEOWNERS and a permissions manifest (who can read, write, deploy),
* a CI workflow that builds and tests on every push,
* a Terraform module skeleton for the AWS account baseline the service
  lands in.

Templates are plain strings with ``{{placeholder}}`` substitution — small on
purpose. The value of a golden path is in the *decisions it encodes*, not in
template-engine cleverness.
"""

from __future__ import annotations

import re
from pathlib import Path

_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")


def _context(name: str, team: str) -> dict[str, str]:
    if not _NAME_RE.match(name):
        raise ValueError(
            f"invalid service name {name!r}: use lowercase letters, digits, hyphens"
        )
    package = name.replace("-", "")
    return {
        "name": name,
        "team": team,
        "package": package,
        "class_name": "".join(part.capitalize() for part in name.split("-")) + "Application",
    }


def _render(template: str, ctx: dict[str, str]) -> str:
    out = template
    for key, value in ctx.items():
        out = out.replace("{{" + key + "}}", value)
    return out


def planned_files(name: str, team: str) -> dict[str, str]:
    """Return {relative path: content} for the whole generated tree."""
    ctx = _context(name, team)
    files = {
        "README.md": _README,
        "build.gradle": _BUILD_GRADLE,
        "settings.gradle": _SETTINGS_GRADLE,
        "gradle/wrapper/gradle-wrapper.properties": _WRAPPER_PROPS,
        ".gitignore": _GITIGNORE,
        "CODEOWNERS": _CODEOWNERS,
        "permissions.yaml": _PERMISSIONS,
        ".github/workflows/ci.yml": _CI_YML,
        f"src/main/java/com/example/{ctx['package']}/Application.java": _APP_JAVA,
        f"src/test/java/com/example/{ctx['package']}/ApplicationTest.java": _TEST_JAVA,
        "terraform/versions.tf": _TF_VERSIONS,
        "terraform/variables.tf": _TF_VARIABLES,
        "terraform/main.tf": _TF_MAIN,
        "terraform/outputs.tf": _TF_OUTPUTS,
        "terraform/README.md": _TF_README,
    }
    return {path: _render(content, ctx) for path, content in files.items()}


def generate(name: str, team: str, out_dir: str | Path, *, dry_run: bool = False) -> list[Path]:
    """Write the tree under `out_dir / name`. Returns the planned file paths.

    With ``dry_run=True`` nothing is written; the returned paths are what
    *would* be created — the mode a portal uses to preview a request.
    """
    root = Path(out_dir) / name
    files = planned_files(name, team)
    paths = [root / rel for rel in files]
    if dry_run:
        return paths
    for rel, content in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return paths


_README = """# {{name}}

A service scaffolded from the golden-path template by team `{{team}}`.

## Build and test

```console
$ gradle wrapper   # one-time: generates gradlew and the wrapper jar
$ ./gradlew build
```

## Layout

* `src/main/java/com/example/{{package}}/` — the service code
* `.github/workflows/ci.yml` — CI: build + test on every push
* `CODEOWNERS`, `permissions.yaml` — ownership and access for this repo
* `terraform/` — the AWS account baseline module for this service

## Golden-path rules

This repo was generated, not hand-assembled. If the template improves,
regenerate or cherry-pick the template changes — do not fork the layout
silently, or the path stops being golden.
"""

_BUILD_GRADLE = """plugins {
    id 'java'
}

group = 'com.example'
version = '0.1.0'

java {
    toolchain {
        languageVersion = JavaLanguageVersion.of(21)
    }
}

repositories {
    mavenCentral()
}

dependencies {
    testImplementation 'org.junit.jupiter:junit-jupiter:5.10.2'
}

tasks.named('test') {
    useJUnitPlatform()
}
"""

_SETTINGS_GRADLE = "rootProject.name = '{{name}}'\n"

_WRAPPER_PROPS = """distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\\://services.gradle.org/distributions/gradle-8.7-bin.zip
networkTimeout=10000
validateDistributionUrl=true
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
"""

_GITIGNORE = """.gradle/
build/
out/
.idea/
*.iml
.terraform/
*.tfstate
*.tfstate.*
"""

_CODEOWNERS = """# Default owners: the owning team reviews everything in this repo.
* @{{team}}

# Infrastructure changes also need a platform review.
/terraform/ @{{team}} @platform-team
"""

_PERMISSIONS = """# RBAC-style access manifest for this repository and its deployments.
# The portal/pipeline reads this file; change access by pull request, not
# by console clicks, so every grant is reviewed and auditable.
service: {{name}}
team: {{team}}
roles:
  maintainers:
    members: ["@{{team}}/leads"]
    permissions: { repo: write, deploy: approve, admin: false }
  contributors:
    members: ["@{{team}}"]
    permissions: { repo: write, deploy: trigger, admin: false }
  readers:
    members: ["@all-engineering"]
    permissions: { repo: read, deploy: none, admin: false }
"""

_CI_YML = """name: ci
on:
  push:
  pull_request:
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '21'
      - name: Build and test
        run: ./gradlew build
"""

_APP_JAVA = """package com.example.{{package}};

/** Entry point for the {{name}} service. Replace with real logic. */
public class Application {
    public static void main(String[] args) {
        System.out.println("{{name}} is up");
    }
}
"""

_TEST_JAVA = """package com.example.{{package}};

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertTrue;

class ApplicationTest {
    @Test
    void placeholder() {
        assertTrue(true);
    }
}
"""

_TF_VERSIONS = """terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region              = var.region
  allowed_account_ids = [var.account_id]

  default_tags {
    tags = local.common_tags
  }
}
"""

_TF_VARIABLES = """variable "account_id" {
  description = "The AWS account this baseline is applied to. The provider refuses any other account."
  type        = string
}

variable "region" {
  description = "Primary AWS region for this service."
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment name."
  type        = string
  default     = "prod"
}
"""

_TF_MAIN = """# Account baseline for the {{name}} service.
# Intentionally minimal: an artifacts bucket with versioning and
# encryption, and the role CI uses to deploy. Grow it by pull request.

locals {
  common_tags = {
    service     = "{{name}}"
    team        = "{{team}}"
    environment = var.environment
    managed_by  = "terraform"
  }
}

resource "aws_s3_bucket" "artifacts" {
  bucket = "{{name}}-artifacts-${var.account_id}"
}

resource "aws_s3_bucket_versioning" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "artifacts" {
  bucket                  = aws_s3_bucket.artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

data "aws_iam_policy_document" "ci_deploy_assume" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = ["token.actions.githubusercontent.com"]
    }
  }
}

resource "aws_iam_role" "ci_deploy" {
  name               = "{{name}}-ci-deploy"
  assume_role_policy = data.aws_iam_policy_document.ci_deploy_assume.json
}
"""

_TF_OUTPUTS = """output "artifacts_bucket" {
  description = "S3 bucket for build artifacts and deployment bundles."
  value       = aws_s3_bucket.artifacts.bucket
}

output "ci_deploy_role_arn" {
  description = "Role the CI pipeline assumes to deploy this service."
  value       = aws_iam_role.ci_deploy.arn
}
"""

_TF_README = """# Terraform baseline — {{name}}

The account baseline the golden path provisions for this service.

```console
$ terraform init
$ terraform validate
$ terraform plan -var account_id=<the team's account id>
```

`allowed_account_ids` in `versions.tf` pins the provider to the team's own
account: the same module cannot accidentally be applied anywhere else.
"""
