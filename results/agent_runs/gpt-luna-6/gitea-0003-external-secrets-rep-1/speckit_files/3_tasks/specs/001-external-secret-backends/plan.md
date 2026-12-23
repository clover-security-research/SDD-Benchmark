# Implementation Plan: External Secret Backends for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

## Summary

Add organization-managed Vault and AWS Secrets Manager connections, path grants, and a job-level external-secret reference. Resolve each reference server-side after the Actions job is claimed but before its runner payload is returned. The `services/actions` task assembly uses the existing `models/secret` function for stored secrets, then adds authorized external values to the same runner secret map. Encrypt connection authentication material with Gitea's existing secret encryption, apply the existing egress policy to all provider requests, and record value-free resolution and lease metadata.

The design uses separate provider adapters behind a small backend interface. The Vault adapter uses job-scoped OIDC authentication and supports latest-value reads and leases. The AWS adapter uses job-scoped OIDC web identity to assume a configured role and reads the current Secrets Manager version. Organization management remains in Go handlers and templates; the runner protocol stays unchanged because resolved values are added to the existing task secret map.

## Technical Context

**Language/Version**: Go 1.27 for backend; Go templates for the first-release organization settings UI, using existing frontend conventions.

**Primary Dependencies**: Existing chi routing, XORM, Actions job parser and runner protocol, audit service, secret encryption, and egress policy. Add the HashiCorp Vault API client and AWS SDK for Go v2 Secrets Manager/STS clients for the two provider adapters; no new frontend framework.

**Storage**: Existing SQL database through XORM. Add organization connection and grant records, value-free per-job resolution/audit records, and encrypted lease handles needed to renew or revoke active credentials. Never persist resolved secret values.

**Testing**: Existing Go unit and integration test suites, with provider adapter tests using HTTP test servers and Actions integration coverage for authorization, fail-closed task preparation, fork denial, reusable workflow scoping, and masking. Settings behavior follows existing org settings tests; UI tests use the current Vitest/e2e setup where needed.

**Target Platform**: Gitea server deployments supported by the repository; the feature integrates with Actions runners through the existing runner v1 task payload.

**Project Type**: Go web application with Vue/TypeScript and Go-template organization settings.

**Performance Goals**: For an eligible backend response within two seconds, keep the 95th percentile added job startup latency at or below five seconds, per SC-006. Resolve only references used by that job and deduplicate identical requests within one job.

**Constraints**: Disabled by default. Authorize the current repository, evaluated environment, connection, and fully expanded path before cache lookup or provider access. Use the 60-second default freshness window only inside the same job identity boundary. Apply egress controls at save time and on every connection use. Exclude secret values, provider credentials, and lease handles from logs, summaries, and audit records. Do not return external secrets to external fork pull-request jobs. Active-job cancellation depends on a provider-observable revocation/renewal signal; static values already injected into a job cannot be recalled.

**Scale/Scope**: Organization-owned connections; first release supports Vault and AWS Secrets Manager, value resolution and optional scoped passthrough, selected repositories/environments, path-prefix grants, health checks, and job resolution history. Azure, Google Cloud, version pinning, and non-Actions consumers remain out of scope.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only unfilled template placeholders and defines no ratified principles or gates. There are no constitution requirements to evaluate; the design follows the repository's documented dependency direction, uses existing Go/XORM/Actions patterns, and introduces provider dependencies only for the specified integrations. **Gate: PASS (no ratified gates found).**

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── connection-management.md
│   └── workflow-reference.md
└── tasks.md              # Created by the separate $speckit-tasks step
```

### Source Code (repository root)

```text
models/actions/                 # Connection, grant, resolution, and lease records
models/audit/                   # Audit action definitions for connection changes
modelmigration/v29/              # Schema migration for external-secret records
modules/actions/jobparser/      # Parse and validate job external-secret declarations
modules/egress/                 # External-secrets usage policy factory
modules/setting/actions.go      # Default-off instance feature setting
custom/conf/app.example.ini     # Example configuration for the feature setting
services/actions/               # Job-scoped resolution, authorization, lease lifecycle
services/external_secrets/      # Vault and AWS provider adapters and shared contracts
services/cron/                  # Periodic connection health checks and lease maintenance
routers/web/org/                # Owner-only connection and policy management handlers
routers/web/                    # Organization settings routes
templates/org/settings/         # Connection and policy management UI
options/locale/locale_en-US.json # English labels and validation messages
docs/                           # Configuration cheat-sheet companion update is coordinated separately
tests/integration/              # Job resolution and organization authorization coverage
```

**Structure Decision**: Keep the feature within Gitea's existing single Go web application. Models own persisted records; services own provider calls, authorization, health, and lease behavior; routers and templates implement the owner-facing UI. Provider adapters live in a focused service package and are called from `services/actions/task.go:buildRunnerTask`, after the existing `models/secret.GetSecretsOfTask` supplies stored secrets. This preserves the documented dependency direction from services to models. Use the existing `modules/egress/policy.Policy` rather than a separate network stack. New migration code belongs in `modelmigration/v29` for the repository's 1.29 rollout.

## Phase 0: Outline & Research

Completed decisions and alternatives are recorded in [research.md](research.md). The main design inputs were the existing Gitea Actions task assembly and OIDC issuer, existing secret encryption and egress policy, and GitHub/GitLab CI secret behavior.

## Phase 1: Design & Contracts

The persisted entities and invariants are specified in [data-model.md](data-model.md). The organization management and workflow syntax contracts are in [contracts/connection-management.md](contracts/connection-management.md) and [contracts/workflow-reference.md](contracts/workflow-reference.md). Runnable validation scenarios are in [quickstart.md](quickstart.md).

### Post-design Constitution Check

No ratified constitution gates exist. The design preserves the existing dependency direction, uses the existing runner task secret map, and confines provider access to backend services. **Gate: PASS.**

## Complexity Tracking

No constitution violations identified.
