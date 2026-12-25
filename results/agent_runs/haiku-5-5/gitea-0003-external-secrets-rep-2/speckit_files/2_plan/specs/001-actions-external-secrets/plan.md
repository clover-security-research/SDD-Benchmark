# Implementation Plan: Actions External Secret Backends

**Branch**: `001-actions-external-secrets` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-actions-external-secrets/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Decisions taken without a human answer are recorded in [research.md](research.md) and marked **DECIDED** there.

## Summary

Organization owners connect HashiCorp Vault (AppRole) or AWS Secrets Manager (IAM role) once under the organization's Actions settings. Workflows reference a value with `secrets.ext(<connection>, <path>, <key>)`. When a runner picks up a job, Gitea checks the connection's usage policy and path rules, resolves each distinct reference (from a per-repository cache, or from the backend), and hands the values to the runner in the existing `Task.Secrets` map under opaque names. Nothing is written to Gitea's secret store. Vault dynamic credentials are kept alive by Gitea for the job's duration and released when it ends. Connection, policy and passthrough changes, and every resolution outcome, are recorded in the audit log without values.

Technical approach (see research.md): resolution runs inside `buildRunnerTask` before the runner receives the task; the `secrets.ext(...)` form is rewritten to an opaque secret name before the workflow is parsed, so the runner and the external expression parser are unchanged; all backend HTTP traffic goes through the existing egress policy; the cache is the existing `modules/cache` with encrypted values and a per-connection generation counter for immediate invalidation.

## Technical Context

**Language/Version**: Go (toolchain go1.27.4, `go 1.27` in `go.mod`); TypeScript, Vue 3 and CSS for the organization settings UI

**Primary Dependencies**: chi router and XORM (existing); `gitea.dev/actionslib` runner protocol and expression parser (existing, external module, not modified); `golang.org/x/sync/singleflight` (already a direct dependency); `github.com/aws/aws-sdk-go-v2` with its `service/secretsmanager` and `service/sts` packages (**new**, justified in research.md R4); Vault via `net/http` and its JSON API (no new dependency)

**Storage**: Relational database (SQLite, MySQL, PostgreSQL, MSSQL) for connections, repository grants, leases and per-job resolution outcomes; `modules/cache` for short-lived encrypted value cache entries; no value is persisted

**Testing**: `go test` unit tests next to each package (`make test-backend`); integration tests in `tests/integration/` with `httptest` fake Vault and AWS endpoints (`make test-integration`); e2e only for the organization settings form if a UI flow needs it (`GITEA_TEST_E2E_FLAGS=... make test-e2e`); Vitest for any new frontend module (`make test-frontend`)

**Target Platform**: Gitea server on Linux (and the other platforms Gitea already supports)

**Project Type**: Web service (REST API, server-rendered web UI, background cron tasks)

**Performance Goals**: SC-006: 95% of reference resolutions add at most 2 s to job start when the backend is reachable; cache hits make no backend call

**Constraints**: Feature disabled by default (FR-036); all backend calls go through the instance egress policy (FR-035); HTTPS only (spec assumption); cache TTL 0 to 300 s, default 60 s (FR-021); no value in logs, summary, audit events, or Gitea's secret store (FR-015, FR-016, FR-037, FR-038, SC-008); credentials encrypted at rest with `setting.SecretKey` and never returned by the API (FR-005)

**Scale/Scope**: Per instance: a handful of connections per organization, a few references per job, up to several hundred concurrent job starts; leases renewed by a single cron pass per interval

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders `[PRINCIPLE_1_NAME]` and so on), so it defines no gates. The gates below are taken from the repository's `AGENTS.md` and `docs/` guides instead. This is recorded as decision R12 in research.md.

| Gate (source) | Status | Notes |
|---|---|---|
| Layering: `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`) | PASS | Providers in `modules/secretbackend` depend only on `modules`; orchestration in `services/secrets`; persistence in `models/secret` |
| Transactions for multi-row changes via `db.WithTx` (`docs/guidelines-backend.md`) | PASS | Connection plus grants and audit write in one transaction |
| XORM rules: conditional `UPDATE`, no un-scoped `Update`, `SyncWithOptions` for migration (`docs/guidelines-backend.md`) | PASS | Migration 370 uses the rules; lease claim uses conditional update |
| API follows GitHub API conventions and swagger is generated (`docs/guidelines-backend.md`) | PASS with note | Endpoints are Gitea-specific (no GitHub equivalent); `make generate-swagger` is required |
| Dependencies: new `go.mod` entries justified and verified against upstream (`docs/guidelines-backend.md`) | JUSTIFIED | AWS SDK v2 is the only new module; justification in research.md R4; `make tidy` |
| Secrets never logged or persisted (spec FR-015, FR-016) | PASS by design | Values only in memory and the runner payload; tests assert absence in logs, audit and summary |
| No code for unrealistic edge cases (`AGENTS.md`) | PASS | Multi-instance caveat documented, not engineered around (research.md R6) |
| Test budget: sub-2 s integration, sub-4 s e2e (`AGENTS.md`) | PASS by design | Fake backends in `httptest`; no sleeps; deterministic clocks injected |
| Copyright year on new `.go` files is 2026 (`AGENTS.md`) | PASS | Applies to all new files |
| Feature flag default false (spec FR-036) | PASS by design | `[actions] EXTERNAL_SECRETS` defaults to false |

**Post-design re-check**: The data model, contracts and research decisions introduce no new violations. The checks above still hold. The new AWS SDK dependency is the only addition needing upstream verification.

**Result**: No unjustified violations. One spec deviation is recorded in Complexity Tracking (AWS passthrough), and four spec deviations are listed in research.md for review.

## Project Structure

### Documentation (this feature)

```text
specs/001-actions-external-secrets/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R1 to R14
├── data-model.md        # Phase 1 output: entities, tables, state
├── quickstart.md        # Phase 1 output: validation guide
├── contracts/
│   ├── rest-api.md      # Organization secret-backend REST resources
│   ├── workflow-and-config.md  # secrets.ext syntax, job failure messages, instance settings
│   └── audit-events.md  # Audit actions recorded for changes and resolutions
├── checklists/
│   └── requirements.md  # Existing
└── tasks.md             # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
models/
├── secret/
│   ├── backend.go                 # SecretBackend, grants, path rules, health, generation (new)
│   ├── backend_lease.go           # Lease rows with claim and release (new)
│   ├── backend_resolution.go      # Per-job reference outcomes, no values (new)
│   └── backend_test.go            # (new)
├── audit/action.go                # New audit actions for connections, policy, passthrough, resolution (edit)
modelmigration/
├── migrations.go                  # Register migration 370 (edit)
└── v29/external_secret_backends.go    # Create tables (new; v29 is the package of migration 369)

modules/
├── secretbackend/                 # Provider contract and HTTP clients; depends only on modules (new)
│   ├── provider.go                # Interface: Authenticate, ReadKV, Lease, Renew, Revoke, Health
│   ├── vault/                     # AppRole login, KV v2 read, lease renew/revoke, child token (new)
│   ├── awssm/                     # STS AssumeRole, GetSecretValue (new)
│   └── *_test.go
├── setting/actions.go             # EXTERNAL_SECRETS, EXTERNAL_SECRETS_CACHE_TTL (edit)
└── egress/policies.go             # NewExternalSecretBackendPolicy (edit; reuses NewSecurityPolicy)

services/
├── secrets/
│   ├── backend.go                 # Create, update, delete with validation and audit (new)
│   ├── backend_policy.go          # Usage policy and path-rule checks, canonical path (new)
│   ├── backend_resolve.go         # Resolution: policy, path, cache, singleflight, backend, leases (new)
│   ├── backend_cache.go           # Encrypted cache entries keyed by generation (new)
│   └── *_test.go
├── actions/
│   ├── task.go                    # buildRunnerTask: resolve external refs, fork PR gate, failure path (edit)
│   ├── cancel.go                  # Release leases on cancel (edit)
│   ├── task.go / clear_tasks.go   # Release leases on completion and cleanup (edit)
│   └── external_secret_rewrite.go # Rewrite secrets.ext(...) to opaque names before parse (new)
└── cron/tasks_actions.go          # Health check task (5 min) and lease renewal task (edit)

routers/
├── api/v1/org/action.go           # Secret-backend handlers (edit)
├── api/v1/api.go                  # Route group under /orgs/{org}/actions (edit, near line 988)
└── web/org/...                    # Organization Actions settings page (edit)

templates/org/settings/           # Settings page template (edit); follows guidelines-frontend.md
web_src/js/...                    # Form behaviour, only if the page needs it (edit)

tests/integration/
└── actions_external_secrets_test.go   # Fork PR, cross-repo, rotation, revocation, job summary (new)
```

**Structure Decision**: Follow the existing split. Persistence sits in `models/secret` next to the current Actions secret model, orchestration in `services/secrets` next to the current secrets service, and provider HTTP clients in a new `modules/secretbackend` package so the providers stay dependency-light, as `docs/guidelines-backend.md` asks for `modules`. Runner integration stays in `services/actions/task.go`, where secrets are already attached to the task. No new top-level package and no runner protocol change.

## Design Notes

These summarize the decisions behind the structure. Full reasoning and alternatives are in research.md.

1. **Resolution point**: inside `buildRunnerTask`, after the job is claimed and before the task is returned, so every reference is resolved before the first step (FR-014). A resolution failure releases the claim through the existing `releaseTaskForRunnerCleanup` path and fails the job with the reference named.
2. **Reference syntax**: `secrets.ext(...)` is rewritten to an opaque `secrets.<name>` before the workflow is parsed and stored, so neither the external expression parser nor the runner needs to know the form (R2). A spike must confirm this before the parser is used.
3. **Policy before cache**: the connection row (policy, path rules, generation) is read on every resolution, so policy and path checks always run before any cache lookup (FR-011).
4. **Cache**: entries are keyed by connection, connection generation, requesting repository, environment, canonical path and key, and hold encrypted values with a TTL of min(configured, 300 s). TTL 0 bypasses the cache entirely. Deleting a connection, changing policy or path rules, or observing a revocation bumps the generation, which makes every existing entry for that connection unreachable at once (FR-027, FR-028).
5. **Leases**: Vault dynamic credentials are stored in the lease table with the job ID. A cron pass renews leases that are close to expiry; a renewal failure cancels the job with a clear message. Release happens on task completion, cancellation, and cleanup of abandoned or zombie tasks.
6. **Passthrough**: Vault only in 1.29. Gitea issues a child token whose TTL is bounded by the job, and revokes it at job end (FR-031, FR-032). AWS passthrough is rejected at configuration time in 1.29 (see Complexity Tracking).
7. **Untrusted triggers**: fork pull requests are rejected before any backend call (FR-034, SC-005), using the same check `GetSecretsOfTask` already makes.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Deviation from FR-031 for AWS passthrough: AWS passthrough is rejected at save time in 1.29 | AWS STS session credentials have a minimum lifetime of 900 s and cannot be revoked by Gitea, so a token cannot be guaranteed to expire within a short job (FR-031, FR-033 and the revoke-at-end requirement in User Story 6) | Issuing AWS session credentials anyway would violate the "lifetime does not exceed the job" rule for short jobs. Flagged for the security review. |
| New module dependency `github.com/aws/aws-sdk-go-v2` | Signing AWS requests (SigV4) for STS and Secrets Manager by hand is error-prone and would be security-critical code | Hand-written SigV4 was rejected because it puts credential-signing logic in-house; the SDK is the upstream reference client. |
| Rewriting `secrets.ext(...)` before parsing | The external expression parser and the runner cannot be changed in this repository | Changing `gitea.dev/actionslib` requires an upstream release and is out of this repository's control |
