# Implementation Plan: External Secret Backends for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-external-secret-backends/spec.md`

## Summary

Organization owners connect HashiCorp Vault or AWS Secrets Manager once, and add usage grants: repositories, path patterns, environments, a protected-ref limit, and whether `pull_request_target` and passthrough are allowed. Workflows declare a Gitea-specific job key, `external-secrets`, that maps secret names to a connection, a path and a key.

When a runner picks up a job, Gitea:

1. evaluates and normalizes each path and checks it against the grants;
2. mints the job's existing Actions OIDC token on the server, with new `environment` and `job_id` claims;
3. exchanges that token at the backend for a credential scoped to the repository (Vault JWT login, or AWS `AssumeRoleWithWebIdentity`);
4. reads every value in parallel within a 3-second budget;
5. delivers the values only in that task's `Secrets` map, which the runner masks.

Values are never cached or persisted. Vault leases and passthrough tokens are children of a login token that is bounded by the job deadline. A 30-second sweep renews and revokes them, and it works after a restart because it stores only lease IDs.

Every outbound call goes through the instance egress policy, which checks each dial. Fork pull requests never contact a backend. All configuration changes and resolutions are audited. See [research.md](research.md) for each decision.

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`). The UI uses Go HTML templates with Fomantic and `tw-*` utilities. No Vue is needed.

**Primary Dependencies**:

- Existing code:
  - `services/actions` (task pickup, OIDC);
  - `modules/actions/jobparser` (workflow parsing and expressions);
  - `modules/egress` (network policy);
  - `services/audit` and `models/audit`;
  - `services/cron`;
  - `modules/glob`.
- New: AWS SDK for Go v2 (`aws`, `credentials`, `service/sts`, `service/secretsmanager`; research R8).
- Vault uses a small in-tree HTTP client, so the Vault SDK is not added (research R7).

**Storage**: Three new tables through XORM, in one migration under `modelmigration/v29/`. Values and backend tokens are never persisted; they live in process memory only. See [data-model.md](data-model.md).

**Testing**:

- Unit tests with `go test` and the `unittest` fixtures.
- Integration tests in `tests/integration` with `mockRunner` and an `httptest.NewTLSServer` fake Vault and fake STS/Secrets Manager.
- A migration test.
- No e2e test: the UI is standard settings forms that the integration tests cover.

**Target Platform**: The Gitea server on Linux, macOS and Windows, with SQLite, MySQL, PostgreSQL or MSSQL. Existing act_runner versions work unchanged, because values arrive through the existing `Secrets` map.

**Project Type**: A web service: one Go monolith with server-rendered UI and a REST API.

**Performance Goals**: Resolution adds ≤2s at job start under normal conditions (SC-007). The hard budget per job is 3s, which fits act_runner's default 5-second `fetch_timeout`.

**Constraints**:

- No values in the DB, logs, audit records or summaries (SC-008).
- Leases and tokens never outlive `ENDLESS_TASK_TIMEOUT` (FR-018).
- Every outbound dial is checked against the egress policy (FR-006).
- The feature is off by default (FR-001).

**Scale/Scope**: About a few hundred connections and grants per instance. Every job does its own reads, so backend load equals the number of jobs that use references; there is no cache (spec Decision 2). The lease sweep reads only rows in `active` state.

All earlier NEEDS CLARIFICATION items (reference syntax, resolution timeout, AWS and Vault client choice, lease survival across restarts, fork behavior) are resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it has no principles to check. The binding project rules are in `AGENTS.md` and the `docs/` guidelines, and those are used as the gates here.

| Gate (source) | Status | How the plan complies |
|---|---|---|
| Read the docs for each area touched (`AGENTS.md`) | PASS | Read `guidelines-backend.md`, `guidelines-frontend.md`, `testing.md` and `development.md`. Implementation must reread them for templates |
| Check prior art in GitHub and GitLab before designing | PASS | GitLab job `secrets:` with `id_tokens`; GitHub OIDC with vault-action and configure-aws-credentials (research "Prior art") |
| No code for theoretical edge cases; record the decisions made | PASS | Scope cuts in R17. Realistic edge cases only, each linked to a spec edge case |
| Dependency direction `cmd → routers → services → models → modules` | PASS | Models in `models/actions`. Logic in `services/actions/externalsecret`. Routers only call services. The egress factory is in `modules/egress` |
| `go.mod` changes justified and limited (`guidelines-backend.md`) | PASS, justified | The AWS SDK v2 subset is needed for SigV4 (R8); no Vault SDK (R7) |
| Avoid migrations unless needed (`development.md`) | PASS | New tables need one migration. Existing tables are unchanged |
| New config options go in `app.example.ini` and a docs cheat-sheet PR (`development.md`) | PASS | `EXTERNAL_SECRETS_ENABLED`, plus two cron tasks (contracts/audit-events.md) |
| API rules: structs in `modules/structs`, swagger, pagination, status codes (`guidelines-backend.md`) | PASS | contracts/rest-api.md |
| Templates: logic in Go, struct data, no `"root" $` (`guidelines-backend.md`, `guidelines-frontend.md`) | PASS | Planned in shared templates. `tw-*` and `flex-*` helpers |
| Locale: only `locale_en-US.json` | PASS | New keys go there only |
| Fewest, fastest tests; integration tests under 2s each (`testing.md`, `AGENTS.md`) | PASS | Unit tests for logic, two integration tests, fake backends on loopback, no sleeps |
| Error prefixes name their function; modern Go; sizes written as multiplications | PASS | Implementation rule, noted for tasks |
| User-facing docs (FR-025) | PASS | The docs repo PR covers setup, syntax, policy, passthrough, forks and rotation |

**Post-design re-check (after Phase 1)**: PASS. The design added no new layers, and only one dependency group, which is justified. Complexity Tracking has one entry for the in-memory token map.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R17
├── data-model.md        # Phase 1: tables, state transitions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── workflow-syntax.md
│   ├── rest-api.md
│   ├── backend-identity-and-calls.md
│   └── audit-events.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
modules/
├── setting/actions.go                      # EXTERNAL_SECRETS_ENABLED
├── egress/policies.go                      # NewSecretBackendPolicy()
├── actions/jobparser/
│   ├── model.go                            # Job.RawExternalSecrets, Job.RawEnvironment; EvaluateExternalSecrets()
│   └── validate.go                         # "external-secrets" in stepsJobKeys; field validation
└── structs/actions_secret_backend.go       # API structs

models/
├── actions/secret_backend.go               # ActionSecretBackend, ActionSecretBackendGrant, CRUD + find
├── actions/task_external_secret.go         # ActionTaskExternalSecret, lease state updates
├── audit/action.go                         # new actions (contracts/audit-events.md)
└── fixtures/                               # fixtures for unit tests

modelmigration/
├── migrations.go                           # newMigration(370, ...)
└── v29/v370.go (+ _test.go)                # create the 3 tables

services/
├── actions/
│   ├── oidc.go                             # environment and job_id claims; exported MintJobOIDCToken(ctx, job, audience)
│   ├── task.go                             # buildRunnerTask: merge resolved secrets; PickTask: fail job on resolution error, revoke on release
│   ├── cleanup.go                          # delete task_external_secret rows with runs
│   └── externalsecret/                     # new package
│       ├── service.go                      # connection and grant CRUD, validation, audit (shared by API and web)
│       ├── policy.go                       # NormalizePath, MatchGrant
│       ├── resolve.go                      # Resolve(ctx, task): fork, disabled and policy checks, parallel reads, 3s budget, summary
│       ├── backend.go                      # backend interface: Login/Read/Passthrough/Renew/Revoke/Health
│       ├── vault.go                        # Vault HTTP client
│       ├── aws.go                          # AWS STS and Secrets Manager via SDK v2 with the egress transport
│       ├── session.go                      # in-memory token map by task ID
│       ├── sweep.go                        # lease renew/revoke sweep; health sweep
│       └── *_test.go
├── cron/tasks_actions.go                   # register the 2 cron tasks when enabled
└── forms/                                  # SecretBackendForm, SecretBackendGrantForm

routers/
├── api/v1/api.go                           # /orgs/{org}/actions/secret-backends routes
├── api/v1/org/action.go                    # handlers
├── api/v1/swagger/                         # response and option registration
├── web/web.go                              # org settings routes
└── web/shared/actions/secret_backends.go   # web handlers

templates/
├── org/settings/actions.tmpl               # PageType "secret-backends"
├── org/settings/navbar.tmpl                # menu entry (only when enabled)
└── shared/actions/secret_backend_list.tmpl, secret_backend_edit.tmpl

options/locale/locale_en-US.json            # UI strings
custom/conf/app.example.ini                 # [actions] EXTERNAL_SECRETS_ENABLED

tests/integration/
├── actions_external_secrets_test.go        # end to end with mockRunner and fake Vault/AWS
└── api_org_secret_backends_test.go         # API permissions and validation
```

**Structure Decision**: This is the existing Gitea monolith layout. Domain logic goes in a new `services/actions/externalsecret` subpackage, so `services/actions` keeps only the hook points (task pickup, OIDC). Models sit next to the other Actions models. Web handlers go in `routers/web/shared/actions`, following runners, variables and scoped workflows, because the org settings pages already dispatch through `shared/*` templates.

## Implementation phases (input for /speckit-tasks)

1. **Foundation**: the setting, the egress policy factory, the models, the migration, the audit actions, and the jobparser key and environment.
2. **US1 Connections and grants (P1)**: the service CRUD and validation, the API, the web UI and the health check.
3. **US2, US3 and US6 Resolution (P1)**: OIDC claims, `NormalizePath` and `MatchGrant`, the Vault KV read, the `PickTask` and `buildRunnerTask` integration, job summaries, fork skip and `pull_request_target` denial, and audit.
4. **US4 and US5 Leases (P2)**: leased reads, renewing the token to the deadline, the session map, the sweep and the restart path.
5. **AWS Secrets Manager**: the SDK subset, STS and GetSecretValue.
6. **US7 Passthrough (P3)**: Vault child token and AWS STS credentials.
7. **US8, docs and polish**: remaining audit coverage, the docs PR, and `app.example.ini`.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| A process-local map of Vault tokens by task, which is new in-memory state | The token must be held so that `revoke-self` revokes leases and passthrough tokens without broad revoke capabilities, while SC-008 forbids storing credentials in the DB | Storing encrypted tokens in the DB breaks SC-008. Revoking only through `sys/leases/revoke` would require a broad role capability for every customer. The restart path falls back to lease IDs plus expiry at the job deadline |
| New AWS SDK dependency | SigV4 signing for Secrets Manager | Hand-written SigV4 is security-sensitive. The minio-go signer may only sign for S3 and STS (to be confirmed in implementation, research R8) |
