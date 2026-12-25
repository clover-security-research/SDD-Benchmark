# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` (directory name; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

**Note**: Filled in by `/speckit-plan`. Phase 0 output: [research.md](research.md). Phase 1 output: [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md).

## Summary

Organization owners connect Gitea Actions to HashiCorp Vault (AppRole) or AWS Secrets Manager (IAM role). A workflow references a value with `${{ secrets.ext('<connection>', '<path>', '<key>') }}`. When a runner claims a job, the server resolves every reference, checks policy and fork status before any backend call, and passes the values to the runner as masked secrets, just as stored secrets are passed today. Nothing is written to Gitea's stores. Values are cached in memory for a short TTL. Vault leases are renewed for the job's duration and released at its end. Passthrough (Vault only in 1.29) is opt-in per connection. Connection changes and every resolution are audited.

Technical approach (from research): the expression parser cannot parse `secrets.ext(...)` (verified against `gitea.dev/actionslib` v1.5.2), so the server rewrites each reference into a generated `secrets[...]` name before the payload reaches the runner. Resolution happens in `buildRunnerTask`, and failures fail the job rather than releasing the claim. Outbound calls go through an egress policy. The feature is off by default behind `[actions] EXTERNAL_SECRETS_ENABLED`.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`); TypeScript only where the existing front-end needs it; Go HTML templates for the management page.

**Primary Dependencies**: chi (routing), XORM (models), `gitea.dev/actionslib` v1.5.2 (expression parser, existing), `modules/egress` (outbound policy, existing), `modules/secret` (encryption with `setting.SecretKey`, existing), `services/cron` (existing), `github.com/hashicorp/golang-lru/v2/expirable` and `golang.org/x/sync/singleflight` (both existing). **New**: `github.com/aws/aws-sdk-go-v2` for STS and Secrets Manager (justification required in the PR; research Decision 4). Vault uses `net/http` directly.

**Storage**: Three new relational tables via migration 370 (data-model.md). No disk or database storage of resolved values (FR-023). Resolved values and passthrough tokens exist only in memory for the task being built. Lease references are stored encrypted.

**Testing**: `go test` for unit tests (`make test-backend`, single test `go test -run '^Name$' ./pkg/`). Integration tests in `tests/integration/` against SQLite with an `httptest` fake Vault and fake AWS endpoint (`make test-integration`). E2E for the management page (`GITEA_TEST_E2E_FLAGS='<file>' make test-e2e`). Migration tests (`make test-migration`). Frontend unit tests with Vitest only if TypeScript is added.

**Target Platform**: Linux servers running Gitea; supported databases SQLite, MySQL, PostgreSQL, MSSQL.

**Project Type**: Web service (Gitea) with an Actions runner protocol. Not a library or CLI.

**Performance Goals**: Per-job resolution adds one backend read per distinct reference per cache window, at most (SC-007). Disable takes effect for jobs starting 10 s or more later (SC-003). Rotation is visible within the 60 s TTL (SC-004). Health check every 5 minutes by default. Integration tests under 2 s, e2e under 4 s (AGENTS.md).

**Constraints**: No value in logs, summaries, audit, DB, or disk (SC-006). Auth material encrypted and never returned (FR-007). Fork runs get no external values, leases, or passthrough tokens regardless of trigger (FR-020). Every backend call passes the egress policy (FR-005). Owner-only management (FR-018). Feature off by default (FR-036). Ignore edge cases that cannot realistically occur, and comment why (AGENTS.md).

**Scale/Scope**: Organization-scoped connections; repository-level connections out of scope (spec Assumptions). Expected to be a small number of connections per organization. Volume estimates are assumptions and must be measured during implementation (audit volume, research Decision 9).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It defines no principles, sections, or gates, so no constitution gate can fail. The effective project standard is `AGENTS.md` and the guides under `docs/`. They were read and applied:

| Source | Requirement | How the plan meets it |
| :--- | :--- | :--- |
| `docs/guidelines-backend.md` | Dependency direction `cmd → routers → services → models → modules` | Clients live in `modules/`, resolution and cache in `services/`, persistence in `models/`, handlers in `routers/` |
| `docs/guidelines-backend.md` | Swagger for every route; request and response structs in `modules/structs/` | Covered in Project Structure; `make generate-swagger` after API changes |
| `docs/guidelines-backend.md` | Dependencies justified in the PR | AWS SDK justified in research Decision 4 |
| `docs/guidelines-frontend.md` | Simple pages use Go templates, complex ones use Vue | Management page is a simple form, so Go templates |
| `docs/development.md` | New config keys in `custom/conf/app.example.ini` and the cheat-sheet companion PR | Covered |
| `docs/development.md` | Migrations for new persisted structs | Migration 370 |
| `docs/testing.md` | Unit tests next to code; fast integration tests | Covered in Testing |
| `AGENTS.md` | No code for unrealistic edge cases | Reserved-name clash handled by validation, not by new logic (research Decision 10) |
| `AGENTS.md` | Verify before claiming | Parser behaviour probed; module source read; prior art checked (research) |
| `AGENTS.md` | Write sizes as `64 * 1024` | Applies to implementation |

**Result**: PASS (no gates defined; project standards satisfied in the plan).

**Post-design re-check**: PASS. The design still uses existing packages and patterns. The only new dependency is the AWS SDK, justified above. Two items require security review before enabling by default: cross-node cache purge timing and Vault AppRole versus OIDC (see Risks).

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── management-api.md    # REST API and web management page
│   ├── workflow-reference.md # Reference syntax, resolution order, error messages
│   └── audit-events.md      # Audit actions and fields
├── checklists/              # Existing
└── tasks.md                 # Produced by /speckit-tasks (not created here)
```

### Source Code (repository root)

Single Gitea codebase. Layers follow `docs/guidelines-backend.md`.

```text
models/actions/
├── secret_backend.go            # ActionSecretBackend, policy kinds, generation counter
├── secret_backend_repo.go       # ActionSecretBackendRepo (selected repos)
└── secret_backend_lease.go      # Lease rows, encrypted lease reference

modelmigration/
└── migrations.go                # newMigration(370, ...) creating the three tables

modules/secretbackend/           # Standalone clients, few dependencies
├── vault.go                     # AppRole login, KV v2 read, lease renew and revoke, token revoke
├── aws.go                       # STS AssumeRole, Secrets Manager GetSecretValue
└── reference.go                 # Parse and rewrite helpers for the secrets.ext(...) argument list

modules/egress/policy/ (or modules/egress/)
└── secret backend policy constructor, same pattern as NewWebhookPolicy

modules/setting/actions.go       # EXTERNAL_SECRETS_ENABLED, cache TTL, health interval
custom/conf/app.example.ini      # [actions] documentation for the new keys

services/secretbackend/          # Business logic
├── connection.go                # Create, update, delete, save-time validation, generation bump, cache purge
├── resolve.go                   # Policy check, fork check, cache with singleflight, backend read
├── lease.go                     # Lease issuance, renewal, release, sweep
├── passthrough.go               # Vault client token issuance and revocation
├── health.go                    # Periodic reachability check
└── cache.go                     # Process-local expirable LRU

services/actions/
├── task.go                      # buildRunnerTask: call resolution, rewrite payload, failure path that fails the job
├── external_secrets.go          # Rewrites secrets.ext(...) into secrets['<generated>'] for the job payload and caller secrets
├── reusable_workflow.go         # Caller `secrets:` mapping may contain references
└── cancel.go                    # Reused to cancel a job when a lease cannot be renewed

services/secrets/validation.go   # Confirm generated names cannot clash with stored names

services/cron/tasks_actions.go   # Health check, lease renewal, lease sweep (RegisterTaskFatal)

services/audit/                  # Recording helpers, using models/audit/action.go definitions
models/audit/action.go           # Organization secret backend actions and repository resolution actions

modules/structs/                 # Request and response structs for the management API
routers/api/v1/org/              # Handlers for /orgs/{org}/actions/secret-backends
routers/api/v1/api.go            # Route registration in the org Actions group
routers/api/v1/swagger/          # Response and option registration
routers/web/web.go               # Organization settings → Actions → Secret backends
routers/web/org/ (or shared/actions)  # Web handlers, owner-only
templates/org/settings/          # Go template for the management page

tests/integration/               # Fake Vault and AWS servers, end-to-end job start, fork checks
tests/e2e/                       # Management page smoke test
```

**Structure Decision**: The existing Gitea layout is used. Backend clients go in `modules/secretbackend` (standalone, few dependencies). Business logic goes in a new `services/secretbackend` package, which keeps Actions-specific rewriting in `services/actions` so the dependency direction is preserved. Persistence goes in `models/actions`, next to the existing secret and variable models. The management UI is a Go template, matching the existing organization secrets and variables pages.

## Complexity Tracking

> Constitution Check has no violations. The rows below record justified complexity.

| Violation | Why Needed | Simpler Alternative Rejected Because |
| :--- | :--- | :--- |
| Server-side rewrite of `secrets.ext(...)` into `secrets['<generated>']` | The parser has no method-call syntax (probe-verified), and the runner must not be changed for 1.29 | Extending `gitea.dev/actionslib` needs an upstream release and a matching runner, so the feature could not ship in 1.29 |
| Separate `services/secretbackend` package | Resolution, caching, leases, and health checks are too large for `services/actions` and need their own tests | Putting everything in `services/actions` mixes provider clients with job scheduling |
| Lease records in a table plus a cron renewal loop | Leases must survive restarts and be renewed while jobs run (FR-027) | A goroutine per job is lost on restart and cannot be bounded or audited |
| New AWS SDK dependency | SigV4 for STS and Secrets Manager is security-sensitive | Hand-written signing is more code to review with no benefit |

## Decisions made without human input

Spec Kit asked for clarifications and choices. No one was available, so these were decided here. Each is justified in research.md.

1. Reference handling by server-side rewrite, not parser extension (research Decision 1).
2. Resolution at claim time, with failures failing the job instead of releasing the claim (research Decision 2).
3. Process-local cache keyed by the connection generation, with policy checked on every resolution (research Decision 3).
4. Vault via HTTP with AppRole, as the spec mandates; AWS via the AWS SDK for Go v2 (research Decision 4).
5. Passthrough is Vault-only in 1.29, because AWS STS credentials cannot be revoked and have a 900 s minimum (research Decision 5).
6. Leases are stored encrypted and renewed by cron (research Decision 6).
7. Health checks run every 5 minutes through cron (research Decision 7).
8. Management is an organization settings page plus JSON API, behind an instance switch that is off by default (research Decision 8).
9. Resolution events are audited per distinct reference per job (research Decision 9).
10. Generated reference names are protected from clashing with stored secret names (research Decision 10).

## Risks and open items for security review

| Risk | Impact | Mitigation in plan |
| :--- | :--- | :--- |
| Cache purge is local to one node; other nodes keep values in memory until the TTL | Violates the literal "removed at save" wording of FR-024 on multi-node installs | Generation in the cache key and policy checked on every resolution, so no other node serves a changed or disabled connection. Flagged for security review |
| Running jobs keep values after a disable | Accepted limit per spec | Unchanged; documented in spec Assumptions |
| AppRole is weaker than OIDC/JWT for CI (HashiCorp recommends JWT) | Secret-id leakage risk | Spec fixes AppRole (FR-003). Keep material encrypted and write-only. OIDC is a future option |
| Passthrough gives access beyond path policy | By design (US7) | Off by default, Vault-only in 1.29, explicit acknowledgement (FR-031) |
| Audit volume | Large audit table | Measure during implementation; per-reference-per-job events only |
| Fork detection depends on existing `IsForkPullRequest` | A missed case would leak values | Check at the start of `buildRunnerTask`, with tests for `pull_request`, `pull_request_target`, and agit flows |
| Reusable-workflow caller `secrets:` with references | Resolution context is the caller's, not the callee's | Resolve with the caller's per-job context; covered by tests in tasks |

## Phase summary

- **Phase 0**: research.md written. All NEEDS CLARIFICATION items resolved (see Technical Context and research).
- **Phase 1**: data-model.md, contracts/ (three files), and quickstart.md written.
- **Gate re-check**: PASS (see Constitution Check).

## Next step

Run `/speckit-tasks` to produce `tasks.md` from this plan. Implementation is not started by this step.
