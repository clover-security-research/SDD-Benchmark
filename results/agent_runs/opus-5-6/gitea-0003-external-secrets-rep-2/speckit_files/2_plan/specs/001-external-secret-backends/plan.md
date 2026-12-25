# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

## Summary

Organization owners connect HashiCorp Vault or AWS Secrets Manager and grant repositories access to paths. Workflows reference secrets with `secrets.ext('<connection>', '<path>', '<key>')`. Gitea reads them at job start and stores no values.

Approach:

1. The workflow parser rewrites each reference to an ordinary secret name that encodes it, so storage, re-runs and existing runners keep working.
2. When a runner claims a job, Gitea checks trust and grants, logs in to the backend with a per-job identity, and reads each path once. This happens outside the runner's 5-second request, so a slow backend neither blocks other jobs nor causes requeue loops.
3. Values go to the runner in the existing `Task.Secrets` map, which runners already mask.
4. A cron task renews and releases leases by comparing them with the current state of jobs, grants and connections.

## Technical Context

**Language/Version**: Go 1.27; TypeScript and Vue 3 for the job page

**Primary Dependencies**: Existing only: XORM, chi, `gitea.dev/actionslib` v1.5.2, `golang-jwt/jwt/v5`, `golang.org/x/sync`. No new modules ([R3](research.md#r3-backend-clients))

**Storage**: Four new tables on SQLite, PostgreSQL, MySQL and MSSQL. Credentials and lease handles encrypted with `SECRET_KEY`. Resolved values only in process memory

**Testing**: Go unit tests, integration tests with an imitation TLS backend, one Playwright test

**Target Platform**: Every platform Gitea supports, including several instances sharing a database

**Project Type**: Web service with server-rendered pages

**Performance Goals**: First step at most 5 s later for 95% of jobs with up to 20 references; 99% of leases released within 1 minute; 200-job bursts within the request limit

**Constraints**: Runner `fetch_timeout` is 5 s by default; at most 30 s of retries per job; all outbound calls under the `[security]` egress policy; no runner changes

**Scale/Scope**: 12 API endpoints, 4 settings pages, 1 section on the run page, 2 cron tasks, 1 setting, 1 migration

No open clarifications. Decisions are recorded in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below come from `AGENTS.md` and the `docs/` guides, which are the project's binding rules.

| Gate | Before research | After design |
|---|---|---|
| Dependencies flow `routers → services → models → modules` | Pass | Pass. `services/externalsecrets` does not import `services/actions`, which passes in what it needs |
| No unjustified `go.mod` changes | Pass | Pass. None |
| Migration only when needed, tested | Pass | Pass. New tables only |
| API follows v1 rules: PATCH fields optional, paginated lists, Swagger | Pass | Pass |
| Prior art in GitHub and GitLab checked | Open | Pass. See [R14](research.md#r14-prior-art) |
| New setting in `app.example.ini` and the docs repository | Pass | Pass. Needs a companion PR |
| Only `locale_en-US.json` edited | Pass | Pass |
| Few, fast tests; unit tests where possible | Pass | Pass. Rules are pure functions in `modules/` |
| No code for theoretical cases | Pass | Pass. Accepted limits are listed in [R2](research.md#r2-where-resolution-runs) |

No gate fails.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── workflow-syntax.md
│   ├── rest-api.md
│   ├── job-identity.md
│   └── backend-client.md
├── checklists/requirements.md
└── tasks.md                    # created by /speckit-tasks
```

### Source Code (repository root)

```text
modules/
├── actions/jobparser/
│   ├── external_secrets.go         # new: rewrite, decode, collect, allowed positions
│   ├── aliases.go                  # call the rewrite in resolveYamlAliases
│   ├── model.go                    # keep `environment` in Job
│   ├── validate.go                 # reject references in other positions
│   └── workflow_call.go            # reject references in a caller's secrets map
├── externalsecrets/                # new: no database access
│   ├── backend.go                  # interface, errors, HTTP client, request limit, retry
│   ├── path.go                     # placeholders, path rules, matching
│   ├── vault.go
│   └── aws.go
├── util/awssigv4/                  # new: signing moved from services/migrations/codecommit.go
├── setting/actions.go              # EXTERNAL_SECRETS
└── structs/org_secret_backend.go   # new

models/
├── secret/external_{connection,grant,lease,event}.go   # new
└── audit/action.go                 # new organization actions
modelmigration/v29/v370.go          # new

services/
├── externalsecrets/                # new
│   ├── connection.go, grant.go     # validation, changes, audit
│   ├── resolve.go                  # choose grant, log in, read, record
│   ├── lease.go                    # renew and release
│   └── check.go                    # reachability
├── actions/
│   ├── external_secrets.go         # new: trust, contexts, pending tasks, failing a job
│   ├── external_secrets_identity.go # new: issuer, key, claims
│   ├── oidc.go                     # share claims and key loading, refuse reserved audiences
│   ├── task.go                     # hand jobs with references to the resolver
│   └── cleanup.go                  # delete events with the run
├── cron/tasks_actions.go           # sync_external_secret_leases, check_external_secret_backends
├── repository/{delete,transfer}.go # remove grants and events
├── org/org.go                      # remove connections and grants
└── forms/org.go

routers/
├── api/actions/{actions,oidc}.go   # identity discovery and keys
├── api/actions/runner/runner.go    # deliver pending tasks
├── api/v1/org/secret_backend.go    # new
├── api/v1/swagger/                 # register types
└── web/
    ├── org/setting/secret_backends.go   # new
    └── repo/actions/view.go        # reference list for writers

templates/org/settings/secret_backend_{list,edit,grant,activity}.tmpl   # new
templates/org/settings/navbar.tmpl
web_src/js/features/org-secret-backends.ts        # new: show fields for the chosen type
web_src/js/components/RepoActionView.vue          # reference list
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/integration/actions_external_secrets_test.go     # new
tests/integration/api_org_secret_backends_test.go      # new
tests/e2e/org-secret-backends.test.ts                  # new
```

**Structure Decision**: Follow the existing layers. Backend protocols and path rules go in `modules/externalsecrets`, where they can be tested without a database. Job-specific logic stays in `services/actions`, which calls `services/externalsecrets`, never the reverse.

## Design

### Job start

```text
FetchTask
 ├─ runner has a pending task? ── wait ≤3 s ──> deliver, or return no task and the old version
 └─ TryPickTask ── claim ── no references ──> as today
                     └─ references ──> release the pick slot, start the resolver, wait ≤3 s

resolver (30 s deadline)
 1. feature on?              no → fail: disabled
 2. run trusted?             no → fail: untrusted run
 3. secrets inherited by all callers, paths completed and valid?
 4. one grant per connection, all paths match?      any refusal → fail, no backend contacted
 5. per connection: log in → save lease row → read each path once
 6. no lease returned → revoke the session now
 7. all succeeded → build the task, hold it for the runner ≤60 s
    any failed    → revoke sessions, write the log, StopTask(failure), notify
```

Ordinary task assembly (`buildRunnerTask`) is unchanged. The resolver merges its values into `Task.Secrets` last.

Events are recorded for every reference, including refusals. Refusals and passthrough tokens also go to the audit log, with the user who triggered the run as actor.

### Trust boundaries

| Threat | Control |
|---|---|
| Fork code reads a secret | Trust check first, over the whole `workflow_run` chain, failing closed (R7) |
| Input steers the path elsewhere | Placeholder and path rules, then a match on the completed path (data model) |
| Workflow claims an environment | Ref pattern, current protection, and no pull request events (R6) |
| Job impersonates Gitea to the backend | Separate issuer and key, reserved audience (R5) |
| Owner session redirects credentials to another host | Credentials entered again on address change (R13) |
| Backend address reaches internal services | Egress policy on each connection, no redirects, HTTPS only (R4) |
| Values leak through Gitea | Memory only, no outputs, errors without response bodies |

### Setting

`[actions] EXTERNAL_SECRETS`, default `false`. The request limit, retry time and intervals are constants until someone needs to change them.

### Interface

- Settings pages: list, connection form, grant form, activity. Rendered by Go templates using `form-fetch-action`.
- The connection page shows the issuer and audience, and each grant its subject, ready to copy into backend policy.
- The passthrough field states that the job can read everything the role permits.
- The run page lists references with their outcomes below the job summaries, only for users who can write to Actions. A failed lease renewal shows there as a warning.

### Delivery order

Each step can be merged on its own. The setting stays off by default and is announced only at the end.

1. Reference parsing, path rules and backend clients.
2. Tables, connections, grants, API and settings pages (US1).
3. Identity, trust check, resolution and pending delivery with Vault, events and audit (US2 to US5).
4. Environment grants (US6).
5. Leases (US7). Until then, a read that returns a lease is refused, so none can leak.
6. Activity page and run page list (US8).
7. AWS Secrets Manager.
8. Passthrough (US9).
9. User documentation and the `app.example.ini` companion PR.

## Spec Interpretations

Choices made without a stakeholder. The first two affect security and should join the scheduled review.

| Topic | Choice | Where |
|---|---|---|
| FR-034, FR-047: withdrawing a Vault passthrough token after a restart needs the token | Stored encrypted until released | R12 |
| FR-029 and FR-050: errors name the path, but logs can be public | Log shows the path as written. Completed path only for writers and owners | R11 |
| US1: "a connection with a stored credential" | Credentials belong to grants, as FR-037 requires | R13 |
| FR-008: changing the type | Type and authentication method are fixed after creation | R13 |
| FR-018: "allowed branches or tags" | Patterns allowed, same syntax as branch protection | R6 |
| FR-022: where references work | Not in job `outputs`, which Gitea stores | R1 |
| FR-032: limit per connection | 10 per Gitea process, not per cluster | R10 |
| FR-044 to FR-046: passthrough | Job identity connections only | R12 |
| Passthrough request syntax | `secrets.ext_token(...)` | R12 |

## Risks

- **Custom HTTP clients**: checked against documentation only. Test once against real Vault and AWS before release.
- **Restart during resolution**: a job caught mid-resolution fails after the zombie timeout (10 minutes by default) and must be re-run.
- **Schedule**: feature freeze is 5 February 2027. If time runs short, steps 7 and 8 can move to 1.30 first: no pilot depends on AWS, and passthrough is P3. Dropping AWS changes FR-005 and needs product agreement.

## Complexity Tracking

No gate violations to justify.
