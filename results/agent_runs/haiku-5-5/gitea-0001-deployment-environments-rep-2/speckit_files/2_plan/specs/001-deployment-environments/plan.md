# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` (not created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Add named deployment environments to a repository. A job that declares `environment:` receives
only that environment's secrets and variables, and only after its protection rules pass:
N distinct eligible reviewers approve (self-approval refused), a wait timer elapses, and the
branch or tag policy allows the ref. Every step of this is audited under `actions:environment`.

Technical approach (see [research.md](research.md)): reuse the existing Actions run, job and
attempt model and `StatusBlocked` for held jobs; add deployment and approval tables; extend
secret and variable storage with an `environment_id`; put the rule check in one service
function used by web, API and batch approval; gate in the job emitter before dispatch. 1.28
covers US1 to US6. 1.29 (external gate, break-glass, shared environments) is designed in the
same schema and implemented in the next release.

## Technical Context

**Language/Version**: Go (version from `go.mod`), TypeScript for web components, Vue and CSS
per `docs/guidelines-frontend.md`.

**Primary Dependencies**: Existing: chi router, XORM, `services/actions`, `models/secret`,
`models/audit`, go-swagger. No new Go module is expected; `make tidy` is not needed unless a
dependency is added.

**Storage**: Database through XORM. One migration in `modelmigration/` for the new tables and
the `environment_id` columns (version to be confirmed; `v29` is the latest directory).

**Testing**: `go test` unit tests next to code; integration tests in `tests/integration/`
(sub-2s each); e2e Playwright tests for the settings page and run approval (sub-4s each);
migration test via `make test-migration`. See `docs/testing.md`.

**Target Platform**: Gitea server on Linux, MySQL, PostgreSQL, SQLite, MSSQL.

**Project Type**: Web service (server-rendered web UI plus REST API).

**Performance Goals**: A held job starts within 1 minute of its timer (SC-007); an approve
action completes within 3 user actions (SC-003); a 10-run batch approval within 1 minute
(SC-004); a valid gate callback changes state within 10 seconds (SC-010).

**Constraints**:
- Secret values never leave the server after save (FR-003, FR-040).
- No step starts and no environment secret is delivered before rules pass (SC-001).
- Only the existing Actions write permission grants approval; no new permission level (FR-045).
- Audit entries cannot be edited or deleted through product or API (FR-039).
- Feature off by default in 1.28; off means fail, not run ungated (FR-043).

**Scale/Scope**: Per repository, tens of environments; pending deployments per environment in the
tens. Organisation-wide sharing is 1.29.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template. It has placeholder principles such
as `[PRINCIPLE_1_NAME]` and no ratified version. No gate can be evaluated against it, so no gate
fails on it. This is recorded here rather than treated as a pass.

In place of the constitution, the repository's governing rules apply and are checked below:

| Rule (source) | How this plan meets it |
| --- | --- |
| Read area guides before coding (`AGENTS.md`) | Backend, testing, development guides read; frontend and refactoring guides to be read before those tasks start. |
| Prior art before design (`AGENTS.md`) | Partly met. The cited upstream issue is a mismatch (see Open Items), and no upstream environments PR was found. The design follows the spec's GitHub-style model and reuses the existing Gitea Actions approval path. A PR search still needs a `gh`-equipped environment, which this run lacks. |
| Prefer unit tests where possible (`AGENTS.md`, `docs/testing.md`) | Rule evaluation is a pure function, tested without a database where practical. |
| Config options documented (`docs/development.md`) | `[actions] ENVIRONMENTS` added to `modules/setting/actions.go` and `custom/conf/app.example.ini`; cheat-sheet companion PR noted. |
| Migrations for persisted struct changes (`docs/development.md`) | One migration in `modelmigration/`, with migration tests. |
| API routes documented and structs registered (`docs/guidelines-backend.md`) | Structs in `modules/structs/`, options registered in `routers/api/v1/swagger/options.go`, `make generate-swagger`. |
| Package dependency direction `cmd → routers → services → models → modules` | New rule code in `services/actions`; models hold data only. |
| No theoretical edge-case code (`AGENTS.md`) | Each edge case in the spec maps to a required rule or is left out with a comment. |
| Write sizes and errors per guidelines | Applied at implementation. |

**Result**: No violation. Nothing to justify in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── spec.md
├── plan.md                  # this file
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── rest-api.md          # environments, approvals, deployments API
│   ├── gate-callback.md     # 1.29 external gate and callback
│   └── audit-events.md      # actions:environment events
├── checklists/
│   └── requirements.md
└── tasks.md                 # created by /speckit-tasks, not here
```

### Source code (repository root)

This is a Go server with a Vue/TypeScript frontend. The layout below uses the real
directories.

```text
models/
├── actions/
│   ├── environment.go            # NEW: ActionEnvironment, reviewers, rules
│   ├── deployment.go             # NEW: ActionDeployment, status constants
│   ├── deployment_approval.go    # NEW: ActionDeploymentApproval
│   ├── variable.go               # CHANGED: environment_id, scope overlay
│   └── *_test.go                 # NEW tests for rules as pure functions
├── secret/
│   └── secret.go                 # CHANGED: environment_id, GetSecretsOfTask overlay
└── audit/
    └── action.go                 # CHANGED: actions:environment:* definitions

modelmigration/
└── v30.go (or next version)      # NEW: tables and columns

modules/
├── setting/actions.go            # CHANGED: ENVIRONMENTS flag
├── structs/                      # NEW: environment, deployment, approve request structs
└── ...

services/
├── actions/
│   ├── environment.go            # NEW: CRUD, reviewer eligibility, quorum
│   ├── deployment.go             # NEW: gate evaluation (D5, D7, D8, D9)
│   ├── approve.go                # CHANGED: uses CheckDeploymentApproval; batch skip rules
│   ├── job_emitter.go            # CHANGED: hold or release environment jobs
│   └── *_test.go
├── cron/
│   └── tasks_*.go                # CHANGED: timer release task
└── audit/                        # CHANGED only if the event helper needs environment scope

routers/
├── api/v1/repo/
│   ├── environment.go            # NEW: environment and secret/variable routes
│   ├── deployment.go             # NEW: history, batch approve
│   └── actions_run.go            # CHANGED: approve/reject share the service check
├── api/v1/api.go                 # CHANGED: route registration
├── api/v1/swagger/options.go     # CHANGED: new structs
├── web/repo/actions/             # CHANGED: run page shows deployment and approvals
├── web/repo/setting/             # NEW: environments settings page (admin only)
└── web/web.go                    # CHANGED: /-/deployments/callback (1.29); settings routes

templates/repo/settings/environments/   # NEW: list, edit form
templates/repo/actions/                 # CHANGED: run page approval panel

web_src/js/                              # NEW only if the approval panel needs interactivity
web_src/css/                             # per docs/guidelines-frontend.md

options/locale/locale_en-US.json        # CHANGED: English strings only

custom/conf/app.example.ini             # CHANGED: [actions] ENVIRONMENTS

tests/integration/
└── actions_environment_test.go   # NEW: approval, timer, branch policy, re-run, fork

tests/e2e/
└── actions-environment.test.e2e.ts # NEW: settings page and run approval
```

**Structure Decision**: Extend the existing Actions packages in place. A new top-level package
is not needed: the feature is an Actions sub-feature, and the spec's entities map onto
`models/actions`, `models/secret`, `services/actions` and the existing routers. Rule evaluation
lives in `services/actions` so that web, API, batch and cron paths share it (D7).

## Phases

### Phase 0: Research — done
See [research.md](research.md). All NEEDS CLARIFICATION items resolved. Decisions D1 to D15.

### Phase 1: Design — done
- [data-model.md](data-model.md): tables, validation, state transitions, audit mapping.
- [contracts/rest-api.md](contracts/rest-api.md): API surface and error codes.
- [contracts/gate-callback.md](contracts/gate-callback.md): 1.29 outbound and inbound gate.
- [contracts/audit-events.md](contracts/audit-events.md): event IDs and messages.
- [quickstart.md](quickstart.md): end-to-end validation guide.

### Phase 2: Tasks — not in this step
`tasks.md` is generated by `/speckit-tasks`.

## Implementation sequence (input to tasks)

1. Setting `[actions] ENVIRONMENTS` and `app.example.ini` entry.
2. Migration: new tables and `environment_id` on secret and variable; migration test.
3. Models and pure rule functions with unit tests (quorum, self-approval, timer, branch
   policy, re-run skip).
4. Environment CRUD service and routes (admin only), with audit events.
5. Secrets and variables scoped to environment; overlay in `GetSecretsOfTask`; test that a job
   without environment gets neither set.
6. Job emitter hold and release; fork refusal; feature-off refusal.
7. Approve, reject and batch approve through one check; notifications to reviewers (FR-011).
8. Timer release task in `services/cron`.
9. Re-run rule (D8).
10. Deployment history API and run-page panel.
11. Branch-policy failure path (fails before any step).
12. Audit coverage check against FR-036 and the `actions:environment` filter.
13. 1.29: gate request, callback route, gate credential, break-glass, shared environments.

## Risks and open items

- **Tracking issue.** The spec cites go-gitea/gitea#19700 as the tracking issue. Checked: that
  issue is a closed high-availability request (duplicate of #13791), not this feature. The
  product owner must supply the correct tracking issue before the PR references it.
- **Feature freeze.** 22 January 2027 is about four weeks away. P1 and P2 scope (US1 to US6) is
  large for that window. The spec asks the team to confirm scope before planning; this plan
  does not cut scope. Suggested cut if needed: US5 batch approval and the history panel first.
- **Retention deletes audit rows.** Existing cron `DeleteOldEvents` can remove audit entries
  older than the retention age. This is an operator setting, not a product path. Needs
  sign-off from the security review (D11).
- **`pull_request_target` strictness.** D6 refuses environment jobs from fork PRs even under
  `pull_request_target`, which is stricter than the existing secret rule. Product should confirm.
- **Secret table uniqueness change.** Adding `environment_id` to the secret unique key touches
  an existing table. The migration must be tested on all supported databases.
- **Approval counting edge.** Reviewer eligibility can change while a run is pending (spec edge
  case). Evaluated at check time; revocation is audited (D3).
- **Unverified references.** Exact audit API route path and the latest migration number are to
  be confirmed in code before implementation (see quickstart.md step 4 and research.md).
- **Constitution placeholder.** No ratified constitution exists. Gate checks above use the
  repository rules instead.
