# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Organizations connect HashiCorp Vault or AWS Secrets Manager once. A job declares the secrets it
needs in a new `external-secrets` job key (connection, path, key, optional version) and reads them
as `${{ secrets.NAME }}`. When a runner picks the job, Gitea checks the trigger, the connection's
usage policy and the repository's path grant on the final validated path, then authenticates to the
backend **as that job** with a Gitea-signed identity token, reads the current value, and delivers it
in the task's existing secrets map, where every runner already masks it. Nothing resolved is stored
or reused between jobs. Leased credentials and passthrough tokens are tracked per task by token
accessor and renewed or revoked by a cron task and a job-status notifier, using a stored management
credential that cannot read secrets. All backend traffic goes through the instance's egress policy
transport with redirects disabled.

The design decisions and their alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (backend); TypeScript, Vue 3 and Go HTML templates (frontend)

**Primary Dependencies**: chi, XORM, `gitea.dev/actionslib` (runner protocol, unchanged), `golang-jwt/jwt/v5` (existing Actions OIDC signer), `modules/egress` (outbound policy), `modules/secret` (encryption), `prometheus/client_golang`. New: `github.com/aws/aws-sdk-go-v2` core module, for its SigV4 signer only

**Storage**: The instance database (SQLite, MySQL, PostgreSQL, MSSQL) through XORM; four new tables via migration 370. No resolved value is persisted

**Testing**: `go test` unit tests next to the code with `httptest` TLS servers as fake backends; integration tests in `tests/integration`; `make test-migration`. No real Vault or AWS in CI

**Target Platform**: Gitea server on Linux, macOS, Windows; any existing Actions runner

**Project Type**: Web service with server-rendered UI and REST API (existing monolith)

**Performance Goals**: At most 5s added to job start for 20 references against a healthy backend (references of a job are resolved concurrently after one login); job fails within 60s when the backend is unreachable (default deadline 4s)

**Constraints**: Runner protocol and runner cannot change; resolution must not hold the task-pick semaphore; no secret material in the database, logs, audit records or API responses; every outbound call on the egress-checked transport, `https` only, no redirects; correct with several Gitea processes sharing one database

**Scale/Scope**: Tens of connections per organization, thousands of grants per instance, one resolution record per reference per job attempt. Two backend types, one settings area, seven API operations, one cron pair

No item remains marked NEEDS CLARIFICATION. Three third-party API details are marked VERIFY in
[research.md](research.md#open-items-carried-into-implementation), each with a fallback that keeps
the plan valid.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and
no gates. The repository's own binding rules (`AGENTS.md` and `docs/`) are used as the gates instead.

| Gate (source) | Before research | After design |
|---------------|-----------------|--------------|
| Dependency direction `routers → services → models → modules` (`docs/guidelines-backend.md`) | Pass | Pass — backend clients in `modules/secretbackend` take an `http.Client` and know nothing of models; orchestration that needs the OIDC signer stays in `services/actions`, avoiding a `services/secrets` ↔ `services/actions` cycle |
| Check prior art in GitHub and GitLab before designing (`AGENTS.md`) | Pass | Pass — research D1, D4 |
| No code for theoretical edge cases (`AGENTS.md`) | Pass | Pass — environments (D14) and a cross-job cache (D8) are deliberately not built |
| `go.mod` changes must be justified (`docs/guidelines-backend.md`) | Open | Pass with justification — one module, see Complexity Tracking |
| API follows v1 conventions: structs in `modules/structs`, swagger, pagination, method/status rules | Pass | Pass — [contracts/rest-api.md](contracts/rest-api.md) |
| New config documented in `app.example.ini`; persisted structs get a migration (`docs/development.md`) | Pass | Pass — D16 |
| Fewest, fastest tests; unit where logic is isolated (`AGENTS.md`, `docs/testing.md`) | Pass | Pass — parsing, path rules, grant matching and clients are unit-tested; two integration tests cover delivery and API |
| Only `locale_en-US.json` edited | Pass | Pass |

No unjustified violation. Gate result: **PASS**.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── workflow-syntax.md
│   ├── rest-api.md
│   └── settings.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/actions.go                    # EXTERNAL_SECRETS_ENABLED, EXTERNAL_SECRETS_RESOLVE_TIMEOUT
├── actions/jobparser/
│   ├── model.go                          # Job.RawExternalSecrets
│   ├── external_secrets.go               # parse + structural validation of the job key (new)
│   └── validate.go                       # accept "external-secrets" on jobs with steps
├── secretbackend/                        # new, no dependency on models
│   ├── backend.go                        # Backend interface, error categories, HTTP client factory (egress transport, no redirects, optional CA)
│   ├── path.go                           # path validation and grant matching
│   ├── vault.go                          # JWT login, KV v2 / generic read, AppRole login, renew/revoke by accessor, resultant ACL, health
│   └── aws.go                            # AssumeRoleWithWebIdentity, GetSecretValue (SigV4), reachability
├── structs/secret_backend.go             # API request/response types (new)
└── metrics/collector.go                  # new gauges

models/
├── secret/
│   ├── secret.go                         # trusted-trigger predicate extracted for reuse
│   ├── backend.go                        # action_secret_backend (new)
│   ├── backend_grant.go                  # action_secret_backend_grant (new)
│   ├── lease.go                          # action_secret_lease (new)
│   └── resolution.go                     # action_secret_resolution (new)
└── audit/action.go                       # organization:secretbackend:* actions

modelmigration/
├── migrations.go                         # register 370
└── v29/v370.go                           # create the four tables

services/
├── secrets/
│   ├── backend.go                        # create/edit/delete connections, replace policy, validation, audit (new)
│   └── backend_health.go                 # health check on save and for cron (new)
├── actions/
│   ├── task.go                           # release pick semaphore after claim; call resolution in buildRunnerTask; strip the job key from the runner payload
│   ├── oidc.go                           # mint a job identity token for a given audience without the id-token permission check
│   ├── external_secrets.go               # authorization order, concurrent resolution, failing the task, records (new)
│   ├── external_secret_leases.go         # track, renew, release; notifier on job status change (new)
│   └── cleanup.go                        # delete resolution records with their run
├── cron/tasks_actions.go                 # lease sweep (@every 30s), health check (@every 10m)
├── repository/                           # drop a repository's grants on transfer and delete
└── org/                                  # drop connections on organization delete

routers/
├── web/
│   ├── web.go                            # /org/{org}/settings/actions/secret-backends routes
│   ├── shared/secrets/backends.go        # settings handlers (new)
│   └── repo/actions/view.go              # external secret records in the job view response
└── api/v1/
    ├── api.go                            # /orgs/{org}/actions/secret-backends routes
    ├── org/action_secret_backend.go      # handlers with swagger comments (new)
    └── swagger/                          # register options and responses

services/forms/                           # connection and policy forms
templates/
├── org/settings/navbar.tmpl              # "Secret backends" entry
└── shared/secrets/backend_list.tmpl, backend_edit.tmpl   # new
web_src/js/components/ActionRunJobView.vue # "External secrets" list in the job view
options/locale/locale_en-US.json          # new strings
custom/conf/app.example.ini               # new options
templates/swagger/v1_json.tmpl            # regenerated

tests/integration/
├── actions_external_secrets_test.go      # runner fetch: delivered, refused, fork PR, rotation, failure before steps (new)
└── api_org_secret_backend_test.go        # CRUD, permissions, credential never returned, feature flag (new)
```

**Structure Decision**: The feature is added inside the existing monolith along its usual layers.
Pure, model-free logic (workflow key parsing, path rules, backend HTTP clients) goes in `modules/`.
The four tables sit beside the existing stored-secret model in `models/secret`. Connection
management lives in `services/secrets`, next to stored-secret management. Job-time resolution and
lease handling live in `services/actions`, because they need the task pipeline and the Actions OIDC
signer and `services/actions` already imports `services/secrets`. Web settings reuse the shared
organization Actions settings pattern in `routers/web/shared/secrets`; the API extends the
organization Actions routes.

## Design Overview

### Job start flow

```text
runner FetchTask
  └─ TryPickTask
       ├─ [inside pick semaphore] CreateTaskForRunner            (claim, unchanged)
       └─ [semaphore released]    buildRunnerTask
            ├─ GetSecretsOfTask                                   (stored secrets, unchanged)
            ├─ resolveExternalSecrets(ctx with deadline, task)    (new)
            │    1 feature enabled?            → feature_disabled
            │    2 trusted trigger?            → untrusted_trigger          no backend call
            │    3 parse, evaluate path once, validate            → invalid_reference / unresolvable_at_job_start
            │    4 connection by name in run.Repo.OwnerID, enabled ┐
            │    5 usage policy permits run.RepoID                 ┴→ connection_unavailable
            │    6 final path within grant     → path_not_granted
            │    7 per connection: mint job token → backend login → reads in parallel (deduplicated)
            │    8 no lease/passthrough: revoke the job's backend token now
            │      else: insert action_secret_lease row for this task
            │    9 write action_secret_resolution rows (+ audit event for refusals)
            ├─ all ok  → merge into Task.Secrets, strip "external-secrets" from payload, return task
            └─ any not ok → release what was issued, StopTask(failure), notify; runner receives no task
```

### Requirement coverage

| Requirements | Where satisfied |
|--------------|-----------------|
| FR-001 | Setting checked by web and API route middleware (404) and step 1 of resolution |
| FR-002 – FR-006 | `services/secrets/backend.go`, org-owner middleware on web and API, `SECRET_KEY` encryption, owner-scoped lookup |
| FR-007, FR-008 | `modules/secretbackend` client factory: egress transport, `https` only, no redirects, optional per-connection CA |
| FR-009 | `backend_health.go` + cron; only status, category and time stored |
| FR-010, FR-011, FR-013 | `repo_access` + grant rows, read at resolution time |
| FR-012 | Deferred, research D14 |
| FR-014 – FR-019 | `external-secrets` key, single server-side evaluation, `path.go`, ordered checks, task stopped as failed |
| FR-020 | Values exist only in the task payload sent to the runner; delivered through `Task.Secrets` |
| FR-021 | One deadline for the whole job's resolution |
| FR-022, FR-023 | Per-job login with a Gitea-signed token; Gitea's checks run first and the backend decides again |
| FR-024, FR-025 | No retention between jobs; per-job deduplication |
| FR-026, FR-026a | `action_secret_lease`, cron sweep and notifier; `version` passed through to the backend |
| FR-027 | Step 2, same predicate as stored secrets |
| FR-028 – FR-030 | Per-connection flag; token from the job's own login, scope verified against the grant, revoked by accessor, delivered as a secret |
| FR-031 – FR-034 | `action_secret_resolution`, audit actions, job view list, Prometheus gauges |

### Deviations from the spec's wording, decided here

| Topic | Decision | Reference |
|-------|----------|-----------|
| Retained-value lifetime (Key Entities, FR-024) | No value is retained across jobs, so the setting does not exist and reuse is always "no" | D8 |
| Reuse ratio and rotation-to-effect metrics (FR-034) | Structurally zero; documented, not exported | D8, D13 |
| Environment restrictions (FR-012) | Not built until Gitea can establish a job's environment | D14 |
| "Auth method with its credential" (FR-002) | The job's own identity authenticates reads; the stored credential is an optional Vault AppRole used only to renew and revoke. AWS connections store none | D4 |
| Passthrough for the cloud backend | Not offered: AWS session credentials cannot be revoked at job end | D10 |
| Key is optional for AWS | Plain-string secrets are common there | D5 |

### Risks

| Risk | Mitigation |
|------|------------|
| Resolution deadline versus the runner's fetch timeout | Default 4s, documented next to the option; a cancelled fetch releases the claim and anything issued |
| Internal Vault endpoint used for the passthrough scope check | Fails closed; fallback is no passthrough (US5-AS4 allows it) |
| AWS session-tag claim format unverified | Attribution by session name and `sub` does not depend on it |
| Operators must allow-list private backends in `[security] ALLOWED_HOST_LIST` | Stated in the example ini and surfaced as health status `blocked` |
| Backend misconfigured so that every repository maps to one policy | Outside Gitea's control; Gitea's own grant still applies, and quickstart shows a per-repository policy |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New `go.mod` dependency `github.com/aws/aws-sdk-go-v2` (core module) | AWS Secrets Manager requests must be SigV4-signed | Hand-written SigV4 is security-sensitive code with no benefit; minio-go's exported signers are fixed to S3 and STS; the full AWS service clients would bypass the egress-checked transport |
| Four new tables | Connection, grants, leases and resolution records have different lifetimes and writers | Folding leases or records into the audit table would mix high-volume per-job rows with configuration history and make release bookkeeping unreliable |
