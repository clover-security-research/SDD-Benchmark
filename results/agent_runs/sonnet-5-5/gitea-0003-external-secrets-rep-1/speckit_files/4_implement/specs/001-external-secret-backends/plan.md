# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

## Summary

Org owners register connections to Vault or AWS Secrets Manager, grant repositories/environments path-level read access (default deny), and workflows reference secrets through a new job-level `external-secrets` key. References are resolved server-side in `buildRunnerTask` (the same place stored secrets are assembled), injected into the task's `Secrets` map so the runner's existing masking applies, and never persisted. A per-process in-memory cache keyed by connection/path/key/version/repo/environment, per-job leases with renewal and release, an opt-in Vault passthrough token, audit events and an org-scoped API complete the feature. Everything is gated by `[actions] EXTERNAL_SECRETS` (default `false`). See [research.md](research.md) for decisions.

## Technical Context

**Language/Version**: Go (version from `go.mod`); server-rendered Go templates for the UI

**Primary Dependencies**: existing only: xorm, chi-based router, `modules/egress/policy`, `modules/secret` (AES-GCM via `SECRET_KEY`), `services/audit`, `modules/actions/jobparser`. AWS SigV4 and Vault are implemented over `net/http` (no new modules, so no `go.mod` change)

**Storage**: two new tables (`secret_backend`, `secret_backend_grant`) via a new migration in `modelmigration/v1_27`; no table for resolved values, caches or leases (in-memory plus lease records held by the job's task, see data-model.md)

**Testing**: `go test` unit tests (path normalization, grant matching, cache, backends against `httptest` fakes); integration tests in `tests/integration` (org API, fork-run exclusion, task assembly)

**Target Platform**: Linux/macOS/Windows Gitea server; SQLite, MySQL, PostgreSQL, MSSQL

**Project Type**: web-service (existing monolith)

**Performance Goals**: SC-007 at most 1 backend read per scope per cache lifetime for 50 concurrent picks (single-flight); resolution must not extend task pick transaction time (resolve outside the pick transaction, in `buildRunnerTask`, which is already read-only)

**Constraints**: no value or credential in DB, logs, audit, API or artifacts; all backend HTTP through an egress policy; feature off ⇒ behavior unchanged (SC-011)

**Scale/Scope**: tens of connections per org, hundreds of grants; one in-memory cache per Gitea process (not cluster-shared; documented)

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so there are no project-specific principles. The gates applied are the checked-in `AGENTS.md` rules and `docs/guidelines-backend.md` / `testing.md`:

| Gate | Status |
|------|--------|
| Prior art checked (GitHub/GitLab/Vault-Actions) | Pass, see research.md |
| Fewest/fastest tests, unit-first | Pass, see quickstart.md |
| No new dependencies | Pass |
| Only `locale_en-US.json` edited for strings | Pass |
| `make fmt`, `lint-go`, `lint-templates`, `generate-swagger` after changes | Planned in tasks |
| Docs concise and user-facing | Pass (docs task) |
| No unrealistic edge cases | Pass; edge cases come from the spec |

Post-design re-check: pass. The one deviation from the spec is recorded in research.md (D3: no environment-protection model exists in Gitea).

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── org-api.md
│   └── workflow-syntax.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
modules/setting/actions.go                 # EXTERNAL_SECRETS, EXTERNAL_SECRETS_CACHE_TTL, size limit
modules/egress/policies.go                 # NewSecretBackendPolicy()
modules/actions/jobparser/                 # parse/strip `external-secrets` job key
modelmigration/v1_27/v343.go (+ register)  # secret_backend, secret_backend_grant
models/secret/backend.go                   # SecretBackend, Grant models + finders
models/audit/action.go                     # new audit actions
services/secretbackend/
├── backend.go                             # Backend interface + registry (type model)
├── vault.go  aws.go                       # drivers
├── path.go                                # normalization + grant matching
├── policy.go                              # authorize(repo, env, trigger, path, key)
├── cache.go                               # in-memory, AES-sealed, single-flight
├── resolve.go                             # job-start resolution, lease/passthrough
├── lease.go                               # renew/release, restart sweep
├── health.go                              # periodic reachability check
└── *_test.go
services/actions/task.go                   # call resolver in buildRunnerTask; strip key from payload
services/actions/job_emitter / task stop   # release leases on terminal status
services/cron/tasks_actions.go             # health check + orphan lease sweep
routers/web/org/setting/secret_backends.go # owner-only UI
routers/api/v1/org/secret_backend.go       # org API
routers/api/v1/api.go, routers/web/web.go  # routes (reqOrgOwnership / org owner)
modules/structs/secret_backend.go          # API structs
templates/org/settings/secret_backends*.tmpl, navbar.tmpl
options/locale/locale_en-US.json
templates/swagger/v1_json.tmpl             # generated
tests/integration/                         # org API + task assembly tests
```

**Structure Decision**: Follow the existing layering (`models/` persistence, `services/` logic, `routers/` thin handlers). New logic lives in one new service package `services/secretbackend`; the only edits to the hot path are one call in `buildRunnerTask` and one hook where tasks end.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New service package with driver interface | Spec FR-002 requires adding backends without changing workflows | Hard-coding Vault would force a workflow-visible change for the next backend |
| Path-level grants table | FR-009 | Repo/env-only grants let any granted repo read all the connection can |
