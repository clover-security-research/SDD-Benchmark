# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Organization owners connect an external secret backend (Vault in 1.29; AWS, Azure and GCP deferred to 1.30) under the organization's Actions settings. A workflow job references values by connection, path and key. When a job is picked up by a runner, Gitea resolves those references through the connection's own identity, caches results for a 60-second instance-wide window, and hands the values to the runner as masked secrets, next to the existing stored secrets. Usage policies (all repositories, selected repositories, or selected environments) gate every resolution. Failed resolution fails the job before any step runs. Leases are obtained at resolution and released when the job ends. Passthrough issues a short-lived token instead of values. Every resolution and connection change is written to the audit log, and each job summary lists its references with cache outcome and no values.

Technical approach: a new connection and usage-policy model in `models/secret`, a provider abstraction with a Vault driver under `modules/secretbackend`, and resolution wired into `buildRunnerTask` in `services/actions/task.go` immediately after the existing `GetSecretsOfTask`. Credentials are encrypted with the existing `SECRET_KEY` helper. Backend calls go through an egress policy in the same style as migrations and webhooks. The feature is off by default behind an instance setting.

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27`, `toolchain go1.27.4`); TypeScript/Vue for any new frontend pieces

**Primary Dependencies**: Existing Gitea packages only: `xorm` via `models/db`, `modules/secret` (AES helpers), `modules/egress` and `modules/egress/policy`, `modules/cache` (StringCache), `services/cron`, `services/audit`, `modules/actions/jobparser`, `services/actions`. The Vault driver uses the Go standard library HTTP client through the egress policy, so no new module is expected. Final choice confirmed in `research.md` R-04.

**Storage**: Relational DB (existing xorm models). New tables: secret backend connections, and per-job resolution records (see `data-model.md`). Cache: `modules/cache` (memory or Redis, whichever the instance uses). No resolved value is ever persisted.

**Testing**: Go unit tests (`go test -run '^TestName$' ./modulepath/`) for policy evaluation, cache and provider logic. Integration tests in `tests/integration` against a fake Vault HTTP server, with the database matrix from `docs/testing.md`. One e2e test for the settings page using `GITEA_TEST_E2E_FLAGS`.

**Target Platform**: Linux server (Gitea instance, same as today) and the existing Gitea Actions runner, which receives values in the `Secrets` map of the task.

**Project Type**: Web application (Go backend with server-rendered templates and small TS/Vue islands) plus REST API.

**Performance Goals**: A job with up to 20 references resolves in one backend round-trip per distinct (connection, path) within the pick-up request, with a p95 added latency under 500 ms on a healthy Vault (measured in integration tests against the fake server, not a production SLA). Cache hits add no backend call (SC-007).

**Constraints**: Pick-up runs inside the runner's task request. Backend calls must not hold a DB transaction. Resolved values must never reach logs, audit metadata, the job summary or the DB (FR-011, FR-012, SC-006). Backend calls respect the instance egress policy (FR-033). Feature disabled by default (FR-007). Cache window fixed at 60 s by the instance admin (spec Assumptions). Secret values must not be stored in the cache key. Only the value is cached, under a key derived from connection ID, path and key.

**Scale/Scope**: Release 1.29 scope only: Vault driver, references, cache, leases, usage policies, passthrough, API, audit. Expected volume: tens of connections per instance, thousands of jobs per day. Cloud backends and version pinning are out of scope (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`), so it defines no ratified principles or gates. No gate can be evaluated against it. The following project rules from `AGENTS.md` and the `docs/` guides are applied as the working gates instead, and both checks below pass at the planning stage:

- Verify before claiming: every repo fact in this plan was checked with the file it cites (see `research.md`, Evidence column). Upstream prior art could not be confirmed (see `research.md` R-01).
- Simplicity: one new provider driver (Vault) in 1.29 behind a small interface. No new roles, no new runner protocol messages, no new dependency. Justified complexity is listed in Complexity Tracking.

Re-evaluated after Phase 1 design: PASS, same rationale. Phase 1 adds no new roles, no new dependency and no runner protocol change.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── rest-api.md      # Organization secret-backend API
│   ├── workflow-syntax.md  # Job-level external secret references
│   └── audit-events.md  # Audit actions and metadata
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
models/secret/
├── secret_backend.go          # NEW: connection model, usage policy, passthrough, status; encrypted credentials
├── secret_backend_list.go     # NEW: find/list helpers for org connections
├── secret_backend_resolution.go # NEW: per-job resolution records (no values)
└── secret.go                  # existing: EncryptSecret/DecryptSecret reused

modules/secretbackend/         # NEW: provider interface and drivers
├── backend.go                 # Provider interface: Resolve, Lease, Renew, Revoke, Health
├── vault/                     # Vault driver (KV v2 read, lease renew/revoke, token passthrough)
└── policy.go                  # Usage-policy evaluation (repo and environment), pure functions

modules/setting/
└── secret_backend.go          # NEW: [secret_backend] section: ENABLED, CACHE_TTL (fixed 60), EGRESS_MODE, ALLOWED_HOST_LIST

modules/egress/
└── policies.go                # EXTENDED: NewSecretBackendPolicy, same pattern as NewMigrationPolicy/NewWebhookPolicy

services/secretbackend/        # NEW: service layer
├── connection.go              # create/update/delete/disable; address validation; cache invalidation (FR-021)
├── resolve.go                 # resolve references for one task: policy, cache, provider, leases; returns map + summary
├── health.go                  # periodic reachability check
└── audit.go                   # thin wrappers calling services/audit.Record

services/actions/
├── task.go                    # EXTENDED: buildRunnerTask calls secretbackend resolve after GetSecretsOfTask; release leases on task finish
├── external_secrets.go        # NEW: parse job external-secrets refs, evaluate path expressions with job context
└── tasks_actions.go / services/cron/tasks_actions.go   # EXTENDED: register health-check task

models/audit/action.go         # EXTENDED: define(...) new secret_backend:* actions
models/actions/                # EXTENDED: job summary read model reads resolution records

modules/actions/jobparser/     # EXTENDED: accept new job-level key `external-secrets` in validate.go lists

routers/api/v1/org/
└── secret_backend.go          # NEW: REST handlers, owner-only
routers/api/v1/api.go          # EXTENDED: /orgs/{org}/actions/secret-backends routes
routers/web/org/
└── actions.go (or secret_backend.go)  # NEW: settings pages, owner-only
routers/web/web.go             # EXTENDED: org settings actions routes

templates/org/settings/        # NEW: secret backend list/form templates
web_src/js/                    # Only if the form needs client behavior; otherwise none

tests/
├── unit/ (Go *_test.go beside packages)   # policy, cache keying, provider parsing, redaction
└── integration/
    ├── secret_backend_test.go             # CRUD, owner-only, address validation, audit rows
    ├── actions_external_secret_test.go    # pick-up resolution, policy denial, cache hit/miss, fork PR refusal, lease release
    └── fixtures/vault_fake/               # fake Vault HTTP server for tests
tests/e2e/
└── org_secret_backend_test.go             # settings page happy path and non-owner refusal
```

**Structure Decision**: Extend the existing Gitea layout instead of adding new top-level packages. Models live in `models/secret` next to the existing Actions secrets. Business logic lives in `services/secretbackend`, which calls `models`, the egress policy and the audit service. The provider-specific code is isolated in `modules/secretbackend` so that cloud drivers can be added in 1.30 without touching resolution. Resolution is called from one place in the pick-up path (`buildRunnerTask`), so the runner protocol does not change.

## Key Decisions (summary; details in research.md)

- **Resolution point**: inside `buildRunnerTask`, after `GetSecretsOfTask`. It runs after the claim transaction commits. A resolution error marks the job failed and is reported to the runner as a failed task with no steps executed. It must not use `releaseTaskForRunnerCleanup`, which would requeue the job. The failure path is in `research.md` R-02.
- **Failure model**: any unresolved reference fails the job before any step runs (FR-014), whether the cause is a missing path, a disabled connection, a policy denial or a transient backend error. The spec forbids running with a partial value, and a requeue loop would hide the misconfiguration. Re-running the job is the retry.
- **Workflow syntax**: a new job-level key `external-secrets:` mapping `NAME: {connection, path, key}`. See `contracts/workflow-syntax.md`.
- **Cache**: `modules/cache` StringCache, key `secretbackend:<connection-id>:<path>:<key>` holding the value, TTL 60 s. Connection edits, disable, delete and policy changes delete keys for that connection ID. Values are not logged and not in keys.
- **Leases**: lease ID is kept in the per-job resolution record and released by `services/actions` when the task reaches a terminal state, including cancel and fail.
- **Passthrough**: for a job with passthrough, Gitea issues a Vault token for the connection and gives it to the job as one masked secret named `EXTERNAL_SECRET_TOKEN_<CONNECTION>`. It returns no resolved values for that connection.
- **Feature flag**: `[secret_backend] ENABLED = false` by default. When disabled, the API and pages are hidden and jobs with `external-secrets` fail before any step runs with a message that names the feature.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No violations. The constitution is unfilled, so there is nothing to violate. The following are new elements, each needed by the spec:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New `modules/secretbackend` provider interface | FR-002 and the 1.30 cloud backends need one resolution path | Vault-only code inside `services/actions` would have to be rewritten for each later backend |
| Per-job resolution table | FR-030 summary and FR-031 audit need to list references per job without values | Deriving the summary from the audit log would couple UI to audit retention (spec Assumptions) |
| Lease release hook on task completion | FR-023 requires release on success, failure and cancel | Leases expiring by TTL alone would leave credentials valid after the job ends |
