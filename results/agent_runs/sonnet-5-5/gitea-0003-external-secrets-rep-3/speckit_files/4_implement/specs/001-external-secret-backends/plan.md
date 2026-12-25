# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

## Summary

Let an org owner register a secret backend connection (HashiCorp Vault, AWS Secrets Manager), grant it to repositories with path prefixes, and let workflows reference backend secrets that Gitea resolves when a job is handed to a runner. Resolution is added next to the existing `secret_model.GetSecretsOfTask` call in `services/actions/task.go` (`buildRunnerTask`), so values travel to the runner in the same `Secrets` map as built-in secrets and are masked by the runner. Nothing is persisted except the encrypted connection credential and the grants. Scope checks, a per-scope in-memory cache, per-job leases, and the untrusted-trigger refusal live in a new `services/extsecrets` package. Backend calls use the existing egress policy machinery (`modules/egress`) on every dial. Events go to the existing audit log and the existing job summary.

## Technical Context

**Language/Version**: Go (repo `go.mod` version), Go templates, TypeScript only where the UI needs it

**Primary Dependencies**: XORM, chi, existing `modules/egress`, `modules/secret` (AES with `setting.SecretKey`), `services/audit`; Vault over plain HTTPS (no SDK); AWS via `aws-sdk-go-v2` (`config`, `sts`, `secretsmanager`) as the only new dependency (needs `make tidy`)

**Storage**: Two new tables via a new `modelmigration/v29` step: `secret_backend` and `secret_backend_grant`. No table for values, leases or resolution events (events use `audit_event`; the lease/cache state is in memory)

**Testing**: Go unit tests (`go test -run`), integration tests under `tests/integration` with a fake Vault/AWS HTTP server; no e2e needed beyond one settings-page smoke test

**Target Platform**: Gitea server (Linux), any supported DB

**Project Type**: Web service (Go monolith with server-rendered templates)

**Performance Goals**: Resolution adds at most one backend round trip per distinct reference per scope per cache window; the task-pick transaction is not held open during backend calls

**Constraints**: Resolution happens after the task is claimed, before the payload is returned; failure must release the claim and fail the job without running steps (see research R3). Multi-node: cache and leases are per process, so cross-node invalidation uses a DB-stored `generation` counter on the connection (R6)

**Scale/Scope**: Tens of connections per org, hundreds of grants, dozens of references per job

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so there are no ratified principles to gate on. The gates below come from `AGENTS.md` and `docs/guidelines-backend.md` instead.

| Gate | Status |
|------|--------|
| Dependency direction cmd → routers → services → models → modules | Pass: `models/secret_backend` (data), `modules/extsecret` (pure path/normalization and backend clients), `services/extsecrets` (resolver, cache, leases), routers on top |
| Reuse existing audit, egress, secret encryption, job summary | Pass |
| Docs and locale rules (only `locale_en-US.json`, concise docs) | Pass |
| Fewest and fastest tests, unit where possible | Pass: path normalization and scope/cache logic are unit-tested; one integration file per surface |
| No code for theoretical edge cases | Pass: each edge case in the spec maps to a concrete threat (see research) |

Post-design re-check: unchanged, still passing. The one deviation worth a reviewer's eye is the new AWS SDK dependency (Complexity Tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   └── workflow-syntax.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v29/v370.go             # create secret_backend, secret_backend_grant (+ test)
modelmigration/migrations.go           # register migration 370
models/secret_backend/                 # Connection, Grant, find/CRUD, cascade deletes (+ tests)
models/audit/action.go                 # new org-scope actions: connection and grant add/update/remove, resolve
models/organization/org.go (or hook)   # delete connections when the org is deleted
modules/setting/actions.go             # [actions.external_secrets] ENABLED=false, CACHE_TTL default, HEALTH_CHECK_INTERVAL
modules/extsecret/                     # reference parsing, path expansion + normalization, Backend interface
modules/extsecret/vault/               # Vault AppRole client over the egress transport
modules/extsecret/awssm/               # AWS STS AssumeRole + Secrets Manager
modules/egress/policies.go             # NewSecretBackendPolicy() built on NewSecurityPolicy
services/extsecrets/                   # Resolve(), scope check, cache, leases, invalidation, health cron
services/actions/task.go               # call resolver in buildRunnerTask; release on finish/cancel
services/actions/run job completion    # release leases (hook into existing task-finished path)
services/audit/                        # RecordResolution / connection and grant events
routers/web/org/setting/secret_backends.go   # list/create/edit/delete, grants, passthrough toggle
routers/api/v1/org/secret_backend.go   # REST API, swagger annotations
routers/api/v1/api.go, routers/web/web.go    # routes behind owner check and feature flag
modules/structs/secret_backend.go      # API request/response structs (no credential field in responses)
templates/org/settings/secret_backends*.tmpl, navbar.tmpl
options/locale/locale_en-US.json
templates/swagger/v1_json.tmpl         # via make generate-swagger
docs/ (user docs page for the feature)
tests/integration/extsecrets_*_test.go
```

**Structure Decision**: Follow Gitea's layered layout. Pure logic (reference parsing, path normalization, backend clients) sits in `modules`, state and policy decisions in `services/extsecrets`, persistence in a new `models/secret_backend` package. The existing org Actions settings area and `/api/v1/orgs/{org}/actions` group host the UI and API.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New dependency `aws-sdk-go-v2` | SigV4 signing and STS session tags for per-scope identity (FR-018) | Hand-rolled SigV4 is security-critical code we would have to maintain |
| DB `generation` counter on connections | Cache invalidation across multiple Gitea nodes (FR-021) | Per-process invalidation alone would serve stale values on other nodes after a revocation |
