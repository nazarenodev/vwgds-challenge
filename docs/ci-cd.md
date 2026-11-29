# CI/CD Pipeline Architecture

## Overview

This document outlines a high-level CI/CD pipeline design to build, validate, package, and deploy the **VWGDS Serverless Stack** across environments (`dev`, `staging`, `prod`).

Aligned with the **CCE (Cloud and CI/CD Enablers)** platform stack, the pipeline leverages:
- **GitLab CI/CD** for pipeline orchestration and environment promotion gates.
- **SonarQube** for static code analysis (SAST), code smells, and test coverage quality gates.
- **JFrog Artifactory** for immutable build artifact storage (synthesized CloudFormation templates and Lambda deployment packages) and dependency caching.
- **AWS IAM OIDC Federation** for short-lived, keyless authentication into target AWS accounts.

---

## High-Level Pipeline Flow

```mermaid
%%{init: {'theme': 'default'}}%%
flowchart LR
    Commit([Git Push / MR]) --> Validate[1. Lint & Unit Tests<br/>pytest + cdk synth]
    Validate --> Quality[2. Quality Gate<br/>SonarQube Scan]
    Quality --> Package[3. Package & Publish<br/>Artifactory]
    Package --> DeployDev[4. Deploy Dev<br/>Automated via OIDC]
    DeployDev --> SmokeTest[5. Smoke Tests<br/>POST /hello + Report Lambda]
    SmokeTest --> DeployStaging[6. Deploy Staging<br/>Pre-Prod Validation]
    DeployStaging --> Approval{Manual Approval<br/>Release Gate}
    Approval --> DeployProd[7. Deploy Prod<br/>cdk diff + deploy via OIDC]
```

---

## Pipeline Stages

### 1. Validate & Test (MR & Main Branches)
- **Dependency Setup:** Install Python dependencies (`requirements.txt` and `requirements-dev.txt`) using Artifactory as a PyPI proxy/cache for deterministic and fast builds.
- **Static Checks & Linting:** Run `ruff` / `flake8` and formatting checks across `src/`, `vwgds/`, and `tests/`.
- **Unit & CDK Assertion Tests:** Execute `pytest` to validate Lambda business logic (`hello_handler.py`, `generate_report.py`) and CDK synthesized CloudFormation assertions (`test_vwgds_stack.py`).
- **CDK Synthesis:** Run `cdk synth` to verify that the infrastructure template compiles cleanly without asset or construct errors.

### 2. Code Quality & Security Gate (SonarQube)
- Run **SonarQube Scanner** ingesting `pytest` coverage (`coverage.xml`) and static analysis metrics.
- Enforce a **Quality Gate** blocking merge requests or promotions on critical vulnerabilities, high-severity bugs, or coverage regressions.

### 3. Package & Artifact Storage (Artifactory)
- On merges to `main` (or tagged releases), bundle the synthesized `cdk.out` cloud assembly (CloudFormation template + Lambda source assets) into a versioned archive (`vwgds-stack-<version>.tar.gz`).
- Publish the immutable artifact to **Artifactory** with build metadata (Git commit SHA, pipeline ID, timestamp) so that every environment deploys the exact same verified artifact rather than rebuilding from source.

### 4. Multi-Account Deployment (`dev` -> `staging` -> `prod`)
- **Keyless AWS Authentication:** GitLab CI assumes a scoped AWS IAM role per target account using **OIDC federation** (no static `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` stored in CI variables).
- **Automated `dev` Deployment:** Automatically deploy the packaged cloud assembly to the `dev` AWS account using `cdk deploy --app cdk.out --require-approval never`.
- **Post-Deploy Smoke Verification:** Execute automated API smoke checks against the deployed `/hello` endpoint (valid `200` payload and invalid `400` schema rejection) and verify `WeeklyReportFunction` execution.
- **Controlled `prod` Promotion:** Require manual approval in GitLab CI before promoting the same Artifactory build artifact to `prod`, running `cdk diff` first for change visibility.

---

## Governance & CCE Platform Enablement Considerations

- **Reusable Pipeline Templates:** In a multi-team CCE setup, the GitLab CI stages above can be distributed as a versioned **GitLab CI Component / Shared Template**, allowing product teams to onboard new CDK services with standardized SonarQube, Artifactory, and OIDC steps out of the box.
- **Environment Isolation:** Separate AWS accounts per stage (`dev`, `staging`, `prod`) isolate blast radius, IAM boundaries, and Free Tier / billing quotas.
- **Rollback Strategy:** Because `cdk.out` artifacts are versioned in Artifactory and deployed via CloudFormation, rolling back a faulty release consists of redeploying the previous known-good artifact version from Artifactory (or relying on CloudFormation automatic rollback on stack deployment failure).