"""Generate a service into a temp dir and assert the whole tree."""

import pytest

from scaffolder.generate import generate, planned_files

NAME = "payments-api"
TEAM = "payments"


def test_generate_creates_the_full_tree(tmp_path):
    paths = generate(NAME, TEAM, tmp_path)
    root = tmp_path / NAME
    assert paths and all(p.is_file() for p in paths)
    for rel in [
        "README.md",
        "build.gradle",
        "settings.gradle",
        "gradle/wrapper/gradle-wrapper.properties",
        "CODEOWNERS",
        "permissions.yaml",
        ".github/workflows/ci.yml",
        "src/main/java/com/example/paymentsapi/Application.java",
        "src/test/java/com/example/paymentsapi/ApplicationTest.java",
        "terraform/main.tf",
        "terraform/variables.tf",
        "terraform/versions.tf",
        "terraform/outputs.tf",
    ]:
        assert (root / rel).is_file(), rel


def test_generated_content_uses_the_service_identity(tmp_path):
    generate(NAME, TEAM, tmp_path)
    root = tmp_path / NAME
    app = (root / "src/main/java/com/example/paymentsapi/Application.java").read_text()
    assert "package com.example.paymentsapi;" in app
    assert "payments-api is up" in app
    settings = (root / "settings.gradle").read_text()
    assert "payments-api" in settings
    codeowners = (root / "CODEOWNERS").read_text()
    assert "@payments" in codeowners


def test_permissions_manifest_names_the_team(tmp_path):
    generate(NAME, TEAM, tmp_path)
    perms = (tmp_path / NAME / "permissions.yaml").read_text()
    assert "service: payments-api" in perms
    assert "team: payments" in perms
    assert "maintainers" in perms


def test_terraform_baseline_is_account_pinned(tmp_path):
    generate(NAME, TEAM, tmp_path)
    versions = (tmp_path / NAME / "terraform/versions.tf").read_text()
    assert "allowed_account_ids" in versions
    main = (tmp_path / NAME / "terraform/main.tf").read_text()
    assert "aws_s3_bucket" in main
    assert "payments-api" in main


def test_ci_workflow_builds_with_gradle(tmp_path):
    generate(NAME, TEAM, tmp_path)
    ci = (tmp_path / NAME / ".github/workflows/ci.yml").read_text()
    assert "./gradlew build" in ci


def test_dry_run_writes_nothing(tmp_path):
    paths = generate(NAME, TEAM, tmp_path, dry_run=True)
    assert paths  # the plan is non-empty
    assert not (tmp_path / NAME).exists()


def test_planned_files_match_what_generate_writes(tmp_path):
    planned = planned_files(NAME, TEAM)
    generate(NAME, TEAM, tmp_path)
    on_disk = {
        str(p.relative_to(tmp_path / NAME))
        for p in (tmp_path / NAME).rglob("*") if p.is_file()
    }
    assert on_disk == set(planned)


def test_invalid_name_is_rejected():
    with pytest.raises(ValueError):
        planned_files("Bad Name!", TEAM)
