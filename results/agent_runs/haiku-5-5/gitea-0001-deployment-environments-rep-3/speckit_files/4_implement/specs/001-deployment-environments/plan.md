# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add GitHub-style deployment environments to Gitea Actions. A job that declares `environment:` is gated by that environment's protection rules: named reviewers with a required count of N, an optional wait timer, branch and tag policy, and (1.29) an external gate. Environment secrets and variables reach the job only after those rules are satisfied, and only for non-fork runs. Every decision is written to the audit log under `actions:environment`.

Technical approach (from [research.md](research.md)): parse the job-level `environment` key in Gitea's own `modules/actions/jobparser`, since the external `gitea.dev/actionslib` model lacks it. Store the gate state per job in a new `deployment` table, separate from the run-wide `NeedApproval` used for fork pull requests. Release blocked jobs through the existing `ApproveRuns` path. Inject environment values in `GetSecretsOfTask` and `GetVariablesOfRun`, applied last. A 30 s periodic task moves deployments past their wait timers. Scope for this plan is 1.28 (FR-001 to FR-019) in full, with 1.29 (FR-020 to FR-028) designed but scheduled separately.

## Technical Context

**Language/Version**: Go (module `gitea.dev`, toolchain from `go.mod`); TypeScript and Vue 3 for the frontend; Go HTML templates.

**Primary Dependencies**: `xorm` (ORM), `chi` (routing), `gitea.dev/actionslib` v1.5.2 (workflow model, read-only here), the existing `modules/actions/jobparser`, `services/audit`, `services/actions`, `models/secret` encryption helpers.

**Storage**: Relational database (SQLite, MySQL, PostgreSQL, MSSQL via XORM). One new migration, `modelmigration/v29/v370.go`. No new external stores.

**Testing**: `go test` unit tests (`make test-backend`), integration tests (`make test-integration#Name`), migration tests (`make test-migration`), Playwright e2e (`make test-e2e` with `GITEA_TEST_E2E_FLAGS`), Vitest for frontend units (`pnpm exec vitest <path>`).

**Target Platform**: Linux server, the same platforms Gitea supports.

**Project Type**: Web application (Go backend with server-rendered templates and a Vue/TS frontend for interactive pages), plus Actions runner integration.

**Performance Goals**: Wait timer ends within 1 minute of T plus approval (SC-006). External gate decision takes effect within 10 seconds of receipt (SC-008). Batch approval of 10 deployments in one request (SC-004). Integration tests under 2 s, e2e under 4 s (AGENTS.md).

**Constraints**: Feature is off by default (FR-029). No environment value may reach a job that does not target that environment or before its rules pass (SC-001). Environment secret values are write-only (FR-002). Gate tokens never returned. Gate URL passes the outbound allow-list (FR-021, 1.29). No change to `go.mod` (no new dependency). Must work on all four supported databases.

**Scale/Scope**: Per-repository environments; expected tens of environments per repository and hundreds of deployments per environment. Pending deployments per environment are bounded by open runs.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles, so no constitution gate can be evaluated. The project's binding rules are `AGENTS.md` and the `docs/` guides. They are used as the gate:

| Rule (source) | Status |
| :--- | :--- |
| Verify before claiming (AGENTS.md) | Pass for the points checked. Open items are listed in research.md (issue #19700 content, external gate allow-list helper). |
| Read the guides for each area touched (`guidelines-backend.md`, `testing.md`, `development.md`) | Pass. Migration, XORM and transaction rules are reflected in data-model.md. |
| Check prior art before designing (AGENTS.md) | Partly. GitHub checked; GitLab and issue #19700 still to verify. Recorded in research.md section 11. |
| No new Go dependencies unless justified (guidelines-backend.md) | Pass. The plan avoids a `go.mod` change by parsing in-repo. |
| Migration for persisted-struct changes (development.md) | Pass. `v370` planned, with a migration test. |
| API changes need Swagger (guidelines-backend.md) | Planned: `make generate-swagger`. |
| Feature behind a setting, off by default (spec FR-029) | Pass. `ENVIRONMENTS_ENABLED` default `false`. |
| Audit for security-relevant events (spec FR-025) | Pass. Contract in contracts/audit-events.md. |
| Copyright header with current year for new `.go` files (AGENTS.md) | Planned: `2026`. |
| Locale edits only in `locale_en-US.json` (AGENTS.md) | Planned. |

**Result**: No violations. No gate failure.

## Post-design Constitution Check

Re-checked after the Phase 1 artifacts. The design adds five tables (environment, reviewer, environment secret, environment variable, deployment, decision; the 1.29 gate table is later). That is justified by FR-002, FR-005, FR-013 and the audit requirements, and is recorded in Complexity Tracking. No gate fails.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── api.md               # REST API, gate callback (1.29), errors
│   └── audit-events.md      # Audit actions under actions:environment
├── checklists/
│   └── requirements.md
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

Gitea's real layout, not the template placeholder:

```text
modules/
├── actions/jobparser/
│   ├── model.go                       # add Environment field on the job wrapper (scalar and mapping forms)
│   └── validate.go                    # reject `environment` on reusable-workflow callers
└── setting/
    └── actions.go                     # ENVIRONMENTS_ENABLED (default false)

models/
├── actions/
│   ├── deployment.go                  # Deployment, Decision, state constants, queries
│   ├── deployment_environment.go      # Environment, reviewers, protection rules, name rules
│   ├── deployment_environment_variable.go
│   └── variable.go                    # GetVariablesOfRun: apply environment values last
├── secret/
│   ├── secret.go                      # GetSecretsOfTask: apply environment secrets last
│   └── deployment_environment_secret.go
├── audit/
│   └── action.go                      # define actions:environment:* events
└── perm/access/                       # reuse repo permission checks for reviewer eligibility

modelmigration/
├── migrations.go                      # newMigration(370, ...)
└── v29/
    ├── v370.go                        # create the new tables and indexes
    └── v370_test.go

services/actions/
├── deployment.go                      # create on job emit, state transitions, eligibility, approve/reject
├── deployment_policy.go               # branch and tag match, fork refusal
├── deployment_timer.go                # periodic scan for elapsed wait timers
├── approve.go                         # release environment-blocked jobs via the existing path
├── job_emitter.go                     # create deployment for jobs with environment; block until approved
├── rerun.go                           # re-run reuses an approved deployment (FR-019)
├── cancel.go                          # cancelled waiting deployment is recorded
└── notifier_helper.go                 # notify reviewers when a deployment starts waiting

services/actions/*_test.go, models/actions/*_test.go, services/audit/*_test.go

routers/api/v1/repo/
├── environment.go                     # environments, secrets, variables
└── deployment.go                      # history, approve, reject, batch decision

routers/web/repo/
├── setting/environments.go            # environment settings page (repo admin)
└── actions/environment.go             # environment page with batch approval, run-page approve

routers/web/web.go                     # routes for the above
templates/repo/settings/environment*.tmpl
templates/repo/actions/                # run-page approval banner, environment page

web_src/js/features/                   # batch selection and approve action (Vue where interactive)
web_src/js/components/                 # environment page components, as needed

options/locale/locale_en-US.json       # new strings only (other locales synced automatically)

tests/integration/actions_environment_test.go  # approval, timer, branch policy, re-run, fork (sub-2s each)
tests/e2e/actions_environment.test.e2e.ts      # settings page, run-page approve, batch approval
```

**Structure Decision**: Extend the existing Actions packages (`models/actions`, `services/actions`, `routers/*/repo`) rather than adding a new top-level package. The environment is part of the Actions domain, and reusing `approve.go`, `job_emitter.go`, the secret and variable loaders, and the audit service avoids duplicate logic. 1.29 items (external gate, break-glass, org environments) get their own files in the same packages and are scheduled after 1.28.

## Implementation Phases

1. **Parsing and flag**: jobparser field, validation, `ENVIRONMENTS_ENABLED`. Fails jobs with `environment` while the flag is off (FR-007).
2. **Data and migration**: models and `v370`, with migration test.
3. **Gate engine**: deployment creation in the emitter, approval and rejection rules (FR-011 to FR-014), release through `ApproveRuns`, branch policy and fork refusal (FR-018), wait timer scan (FR-017).
4. **Injection**: environment secrets and variables in `GetSecretsOfTask` and `GetVariablesOfRun`, gated on approved state and non-fork (FR-005, FR-006, SC-001).
5. **Re-run and cancel**: FR-019 rule, cancel recording (spec User Story 4).
6. **Audit**: action registration and recording at each transition (FR-025, SC-010).
7. **API and UI**: routes, Swagger, settings page, run-page approval, batch approval (FR-016).
8. **Tests and docs**: unit tests on the eligibility and state logic, integration tests per user story, e2e for the two UI flows, a concise user-facing docs page.
9. **1.29 (separate plan)**: external gate, break-glass, org environments, history view details.

## Decisions Recorded

Decisions taken without a human answer (the skill asks for them to be recorded here):

- Parse `environment` in Gitea's jobparser, not by bumping `gitea.dev/actionslib` (research 1).
- Separate deployment table; run-level `NeedApproval` is left untouched (research 2).
- Separate environment secret and variable tables (research 3).
- Environment values are never injected into fork pull request runs, including `pull_request_target`, applying FR-006 literally. **Flagged for the security review**, since existing repo-secret behaviour allows `pull_request_target`.
- Gate tokens are encrypted, not hashed (research 4). **Flagged for the security review**.
- Wait timer is served by a 30 s periodic scan (research 5).
- Branch patterns match the short name (research 6).
- `environment` on reusable-workflow callers is rejected at parse time (research 1). Not in the spec; a human may revisit.
- **Task generation (`/speckit-tasks`)**: Tests are included as tasks because the plan's Testing section and Phase 8 require them, not because the spec asks for TDD. Tasks cover 1.28 only (User Stories 1–7, FR-001 to FR-019). User Stories 8–10 and their 1.29 requirements are left for the separate 1.29 plan. The REST API (FR-027) is in 1.28 as this plan specifies, although FR-029 lists FR-027 under 1.29. Flagged for review. MVP is User Story 1, and the first usable release also needs US2 and US3. Full decisions are in `tasks.md` Notes.
- **Deployment key (implementation)**: a deployment is keyed by (`run_id`, `attempt_job_id`), not `run_job_id`, because a re-run creates a new job row per attempt. `data-model.md` is updated to match.
- **Release path (implementation)**: a waiting deployment is released in the job resolver (`checkJobEnvironment`), not in `ApproveRuns`. The resolver is the one place that starts jobs, so every path (timer, approval, re-run) goes through the same check.
- **Environment variables (implementation)**: merged per task in `buildRunnerTask`, not in `GetVariablesOfRun`, which is run-scoped and would reach every job and `if:` evaluation.
- **Background audit actor (implementation)**: timer and cancel events record the Actions user, since no doer exists.
- **Reviewer notification (implementation)**: reviewers get one email per deployment through the mailer, with the run link, sent when it starts waiting. Trigger actors are not emailed. Gitea's inbox notifications are issue-centric, so there is no inbox entry in 1.28. Reviewer email does not check the recipient's Actions notification preference, since a review request is always wanted.
- **Environment jobs enter as blocked (implementation)**: a job that declares an environment is inserted as blocked, not waiting, and the insert requests an emit. Otherwise a run with a single such job never reaches the gate, and a runner could claim it first.
- **`secret:update` audit action (implementation)**: added beside `secret:add` so an overwrite is recorded distinctly (T044).
- **User docs location (implementation)**: `docs/actions-deployment-environments.md`, since the repo has no user docs for Actions. A human may move it.

## Open Items to Verify Before Implementation

- Content of issue #19700 and any prior PRs (AGENTS.md prior-art rule). The search returned mirrors only.
- GitLab environment behaviour, for prior art.
- The outbound allow-list helper and its setting name used by webhooks (for 1.29, FR-021).
- Exact existing cron registration point for the periodic timer task.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violation. The table below records the design choices that add complexity, since the Constitution Check had no principles to test against.

| Violation | Why Needed | Simpler Alternative Rejected Because |
| :--- | :--- | :--- |
| New `deployment` table separate from `action_run_job` | Gate state, rules snapshot, and decisions per job cannot fit on the run or job row without mixing fork approval with environment approval | Reusing `NeedApproval` on the run cannot express per-environment, per-job approvals or several environments per run |
| Five new tables (environment, reviewer, secret, variable, deployment, decision) | FR-002 write-only values, FR-009 reviewers, FR-013 decisions, and audit need distinct storage; separate tables keep existing secret and variable queries unchanged | Adding `environment_id` to existing secret and variable tables requires every existing query to filter it, which is easy to miss |
| Periodic timer scan | Survives restart and meets SC-006 | In-memory timers are lost on restart |
| Parsing in `modules/actions/jobparser` | Avoids an upstream release of `gitea.dev/actionslib` | Waiting for an upstream field blocks the feature |
