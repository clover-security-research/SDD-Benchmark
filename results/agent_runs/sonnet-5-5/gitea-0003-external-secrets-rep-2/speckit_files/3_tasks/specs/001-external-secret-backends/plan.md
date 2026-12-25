# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

## Summary

Org owners register secret-backend connections (HashiCorp Vault, AWS Secrets Manager) with a usage policy (repos/environments plus path-prefix grants). A job declares references in a new job-level `external-secrets:` mapping (alias → connection/path/key). When a runner picks the task, `buildRunnerTask` authorizes each reference against the policy in force, reads the value using an identity scoped to the acting org/repo/environment, and places it in the task's `Secrets` map under the alias, so `${{ secrets.ALIAS }}` works on unmodified runners. Values live only in memory (short-TTL cache, checked after authorization) and are never persisted. The whole feature is off by default behind an instance setting.

Scoped identity reuses Gitea's existing Actions OIDC token (`services/actions/oidc.go`): Vault JWT auth and AWS `AssumeRoleWithWebIdentity` receive repo/owner/run claims (plus a new `environment` claim), so the backend's policy and audit can tell reads apart. Egress uses the existing `modules/egress` policy. Audit uses `services/audit`. Fork/untrusted runs are denied using the existing `IsForkPullRequest` flag and trigger event.

## Technical Context

**Language/Version**: Go (version from `go.mod`); Vue/TypeScript and Go templates for the org settings UI

**Primary Dependencies**: existing Gitea modules (`modules/egress`, `modules/secret`, `services/audit`, `services/actions/oidc.go`, `modules/actions/jobparser`, `modules/cache`); Vault via plain HTTPS through the egress-checked client (no SDK); AWS via `aws-sdk-go-v2` (`secretsmanager`, `sts`, new dependency, needs `make tidy`)

**Storage**: Gitea DB (xorm) via a new migration in `modelmigration/`: tables `secret_backend`, `secret_backend_grant`, `secret_backend_lease`. No secret values stored. Credential encrypted with `modules/secret` (`SECRET_KEY`), as for `secret.Secret`

**Testing**: Go unit tests (path normalization, policy, cache, drivers against `httptest` fakes), fixtures-based model tests, integration tests under `tests/integration` (`actions_*_test.go` style) with a fake Vault server; one e2e is not planned (UI is simple forms; covered by integration)

**Target Platform**: Gitea server (Linux/macOS/Windows), SQLite/MySQL/PostgreSQL/MSSQL

**Project Type**: web-service (monolith Go backend + templates/Vue frontend)

**Performance Goals**: at most one backend read per cache lifetime per acting scope (SC-005); resolution adds no work to jobs with no references (SC-008)

**Constraints**: value size ≤ 64 KiB (`SecretDataMaxLength`); default cache 60 s (0 disables); fail closed on any error; no value in DB, logs, audit, summary or artifacts

**Scale/Scope**: tens of connections per org; a handful of references per job

Unknowns from the spec's Assumptions (environments, `pull_request_target`, scoped identity, size limit) are resolved in [research.md](research.md); no `NEEDS CLARIFICATION` remains.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template: it defines no principles, so there are no gates to evaluate (no violations). The binding rules are the repository's `AGENTS.md` and `docs/guidelines-backend.md`/`guidelines-frontend.md`/`testing.md`/`development.md`. Applied: Go 1.x modern idioms, error prefixes naming their function, fewest fast tests, only `locale_en-US.json` edited, `make fmt`/`lint-*`/`generate-swagger`/`tidy`, concise user docs, audit via existing framework. Post-design re-check: still no violations; the one heavyweight addition (AWS SDK) is justified in research R6.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md           # org API for connections and grants
│   ├── workflow-syntax.md    # job-level external-secrets reference
│   └── backend-driver.md     # internal driver interface
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v1_NN/               # new migration: three tables (next number after v87 in the current dev cycle)
models/secret/external.go           # SecretBackend, Grant, Lease models + queries (next to secret.go)
models/audit/action.go              # new actions: organization:secret_backend:{add,update,remove,credential,grant,...}, resolve/deny events
modules/setting/actions.go          # [actions] EXTERNAL_SECRETS_ENABLED, _CACHE_TTL, _MAX_VALUE_SIZE
modules/actions/jobparser/          # parse + validate `external-secrets:`; strip it from the runner payload
services/actions/extsecrets/        # new package
├── resolve.go                      # authorize → cache → driver; called from buildRunnerTask
├── policy.go                       # trust check, grant matching, path normalization
├── cache.go                        # in-memory, scope-keyed TTL cache; invalidation by connection
├── lease.go                        # lease registry, renewal, release at job end
├── driver.go                       # Driver interface + registry
├── vault.go                        # Vault JWT-auth / token / AppRole driver
├── awssm.go                        # AWS Secrets Manager driver
└── health.go                       # periodic health check (cron task)
services/actions/task.go            # call resolver in buildRunnerTask; fail job before steps
services/actions/oidc.go            # add `environment` claim
services/cron/tasks_actions.go      # register health check
routers/api/v1/org/secret_backend.go# REST API (org owners)
routers/api/v1/api.go               # routes under /orgs/{org}/actions/secret-backends
routers/web/shared/secretbackends/  # settings handlers (org Actions settings)
routers/web/web.go                  # org settings routes
templates/org/settings/actions/     # secret backends page (list, edit, grants)
templates/swagger/v1_json.tmpl      # via make generate-swagger
options/locale/locale_en-US.json    # strings
docs/ (user guide per docs conventions, concise)
tests/integration/actions_external_secrets_test.go
```

**Structure Decision**: Backend-centric change inside the existing Gitea monolith layout. Models live beside `models/secret`, business logic in a new `services/actions/extsecrets` package (keeps `services/actions` from growing and makes drivers unit-testable), handlers follow the existing org Actions settings and `routers/api/v1/org` patterns.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|--------------------------------------|
| `aws-sdk-go-v2` dependency | SigV4 signing and STS web-identity are required for AWS | Hand-rolled SigV4 is security-sensitive and more error-prone |
| `secret_backend_lease` table | Release/revoke at job end must work from any node and after restart | In-memory only would leak leases on restart/multi-node |
