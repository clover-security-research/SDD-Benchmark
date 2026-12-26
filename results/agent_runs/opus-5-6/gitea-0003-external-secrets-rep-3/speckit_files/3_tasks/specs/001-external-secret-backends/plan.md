# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

## Summary

Organizations connect HashiCorp Vault or AWS Secrets Manager. Jobs reference secrets with `secrets.ext('<connection>', '<path>', '<key>')`. When a runner claims a job, Gitea checks trust and grants, obtains a short-lived identity for that job from the backend, reads the values, and hands them to the runner with the job.

Approach:

- **Any current runner works.** Gitea replaces each reference in the outgoing payload with a generated secret name and puts the value in the existing `Task.Secrets` map, which runners already mask line by line.
- **Nothing is cached.** Every attempt reads again. Only lease handles are kept, encrypted.
- **Resolution happens after the claim, outside the task-pick limiter and any transaction**, within the runner's 5 second fetch timeout. A temporary failure puts the job back in the queue for a bounded retry.
- **Trust is recorded when a run is created** and checked again at each attempt, so neither approval nor a re-run can raise it.
- **Lease cleanup is reconciled from task state** rather than hooked into each way a job can end.

Details and rejected alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (backend), TypeScript and Vue 3 (job page only), Go HTML templates (settings pages)

**Primary Dependencies**: Existing: chi, XORM, `gitea.dev/actionslib` 1.5.2, `golang-jwt/jwt/v5`, `modules/egress`. New: `aws-sdk-go-v2` with its `credentials`, `service/sts` and `service/secretsmanager` modules. Vault uses a small in-house HTTP client.

**Storage**: Existing database (SQLite, PostgreSQL, MySQL, MSSQL): five new tables, one new column on `action_run`, two on `action_run_job`. No file, cache or queue storage.

**Testing**: `go test` unit tests, `tests/integration` with `httptest` TLS servers standing in for Vault and AWS, Vitest for the job page, one Playwright test for settings, migration test

**Target Platform**: Gitea server on all supported platforms; any runner that works with this Gitea version

**Project Type**: Web service with server-rendered UI and REST API

**Performance Goals**: 95% of jobs with up to 10 references start at most 5 s later (SC-007); 99% of leases released within 1 minute of job end (SC-009)

**Constraints**: One resolution try must finish within the runner's fetch timeout (default 5 s); at most 30 s of retries per job; no value or passthrough token in the database, files, caches, queues or logs; no behavior change while the feature is off

**Scale/Scope**: 100 references per job, 64 KiB per value, 10 simultaneous requests per connection and process, several Gitea processes sharing one database

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no rules. The gates below come from `AGENTS.md` and the `docs/` guides, which bind this repository.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Dependencies flow `routers → services → models → modules` | Pass | Pass: see Source Code. `services/actions` imports `services/secretbackend`, never the reverse |
| Prior art in GitHub and GitLab checked | Pass | Pass: research R14 |
| Dependencies are justified | Pass | Pass: only the AWS SDK is added (R9) |
| Migrations only where needed, valid on all four databases | Pass | Pass: new tables and defaulted columns, no backfill |
| No read-then-write races | Pass | Pass: lease work is claimed by conditional `UPDATE`; policy is checked again before delivery |
| API follows v1 rules | Pass | Pass: [contracts/rest-api.md](contracts/rest-api.md) |
| Fewest, fastest tests; unit tests where logic is isolated | Pass | Pass: see Test Strategy |
| No code for theoretical edge cases | Pass | Pass: every guard traces to a requirement or a listed edge case |
| Only `locale_en-US.json` edited; docs change goes with ini change | Pass | Pass: companion documentation PR planned |

No violations, so Complexity Tracking is empty.

## Design

### Job start

```text
FetchTask
 ├─ claim a job                               (inside the task-pick limiter, as today)
 ├─ no reference in payload? ──────────────── deliver exactly as today
 └─ secretbackend.ResolveForTask              (outside the limiter, no transaction)
     1. feature enabled, reusable-workflow chain is all `secrets: inherit`
     2. trust: recorded value AND current write access
     3. parse references, expand paths, enforce limits
     4. policy: connection enabled, repository, path, environment, protected ref
        ── any refusal above ends here; the backend has not been contacted ──
     5. one identity per (connection, role); store its lease row; verify its scope
     6. one read per (connection, path); take the keys from it
     7. check policy and task status again
     8. deliver ─ or release leases and fail or requeue
```

| Result | Action |
|--------|--------|
| Resolved | Rewritten payload and values go into the response |
| Refused or permanent error | Detach the runner from the task (`runner_id = 0`), write the reason to the task log, mark all steps skipped so the page shows the message under "Set up job", stop the task as failed, emit dependent jobs. Detaching first keeps `UpdateTask` from deleting an ephemeral runner that never received a job |
| Temporary error, before the deadline | Release the claim, set `secrets_not_before`, and leave the runner's tasks version unchanged so it polls again |
| Temporary error, deadline passed | Fail as above |

A connection that just failed temporarily cools down for 15 s in that process. During this time its jobs are offered only when the runner has no other matching job, so an outage costs other jobs at most one short poll per window.

### Security invariants

Each of these gets a dedicated test.

1. Untrusted, refused or malformed references cause no backend request.
2. The expanded path that policy approved is byte for byte the path sent.
3. The stored credential never reads a secret. It only obtains a job identity.
4. A job identity whose backend permissions exceed the job's grants is revoked and the job fails.
5. The resolution issuer and signing key are never used for tokens that jobs can request.
6. Every connection to a backend goes through the egress policy at dial time. Redirects are refused.
7. AWS clients use only the connection's credentials, never the server's environment, profile or instance role.
8. Backend errors reach users only as a fixed set of categories. Details go to the server log without response bodies.
9. A lost lease row or a crash cannot leave a passthrough token alive for more than 5 minutes.

### Requirement coverage

| Requirements | Where | Research |
|--------------|-------|----------|
| FR-001–007 Connections | models, service, API, settings pages, health cron | R8, R9, R12 |
| FR-008–009 Network safety | `modules/secretbackend/httpclient.go` | R7 |
| FR-010–014 Policy | `services/secretbackend/policy.go` | R5 |
| FR-015–020 References | `modules/actions/jobparser/external_secret.go` | R1, R2 |
| FR-021–022 Trust | `services/actions/secrets_trust.go`, `action_run` column | R4 |
| FR-023–030 Resolution and identity | `services/secretbackend/resolve.go`, `identity.go` | R3, R6, R8, R9 |
| FR-031–034 Value protection | in-memory only, `Task.Secrets`, per-connection limiter | R1, R3 |
| FR-035–037 Leases | `services/secretbackend/lease.go` | R10 |
| FR-038–039 Passthrough | `secrets.ext_token()`, Vault child tokens | R11 |
| FR-040–043 Observability | audit actions, record table, job page, admin page | R12 |
| FR-044–045 Rollout | `[actions] EXTERNAL_SECRETS`, documentation PR | R13 |

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── workflow-syntax.md   # what workflow authors write and see
│   ├── rest-api.md          # endpoints, JSON shapes, web routes, configuration
│   └── backend-identity.md  # what backend administrators configure and trust
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
modules/
├── actions/jobparser/
│   ├── external_secret.go            # NEW find, validate, expand and rewrite references
│   ├── model.go                      # keep `environment` in the stored job
│   └── validate.go                   # reject references where the server evaluates
├── secretbackend/                    # NEW clients, no database access
│   ├── backend.go                    # interface, error categories
│   ├── httpclient.go                 # egress policy, custom CA, no redirects, size cap
│   ├── path.go                       # path validation, wildcard matching, coverage
│   ├── vault.go, vault_acl.go
│   └── aws.go
├── setting/actions.go                # EXTERNAL_SECRETS
└── structs/secret_backend.go         # NEW API types

models/
├── secretbackend/                    # NEW connection, grant, lease, record
├── actions/{run,run_job,task}.go     # new columns, deferral while picking, runner detach
└── audit/action.go                   # new organization actions

modelmigration/v29/v370.go            # NEW, registered as migration 370

services/
├── secretbackend/                    # NEW
│   ├── backend.go                    # connection and grant management, audit
│   ├── policy.go, identity.go, resolve.go
│   ├── lease.go                      # renew and release worker
│   └── health.go, record.go
├── actions/
│   ├── task.go                       # resolve between claim and delivery
│   ├── secrets_trust.go              # NEW
│   └── run.go                        # record trust on insert
├── cron/tasks_actions.go             # health check, record cleanup
├── repository/{transfer,delete}.go   # remove grants
└── org/org.go                        # remove connections

routers/
├── api/actions/{actions,external_oidc}.go   # resolution issuer discovery and keys
├── api/actions/runner/runner.go             # requeue handling, lease notices at log end
├── api/v1/org/secret_backend.go             # NEW, with api.go and swagger/ registration
├── web/org/setting/secret_backends.go       # NEW
├── web/admin/secret_backends.go             # NEW totals page
└── web/repo/actions/view.go                 # resolved references for writers

templates/org/settings/secret_backend*.tmpl, templates/admin/secret_backends.tmpl
web_src/js/components/RepoActionView.vue, web_src/js/modules/gitea-actions.ts
options/locale/locale_en-US.json, custom/conf/app.example.ini, templates/swagger/

tests/integration/actions_external_secret_test.go, api_org_secret_backend_test.go
tests/e2e/secret-backends.test.ts
```

**Structure Decision**: The existing layered layout. Backend clients live in `modules/secretbackend` because they need only settings and egress. Policy, identity and leases are business logic in `services/secretbackend`. Turning a result into a delivered, failed or requeued task stays in `services/actions`, which owns task state.

## Delivery Order

Nothing is reachable until the setting is on, so the work can land in reviewable steps. P1 stories ship together: the spec forbids releasing resolution without trust checks and per-job identity.

1. **Foundation**: setting, migration, models, path rules, egress client, `environment` retention, trust recording
2. **US1–US4 (P1)**: connections and grants (service and API), reference parsing, Vault identity and reads, job start flow, resolution records
3. **US5 (P2)**: environment rules
4. **US6 (P2)**: lease worker
5. **US7 (P2)**: settings pages, health check, records views, job page, admin totals
6. **AWS Secrets Manager**: same interface, after the Vault path is proven; required for the 1.29 release (FR-002)
7. **US8 (P3)**: passthrough
8. **Documentation PR and security review**

Any step that obtains a backend token must also release it. Step 2 therefore includes immediate token revocation, and dynamic secrets are refused until step 4 lands.

## Test Strategy

- **Unit**: reference parsing and rewriting, path rules and wildcard coverage, policy table, trust table, Vault ACL comparison, AWS session policy batching, error categories
- **Integration**: one fake Vault and one fake AWS server that count requests. Cover the acceptance scenarios, all untrusted trigger types with a zero-request assertion, every way a job can end, two workers competing for one lease, and permissions on each endpoint
- **Leak check**: after a run, search every table, the log storage and captured server logs for a marker value (SC-006)
- **Real backend**: [quickstart.md](quickstart.md) against a local Vault, since the fake cannot prove Vault's own policy behavior

## Risks

| Risk | Handling |
|------|----------|
| Vault's `resultant-acl` endpoint is documented as internal and may change | Fail closed when the response is missing or not understood. Test against each supported Vault version and OpenBao before release |
| The first poll that hits a failing backend holds one runner for up to about 4 s | Accepted. This is the remaining gap against SC-008, bounded by the cool-down and limited to one runner per process and window |
| A crash between login and storing the lease row loses the token | The identity token must expire within 1 hour. The window is one insert |
| Existing runs have no recorded trust value | Runs created before the feature was enabled are untrusted. Users start a new run; the message says so |
| AWS sessions cannot be revoked | They stay in Gitea's memory, last 15 minutes and are limited to the referenced secrets. Passthrough is unavailable for AWS |
| Decisions that depart from the PRD | Listed in the spec and awaiting confirmation from Product, Actions and Security |

## Complexity Tracking

No constitution violations to justify.
