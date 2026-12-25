# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-actions-external-secrets` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-actions-external-secrets/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Organization owners connect HashiCorp Vault or AWS Secrets Manager once and grant repositories path prefixes on the connection. A job declares references in a new `external-secrets` key and reads them as `${{ secrets.NAME }}`. When a runner fetches the job, Gitea authorizes every reference against the grants, then reads the values from the backend under an identity specific to the job's repository and returns them in the task's secret map. Nothing read is stored. A job whose references cannot all be resolved fails before any step.

Per-repository identity comes from Gitea's existing Actions OIDC issuer for Vault (JWT login) and from `AssumeRole` with session tags for AWS. The connection credential only validates the connection, checks health and manages job token lifetimes; it never reads a secret. All backend calls pass the instance's egress policy and follow no redirects.

Three planning decisions narrow the first release and need the PRD author's review ([research.md](research.md) R12, R13, R9):

- **No value reuse between jobs.** Confirming a value is current costs the backend the same request as reading it, so the reuse FR-021 permits would save nothing. No reuse setting is added.
- **Passthrough is refused for both backends.** Neither can issue a token that is limited to Gitea's granted paths, revocable at job end and short-lived, which FR-026 requires and FR-027 makes a condition. User Story 6 delivers its refusal scenario only.
- **A fork pull request job that declares external secrets fails** instead of receiving empty values.

## Technical Context

**Language/Version**: Go 1.27 (backend); Go HTML templates with the existing Fomantic/Tailwind styles for the settings pages; no new TypeScript expected

**Primary Dependencies**: Existing: chi, XORM, `gitea.dev/actionslib` (expression evaluation, runner protocol), `golang-jwt`, `modules/egress`. New: `github.com/aws/aws-sdk-go-v2` with `credentials`, `service/sts`, `service/secretsmanager`. Vault is called with `net/http`.

**Storage**: The instance database through XORM; five new tables ([data-model.md](data-model.md)), one migration. Credentials encrypted with `SECRET_KEY` through `modules/secret`, as stored secrets are.

**Testing**: Go unit tests next to the code with `httptest` fakes for Vault, STS and Secrets Manager; integration tests in `tests/integration` using the existing mock runner; `make test-migration`

**Target Platform**: Gitea server on every supported OS and database (SQLite, MySQL, PostgreSQL, MSSQL); unmodified runners

**Project Type**: Web service (monolith with server-rendered UI and REST API)

**Performance Goals**: SC-009: under 5 seconds added to job start for 95% of jobs with up to 20 references. One login plus one read per distinct path, reads in parallel.

**Constraints**: Resolution runs inside the runner's task fetch, whose default timeout is 5s, so the job-wide deadline defaults to 4s. Values, backend tokens and session credentials exist in memory only. Leases must end within 5 minutes of the job ending without Gitea's help (SC-007). No runner or protocol change.

**Scale/Scope**: 2 backend types, 10 API routes, 3 settings pages, 1 workflow key, 2 cron tasks, 2 settings, 6 audit actions

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The repository's own rules in `AGENTS.md` and `docs/` were used as the gates instead.

| Gate | Source | Status |
|---|---|---|
| Dependencies flow `routers → services → models → modules` | `docs/guidelines-backend.md` | Pass: providers in `modules`, tables in `models`, orchestration in `services` |
| Prior art in GitHub and GitLab checked before designing | `AGENTS.md` | Pass: [research.md](research.md) "Prior art" |
| No code for theoretical cases | `AGENTS.md` | Pass: reuse cache, passthrough issuance and version pinning are not built |
| API follows the route, struct and swagger rules; new endpoints only where GitHub has none | `docs/guidelines-backend.md` | Pass: [contracts/rest-api.md](contracts/rest-api.md) |
| New `go.mod` entries are justified | `docs/guidelines-backend.md` | Pass: AWS SDK, justified in research R17; stated again in the PR description |
| New settings are added to `custom/conf/app.example.ini` with a companion docs PR | `docs/development.md` | Planned |
| Migration only for new persisted structs, with index declarations in the models | `docs/development.md`, `docs/guidelines-backend.md` | Pass: new tables only |
| Fewest, fastest tests; unit where logic is isolated; integration under 2s each | `AGENTS.md`, `docs/testing.md` | Pass: fakes on loopback, no external service |
| Only `locale_en-US.json` edited | `AGENTS.md` | Planned |

**Post-design re-check**: Pass. The design added no gate violation; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-actions-external-secrets/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── workflow-syntax.md
│   ├── rest-api.md
│   └── backend-requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── secretbackend/                     # new: backend clients, no database access
│   ├── backend.go                     # provider interface, identity, outcomes as errors
│   ├── httpclient.go                  # egress-policy client, no redirects, timeouts
│   ├── path.go                        # path validation and prefix matching
│   ├── vault.go                       # AppRole, JWT login, read, renew and revoke by accessor
│   └── aws.go                         # AssumeRole with tags, GetSecretValue
├── actions/jobparser/
│   ├── model.go                       # Job gains the external-secrets node
│   ├── validate.go                    # key allowed on step jobs; static checks
│   └── external_secrets.go            # new: parse references, evaluate paths
├── setting/actions.go                 # EXTERNAL_SECRETS_ENABLED, EXTERNAL_SECRETS_RESOLVE_TIMEOUT
└── structs/secret_backend.go          # new: API structs

models/
├── secret/
│   ├── secret.go                      # shared "secrets withheld" predicate; reused by stored secrets
│   ├── backend_connection.go          # new
│   ├── backend_grant.go               # new: grants, grant repositories, allowed-prefix query
│   ├── backend_lease.go               # new
│   └── backend_event.go               # new
└── audit/action.go                    # six new actions

modelmigration/
├── migrations.go                      # register 370
└── v29/v370.go                        # new: create the five tables

services/
├── secrets/
│   ├── backend.go                     # new: connection and grant management, save validation, audit
│   ├── backend_lease.go               # new: renew, revoke, job-status notifier
│   └── backend_check.go               # new: health check
├── actions/
│   ├── task.go                        # resolve after the claim, outside the pick limiter; drop the key from the runner payload
│   ├── external_secrets.go            # new: authorize, mint identity token, read, record events, summary, fail the job
│   ├── oidc.go                        # expose signing of an identity token for a job and audience
│   └── cleanup.go                     # delete events with their run
├── cron/tasks_actions.go              # renew_secret_backend_leases (1m), check_secret_backends (10m)
├── repository/delete.go, transfer.go  # drop grant rows of the repository
└── org/org.go                         # delete the organization's connections

routers/
├── api/v1/
│   ├── api.go                         # routes under /orgs/{org}/actions
│   ├── org/secret_backend.go          # new: handlers
│   └── swagger/                       # register options and responses
└── web/
    ├── web.go                         # routes under /org/{org}/settings/actions/secret-backends
    └── org/setting/secret_backends.go # new: handlers

templates/
├── org/settings/navbar.tmpl           # navigation entry
└── org/settings/secret_backends*.tmpl # new: list, edit, events

options/locale/locale_en-US.json       # strings
custom/conf/app.example.ini            # the two settings
templates/swagger/v1_json.tmpl         # regenerated

tests/integration/
├── actions_external_secrets_test.go   # new
└── api_actions_secret_backends_test.go # new
```

**Structure Decision**: The feature follows the existing layering of this repository. Backend clients are a standalone module so they can be tested against fakes without a database. Connections, grants, leases and events sit beside stored secrets in `models/secret`, and their management beside the stored-secret service in `services/secrets`. Resolution lives in `services/actions` because it needs the job's contexts and the OIDC signing key that package already owns; `services/actions` imports `services/secrets`, not the reverse.

## Design

### Resolution at job start

Entry point: `services/actions/task.go`, after `CreateTaskForRunner` has claimed the job and the base payload is built, once the task-pick limiter slot is released.

1. Parse the job's `external-secrets`. None declared: the existing path is unchanged (FR-033).
2. Gate, without any backend call: feature enabled; run not one that stored secrets are withheld from; caller chain passed secrets with `inherit`; no name collision.
3. Evaluate each path with the job's server-side contexts and validate it.
4. Authorize each reference: connection by name within the owner of the run's repository, then the path against the repository's allowed prefixes. Unknown, foreign and ungranted connections are one outcome.
5. If every reference passed: per connection, open a repository identity (Vault JWT login or AWS `AssumeRole`), read each distinct path once, in parallel, under the job-wide deadline, and extract keys.
6. If a read returned a lease: store the lease row, then continue. Otherwise revoke the Vault job token.
7. Record one event per reference and write the job summary.
8. Success: merge the values into the task's secret map and answer the runner. Failure: undo the claim, mark the job failed with no task, revoke anything issued, and return no task.

If the runner has gone away by the time the response is ready, the existing release path runs and additionally revokes what step 5 issued. The job is picked again later and resolved afresh.

### Authorization invariants

- The grant check runs on every resolution and before any backend call (FR-014). Nothing is cached between jobs.
- The repository used for identity and grants is always the run's repository, including for called workflows and `pull_request_target` runs (FR-018, US3 scenario 2).
- A connection is looked up only among those of the repository's owner, so another organization's connection cannot be told apart from a missing one (FR-016).
- The backend's own decision is applied on top: a backend refusal fails the job even when the grant covers the path (FR-015).

### Secrecy

- Values, Vault job tokens and AWS session credentials are local variables of the request. They are not logged, not put in errors, and not written to any table (FR-017).
- Errors from backends are mapped to outcomes at the provider boundary; response bodies are discarded there (FR-007).
- Events, summaries and audit entries are built from the reference and the outcome only.

### Lease lifetime

Described in [research.md](research.md) R11 and [data-model.md](data-model.md) (SecretBackendLease). The bound that satisfies SC-007 is enforced when a connection is saved: a Vault role whose tokens outlive 300 seconds without renewal is refused.

### Rollout

`[actions] EXTERNAL_SECRETS_ENABLED = false` by default. Routes and navigation are registered only when on; the job-start gate reports "feature disabled" when off.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-005 | `services/secrets/backend.go`, `backend_check.go`; [contracts/rest-api.md](contracts/rest-api.md) |
| FR-006, FR-007 | `modules/secretbackend/httpclient.go`; research R7 |
| FR-008 to FR-011 | `models/secret/backend_grant.go`, `modules/secretbackend/path.go`; research R8 |
| FR-012 to FR-018 | `modules/actions/jobparser/external_secrets.go`, `services/actions/external_secrets.go`; [contracts/workflow-syntax.md](contracts/workflow-syntax.md) |
| FR-019 | shared predicate in `models/secret/secret.go`; research R9 |
| FR-020 | no reuse between jobs; research R12 |
| FR-021 | not used (permitted, not required); research R12 |
| FR-022 to FR-024 | `services/secrets/backend_lease.go`; research R11 |
| FR-025 to FR-027 | refusal on enable for both types; research R13 |
| FR-028, FR-029 | `models/secret/backend_event.go`, job summary; research R14. The "reused" attribute of FR-028 has nothing to record. |
| FR-030, FR-031 | `models/audit/action.go`, API and pages offering the same operations |
| FR-032, FR-033 | `modules/setting/actions.go`; gate in step 2; stored-secret path untouched |

Spec edge cases: transfer and deletion (grant rows dropped, ownership re-checked at resolution); rename (lookup by current name only); slow backend (job-wide deadline); re-run (always resolved again); running job on rotation or grant removal (leases revoked, delivered values not recallable); address later pointing elsewhere (dial-time egress check, no redirects); multi-line and short values (same secret map, same runner masking); stored and external in one job (collision fails, otherwise independent).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
