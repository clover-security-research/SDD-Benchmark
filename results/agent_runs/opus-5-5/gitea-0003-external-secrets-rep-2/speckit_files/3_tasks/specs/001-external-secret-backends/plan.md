# Implementation Plan: External Secret Backends for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-11-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-external-secret-backends/spec.md`

## Summary

Org owners connect HashiCorp Vault or AWS Secrets Manager once, and define usage grants for repositories, refs, environments, paths, and keys. Workflows declare `external-secrets:` per job.

When a runner picks up a job, Gitea does the following before any step runs:

1. Expands each path.
2. Validates it.
3. Checks it against the calling repository's grants.
4. Logs in to the backend with a per-job OIDC token from the existing Actions issuer.
5. Reads the values fresh.
6. Hands them to the runner through the existing masked `secrets` channel.

Nothing is cached or stored. Vault sessions and leases are tracked per job, renewed by cron, and revoked as soon as the job ends. Fork pull requests never reach a backend. Passthrough is Vault-only, opt-in, and bounded by the token's explicit max TTL. Every attempt is recorded as an event, and every configuration change is audited.

## Technical Context

**Language/Version**: Go (version per `go.mod`) for the backend. Go HTML templates, Fomantic, and `tw-*` CSS for the UI. No new TypeScript is expected.

**Primary Dependencies**: The existing stack is chi, XORM, `modules/egress`, `modules/queue`, `services/cron`, `golang-jwt/jwt/v5` (Actions OIDC), and `modules/actions/jobparser`. One dependency is new: `github.com/aws/aws-sdk-go-v2` (`service/sts`, `service/secretsmanager`) (R5). Vault uses plain `net/http` (R4).

**Storage**: SQLite, MySQL, PostgreSQL, and MSSQL through XORM. There are four new tables and migration 370 in `modelmigration/v29` (see [data-model.md](data-model.md)).

**Testing**: `go test` unit tests next to the code. `tests/integration` covers the mock runner, a fake Vault/AWS on an `httptest` TLS server, and the API. `make test-migration` covers the migration. No e2e test is planned: the UI is plain forms, already covered by integration tests of the routes.

**Target Platform**: The Gitea server (Linux, macOS, Windows), single node or HA.

**Project Type**: A web service (monolith) with a server-rendered UI and REST API.

**Performance Goals**: Resolving up to 10 references adds at most 5s to job start (SC-006). There is one login per connection per job, and reads run concurrently. Revocation happens within 1 minute of job end (SC-005).

**Constraints**:

- `EXTERNAL_SECRETS_TIMEOUT` (default 4s) must stay below the runner fetch timeout (R2).
- No value may reach the DB, cache, logs, events, audit records, or API (FR-015, SC-008).
- The egress policy applies on every dial, and redirects are not followed (R9).
- In-flight backend requests are limited per connection (default 8 per process) (R12).

**Scale/Scope**: Dozens of connections per org, with few grants each. Events grow with job count and are pruned with runs.

There are no NEEDS CLARIFICATION items. All of them were decided in [research.md](research.md) (R1–R17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. Instead, the gates come from the project's binding instructions: `AGENTS.md` and the `docs/` guides it requires.

| Gate (source) | Status | How the design complies |
|---|---|---|
| Layering `cmd → routers → services → models → modules` (`guidelines-backend.md`) | PASS | Models live in `models/actions`. Backend clients, CRUD, sessions, and the notifier live in `services/externalsecret`, which never imports `services/actions`. Orchestration at job start is in `services/actions`. `jobparser` (modules) only parses. |
| Prior art checked in GitHub and GitLab (`AGENTS.md`) | PASS | R17. The syntax mirrors GitLab `secrets:`, and the identity mirrors the GitHub OIDC claims. |
| No code for theoretical edge cases (`AGENTS.md`) | PASS | There is no secret field (R16), no AWS passthrough (R8), no STS endpoint override, and no short syntax. CA bundles are kept because private CAs are common for self-hosted Vault. |
| Config options documented (`development.md`) | PASS | `app.example.ini`, plus a companion docs PR for the cheat sheet. |
| Migration only when needed (`development.md`) | PASS | New tables need migration 370. No existing table changes. |
| Tests: fewest and fastest, unit tests where logic is isolated (`testing.md`, `AGENTS.md`) | PASS | Path, grant, and parsing logic are unit-tested. One integration test file covers the job flow with table-driven scenarios. The fake backend responds immediately, and there are no sleeps. |
| Locale only in `locale_en-US.json` (`AGENTS.md`) | PASS | |
| Dependencies justified (`guidelines-backend.md`) | PASS | aws-sdk-go-v2 is justified in R5 and must be repeated in the PR description. Run `make tidy`. |
| Run `make generate-swagger` after API changes (`AGENTS.md`) | PASS | Planned as part of the API task. |
| Frontend conventions (`guidelines-frontend.md`) | PASS | Go templates and Fomantic forms, `tw-*`/`flex-*`, no Vue mixing (contracts/web-ui.md). |
| Security posture | PASS | Spec deviations 1–6 are honoured: job identity only, no cache, opt-in passthrough, post-expansion checks. Fork PRs are refused before any network call. Errors are categorized without bodies. |

**Post-design re-check (after Phase 1)**: PASS. The design added no new layer, package cycle, or unjustified dependency. Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md              # this file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/
│   ├── workflow-syntax.md
│   ├── rest-api.md
│   ├── web-ui.md
│   └── configuration-and-identity.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
modules/setting/actions.go                 # EXTERNAL_SECRETS, _TIMEOUT, _MAX_CONCURRENT_REQUESTS
custom/conf/app.example.ini                # documented options
modules/actions/jobparser/
├── model.go                               # Job.Environment, Job.ExternalSecrets; EvaluateExternalSecrets/EvaluateEnvironment via newJobEvaluator
└── validate.go                            # "external-secrets" in stepsJobKeys + structural validation
modules/structs/secret_backend.go          # API types
models/actions/
├── secret_backend.go                      # ActionSecretBackend (+ config JSON types)
├── secret_backend_grant.go                # ActionSecretBackendGrant + Matches()
├── external_secret_session.go             # ActionExternalSecretSession
└── external_secret_event.go               # ActionExternalSecretEvent
models/audit/action.go                     # organization:secret_backend:* actions
modelmigration/v29/v370.go (+ migrations.go entry, test)
services/externalsecret/                   # new package, no import of services/actions
├── backend.go                             # Backend interface, error categories, egress-bound HTTP client, per-connection limiter
├── vault.go / aws.go                      # login, read, renew, revoke, lookup-self, health
├── path.go                                # path/key/version normalization, path-pattern matching
├── connection.go / grant.go               # CRUD + validation + egress host check + audit
├── session.go                             # create, renew, revoke; queue worker
├── health.go                              # health checks
└── notifier.go                            # WorkflowJobStatusUpdate → revoke queue
services/actions/
├── oidc.go                                # environment/fork/job_id claims; CreateJobIdentityToken
├── external_secrets.go                    # resolve at job start: gates, evaluation, grants, backend calls, events, summary
├── task.go                                # resolve after claim outside pick limiter; fail task on resolution error; revoke on release
└── cleanup.go                             # delete events with runs
services/cron/tasks_actions.go             # revoke_external_secret_sessions, check_external_secret_backends
services/repository, services/org deletion # cascade connections, grants, events
services/forms/secret_backend_form.go
routers/api/v1/api.go, org/secret_backend.go, repo/action.go   # REST endpoints (contracts/rest-api.md)
routers/web/web.go, routers/web/org/setting/secret_backends.go, routers/web/repo/setting/secret_backends.go
templates/org/settings/{navbar.tmpl, secret_backends*.tmpl}, templates/repo/settings/secret_backends.tmpl
options/locale/locale_en-US.json
templates/swagger/v1-*.generated.json      # make generate-swagger
tests/integration/actions_external_secrets_test.go, api_org_secret_backend_test.go
```

**Structure Decision**: The feature uses the existing Gitea monolith layout. A new `services/externalsecret` package keeps the backend clients and the session lifecycle apart from the already large `services/actions`. `services/actions` only adds orchestration at job start, which is where task assignment already lives.

## Implementation notes for task generation

1. **Foundation**:
   - settings
   - models and migration
   - `jobparser` fields
   - OIDC claims
   - path and grant logic with unit tests
2. **US1 (P1)**: connection and grant CRUD (service, API, UI), egress validation, audit, health.
3. **US2 + US3 (P1)**: resolution in `services/actions/task.go` with Vault, then AWS. This covers the job summary, error categories, events, and the reusable-workflow `inherit` rule.
4. **US5 (P2)**: the fork and `pull_request_target` gates. These are part of step 3's gate order but get their own tests.
5. **US4 (P2)**: sessions, renew and revoke cron, the notifier and queue, and revocation on connection disable or delete.
6. **US6 (P3)**: passthrough (Vault) with the `lookup-self` TTL check and the UI warning.
7. **US7 (P3)**: events UI and API, plus the repo read-only page.
8. **Wrap-up**: cascade deletes, `app.example.ini`, swagger, locale, `make fmt`/`lint-*`.

**Points to verify during implementation**:

- That job summaries accept step index `-1` and sort it first (R10).
- That every job-done path reaches `WorkflowJobStatusUpdate`. The cron backstop covers any gaps (R7).
- The runner's default fetch timeout, used to confirm the 4s default (R2).

## Complexity Tracking

No violations. This section is intentionally empty.
