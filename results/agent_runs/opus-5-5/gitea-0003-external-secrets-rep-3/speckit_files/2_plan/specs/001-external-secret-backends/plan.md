# Implementation Plan: External Secret Backends for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-11-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-external-secret-backends/spec.md`

## Summary

Organization owners connect HashiCorp Vault or AWS Secrets Manager under Org → Settings → Actions → Secret backends, or through `/api/v1/orgs/{org}/actions/secret-backends`. They grant repositories path prefixes on each connection. Workflows declare a job-level `external-secrets` map. When a runner picks the job:

- Gitea checks every reference against the grants, the fork rules and the path rules before contacting any backend.
- It mints a per-job OIDC token from the existing Actions OIDC provider, with the connection endpoint as audience, and exchanges it at the backend (Vault JWT login, or AWS `AssumeRoleWithWebIdentity`).
- It reads the values and injects them into the runner task's `Secrets` map, so they reach steps as `${{ secrets.NAME }}` and the runner masks them unchanged.

Values are never persisted. Gitea stores resolution records without values, short-lived keyed fingerprints (used to drop job outputs that contain a value), and, for Vault dynamic leases and passthrough, the per-job Vault token encrypted so it can be revoked. A notifier hook and a 30s sweeper revoke that token within 60 seconds of the job ending. Every backend call goes through a new strict egress policy that is empty by default. The feature is off unless `[actions.external_secrets] ENABLED = true`.

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`); TypeScript and Vue 3 for one job-view table; Go HTML templates for settings pages.

**Primary Dependencies**: existing chi, XORM, `golang-jwt/jwt/v5`, `modules/egress/policy`, `services/actions` OIDC signer, `services/audit`, and `jobparser` / `actionslib` expression interpreter. New: `github.com/aws/aws-sdk-go-v2` (`service/sts`, `service/secretsmanager`), unless the existing minio signer proves sufficient ([research.md](research.md) R6). Vault uses a small in-repo HTTP client.

**Storage**: four new tables (`action_secret_backend`, `action_secret_backend_grant`, `action_secret_backend_lease`, `action_secret_resolution`) plus the ephemeral `action_secret_backend_fingerprint`, all in `models/actions`. One migration goes in `modelmigration/v29` (number 370). The databases are SQLite, MySQL, PostgreSQL and MSSQL, so JSON goes in TEXT columns and there is no DB-specific SQL.

**Testing**: Go unit tests next to the code. Integration tests in `tests/integration` use an `httptest` fake Vault and the existing mock runner. There is one Playwright e2e test for the settings UI, a migration test, and an AWS client tested against `httptest` via SDK `BaseEndpoint`.

**Target Platform**: Gitea server (Linux, macOS, Windows), single or multi-node. Every new limit is per process, like `MAX_CONCURRENT_TASK_PICKS`. Persisted lease rows make revocation multi-node safe.

**Project Type**: Monolithic web application (Go backend, server-rendered templates, Vue islands).

**Performance Goals**: resolving 20 references adds ≤ 5s to job start against a normal backend (SC-007). References run concurrently per connection with one login per connection per job. Lease revocation happens ≤ 60s after the job ends (SC-004) via the notifier plus a 30s sweep.

**Constraints**:

- Values never reach the DB, logs, the API or audit (FR-018).
- No backend call happens before Gitea-side checks pass (FR-015).
- All egress goes through the allow list, checked at dial time (FR-007).
- No runner protocol change.
- No cross-job cache (spec decision).
- Per-call `REQUEST_TIMEOUT` is 10s and the per-job `RESOLVE_TIMEOUT` is 30s.

**Scale/Scope**: tens of connections per org, tens of grants per connection, ≤ ~20 references per job. Two backend types in 1.29.

No item is left as NEEDS CLARIFICATION. Every unknown is resolved in [research.md](research.md), with two flagged implementation-time checks: the runner `fetch_timeout` default and the minio signer.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template and has no ratified principles. The gates below come from the project rules that do bind this work: `AGENTS.md` and the `docs/` guidelines.

| Gate | Source | Pre-design | Post-design |
|---|---|---|---|
| Layering: `cmd → routers → services → models → modules` only | guidelines-backend | PASS | PASS: clients in `modules/secretbackend`, models in `models/actions`, orchestration in `services/actions` (R13) |
| Prior art checked in GitHub and GitLab | AGENTS.md | PASS | PASS: R1, R2 (GitLab `secrets:` / `id_tokens`, GitHub OIDC + vault-action) |
| API: structs in `modules/structs`, swagger registered, pagination + `X-Total-Count`, POST 201 / PATCH 200 / DELETE 204, optional edit fields | guidelines-backend | PASS | PASS: [contracts/rest-api.md](contracts/rest-api.md) |
| New config documented in `app.example.ini` plus a docs companion PR | development.md | PASS | PASS: [contracts/config.md](contracts/config.md) |
| Migration only when needed; XORM gotchas (explicit `WHERE`, MSSQL TEXT conditions, indexes declared on model) | development.md, guidelines-backend | PASS (new tables are unavoidable) | PASS: no TEXT column is used in conditions; lookups go by indexed int columns |
| go.mod change justified, `make tidy` | guidelines-backend | JUSTIFIED: see Complexity Tracking | Same |
| Templates render only; Go prepares data; no Vue + Fomantic mix; `tw-*` / `flex-*` | guidelines-frontend, AGENTS.md | PASS | PASS: settings use templates, the job view table extends the existing Vue component |
| Locale only in `locale_en-US.json` | AGENTS.md | PASS | PASS |
| No code for theoretical edge cases | AGENTS.md | PASS | PASS: no secret connection fields in 1.29, no custom CA, no cache, no Azure/GCP |
| Fewest, fastest tests; unit first; integration < 2s, e2e < 4s | AGENTS.md, testing.md | PASS | PASS: R14, [quickstart.md](quickstart.md) |
| Copyright year 2026 in new `.go` files; error prefixes name their function; sizes written as multiplications | AGENTS.md | Noted for implementation | Noted |

No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R14
├── data-model.md        # Phase 1: tables, grant matching, lease lifecycle
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── workflow-syntax.md   # external-secrets key, evaluation, messages, outputs
│   ├── rest-api.md          # /orgs/{org}/actions/secret-backends
│   ├── config.md            # [actions.external_secrets], cron tasks
│   ├── oidc-claims.md       # token claims, Vault/AWS exchange
│   └── ui-and-audit.md      # settings pages, job view table, audit actions
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks), not created here
```

### Source Code (repository root)

```text
modules/
├── setting/actions.go                       # + Actions.ExternalSecrets, load/validate [actions.external_secrets]
├── egress/policies.go                       # + NewExternalSecretsPolicy (Strict, allow list, local-needs-IP, proxy)
├── actions/jobparser/
│   ├── model.go                             # + RawEnvironment, RawExternalSecrets on Job (survive payload marshal)
│   ├── validate.go                          # + "external-secrets" in stepsJobKeys, static entry validation
│   └── external_secrets.go                  # NEW: parse entries, evaluate path/key/version/environment
├── secretbackend/                           # NEW
│   ├── backend.go                           # Backend interface, Outcome errors, HTTP client from egress policy
│   ├── path.go                              # path rules + segment prefix matching
│   ├── fingerprint.go                       # keyed HMAC fingerprints + output scan
│   ├── vault/vault.go                       # login, read (KV v1/v2/dynamic), renew, revoke-self, health
│   └── awssm/awssm.go                       # STS web identity, GetSecretValue, health
└── structs/action_secret_backend.go         # NEW: API types

models/
├── actions/
│   ├── secret_backend.go                    # NEW: ActionSecretBackend (+ CRUD, find by owner/name)
│   ├── secret_backend_grant.go              # NEW: ActionSecretBackendGrant
│   ├── secret_backend_lease.go              # NEW: ActionSecretBackendLease
│   ├── secret_backend_fingerprint.go        # NEW
│   └── secret_resolution.go                 # NEW: ActionSecretResolution
├── audit/action.go                          # + organization:secretbackend:*, repository:secretbackend:*
modelmigration/
├── migrations.go                            # + newMigration(370, …)
└── v29/v370.go                              # NEW: create the five tables

services/
├── actions/
│   ├── oidc.go                              # + environment, fork claims; reusable mint for an audience
│   ├── task.go                              # PickTask: resolve before returning task; fail/release paths
│   ├── secret_backend.go                    # NEW: connection + grant CRUD with audit, health check
│   ├── secret_backend_resolve.go            # NEW: permission check, per-connection exchange, records
│   └── secret_backend_leases.go             # NEW: renew/revoke sweeper, fingerprint cleanup, and a notifier
│                                            #      (WorkflowJobStatusUpdate) registered via notify.RegisterNotifier
├── cron/tasks_actions.go                    # + actions_secret_backend_leases (@every 30s), _health (@every 10m)
└── org/                                     # + delete connections/grants with the org

routers/
├── api/actions/runner/runner.go             # UpdateTask: drop outputs matching fingerprints
├── api/v1/api.go                            # + /orgs/{org}/actions/secret-backends group
├── api/v1/org/action_secret_backend.go      # NEW: handlers
├── api/v1/swagger/{action,options}.go       # + registrations
├── web/web.go                               # + org settings routes
├── web/org/setting/secret_backends.go        # NEW: settings handlers
└── web/repo/actions/view.go                 # + externalSecrets in job response

templates/org/settings/
├── navbar.tmpl                              # + Secret backends item
├── actions_secret_backends.tmpl             # NEW: list
├── actions_secret_backend_edit.tmpl         # NEW: create/edit + backend setup box + grants
└── actions_secret_backend_grant.tmpl        # NEW: grant form

web_src/js/components/ActionRunJobView.vue   # + external secrets table
options/locale/locale_en-US.json             # + strings
custom/conf/app.example.ini                  # + [actions.external_secrets], cron sections
templates/swagger/v1_json.tmpl               # regenerated

tests/
├── integration/actions_external_secrets_test.go   # NEW: fake Vault, mock runner, US1–US6 paths
├── integration/api_org_actions_secret_backends_test.go  # NEW: CRUD + owner-only
└── e2e/org-secret-backends.test.ts                # NEW: create connection + grant in UI
```

**Structure Decision**: Use Gitea's existing monolith layout. Every new file sits next to the code it extends: Actions models, the Actions service, org settings routes, org API routes. The only new package tree is `modules/secretbackend`, which holds backend protocol code with no model dependencies, so it can be unit tested in isolation and reused by later backends (Azure, GCP in 1.30).

## Key flows

1. **Pick** (`services/actions/task.go`):
   - `CreateTaskForRunner` claims the job, then `buildRunnerTask` → `resolveExternalSecrets(detachedCtx, task)`.
   - On failure: write log rows, run `StopTask(StatusFailure)` with notifications, revoke issued leases, and return no task.
   - On success: merge the values into `Secrets`.
   - If the runner request was cancelled: the existing release path runs, plus lease revocation.
2. **Job end**: the notifier (`WorkflowJobStatusUpdate`, done status) enqueues revocation. The sweeper (`@every 30s`) catches the rest, including zombie stops, retries, renewals and fingerprint cleanup.
3. **Outputs**: `UpdateTask` checks each output against the task's fingerprints before `InsertTaskOutputIfNotExist`.
4. **Management**: web and API handlers call the CRUD functions in `services/actions/secret_backend.go`, which validate, save, audit, and run a health check on create or endpoint change.

## Phase outputs

- Phase 0: [research.md](research.md). All unknowns resolved, with decisions R1–R14 and remaining risks listed.
- Phase 1: [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md).
- Agent context: the repository uses `AGENTS.md` as its agent context file. It holds project rules, not per-feature technology, and this feature adds no new language or framework, so it is not modified.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New Go dependency `aws-sdk-go-v2` (sts, secretsmanager) | FR-002 requires AWS Secrets Manager. Its requests need SigV4 signing, and STS needs response parsing. | Hand-rolled SigV4 is security-critical code to maintain. The existing minio signer may suffice and will be evaluated first (R6). |
| Persisting an encrypted per-job Vault token | Revoking dynamic leases and passthrough tokens within 60s must survive restarts and multi-node setups (FR-020, SC-004). | Memory-only tokens leak leases on restart. Per-lease revoke needs extra Vault privileges. |
| Ephemeral keyed fingerprints of values | FR-021 needs server-side detection of outputs that embed a value. Masking is runner-side, and whether the runner already handles this could not be verified offline. | Storing values violates FR-018. Exact-match checks miss embedded values. |
