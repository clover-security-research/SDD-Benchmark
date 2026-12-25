# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Add named deployment environments to Gitea Actions. A job declaring `environment: <name>` is resolved to an environment, checked against its branch/tag policy and fork status, held in a new `awaiting_approval` job state until reviewer quorum, wait timer and optional external gate pass, and only then receives environment-scoped secrets/variables. Everything is audited through the existing audit log (new `actions:environment:*` actions). The work reuses the existing Actions model/service layering (`models/actions`, `models/secret`, `services/actions`, `routers/web/repo/actions`, `routers/api/v1/repo`), the job emitter for state transitions, and `modules/setting` for the instance switch. Phasing follows the spec: P1/P2 stories (1–4, 6) in 1.28 behind `[actions] ENVIRONMENTS_ENABLED`; stories 7–9 (external gate, break-glass, API, org environments) in 1.29.

## Technical Context

**Language/Version**: Go (version per `go.mod`), TypeScript + Vue 3 for the web UI, Go HTML templates

**Primary Dependencies**: xorm (ORM), chi router, existing `modules/actions/jobparser` (workflow parsing), `services/actions` job emitter, `services/audit` + `models/audit`, `modules/secret` (AES encryption with `SECRET_KEY`), `modules/hostmatcher` via the webhook delivery HTTP client (outbound host restrictions), notification service (`services/notify`, mail)

**Storage**: Instance database (SQLite/MySQL/PostgreSQL/MSSQL) via new xorm models + a migration in `modelmigration/v29/v370.go`; no new external storage

**Testing**: `go test` unit tests next to code, fixtures in `models/fixtures`, integration tests in `tests/integration`, vitest for TS, Playwright e2e for the settings and approval pages (per `docs/testing.md`)

**Target Platform**: Gitea server (Linux/macOS/Windows), browser UI, REST API

**Project Type**: Web application (monolithic Go server with server-rendered templates + Vue islands)

**Performance Goals**: No measurable change for repos without environments (SC-009): a single indexed lookup per job only when the job declares `environment`. Approval/decision paths are rare, low volume.

**Constraints**: Fail closed on audit failure for approvals/rejections/gate decisions/break-glass (FR-019); exactly-once job start under concurrent decisions (FR-021); no secret values in logs/audit/API; all outbound gate calls obey webhook host restrictions; schema must migrate on all four DB engines.

**Scale/Scope**: Typical repos have <10 environments, <50 reviewers, <100 pending runs per environment.

All former unknowns were resolved in [research.md](./research.md); no `NEEDS CLARIFICATION` remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no constitutional gates to violate. The repository's binding rules in `AGENTS.md` and `docs/guidelines-*.md` are used as the gates instead:

| Gate | Status |
|------|--------|
| Read backend/frontend/testing/development guides before coding | Planned in tasks; findings captured in research.md |
| Prior art checked (GitHub, GitLab) | Done in research.md (R-1) |
| Fewest, fastest tests; unit tests where logic is isolable | Test plan in quickstart.md favours unit tests for gate logic |
| Migrations per `docs/development.md` | One migration `v370`, tested like `v369_test.go` |
| `make generate-swagger` after API changes, `make fmt`/lint | Listed in quickstart.md |
| Only `locale_en-US.json` edited for strings | Yes |
| Audit events use existing `services/audit` | Yes, plus one fail-closed variant (see Complexity Tracking) |

**Post-design re-check**: Pass. One justified deviation is recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   └── external-gate.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modules/setting/actions.go                  # ENVIRONMENTS_ENABLED, approval validity, gate timeout
modules/actions/jobparser/model.go          # parse `environment:` (string or {name,url})
models/actions/
├── environment.go                          # Environment, protection rules, reviewers
├── environment_secret.go                   # encrypted env secrets (reuses modules/secret)
├── environment_variable.go
├── deployment.go                           # Deployment, DeploymentDecision, gate token
├── status.go                               # add StatusAwaitingApproval
└── *_test.go
modelmigration/v29/v370.go (+ _test.go)     # new tables, new job columns
models/secret/secret.go                     # GetSecretsOfTask merges env secrets last
models/audit/action.go                      # actions:environment:* definitions
services/actions/
├── environment.go                          # CRUD + validation + audit
├── environment_gate.go                     # policy, quorum, timers; single transition
├── environment_external_gate.go            # outbound request + callback verification (1.29)
├── environment_breakglass.go               # (1.29)
├── job_emitter.go, rerun.go, task.go       # hook gating, re-run carry-over, secret release
routers/web/repo/setting/environments.go    # settings pages (admin only)
routers/web/repo/actions/deployments.go     # approve/reject/batch, diff view
routers/web/admin/ (break-glass action)     # instance-admin only (1.29)
routers/api/v1/repo/environment.go          # REST API (+ org: routers/api/v1/org)
routers/api/v1/shared/ or routers/web/…/gate_callback.go  # token-authenticated callback
modules/structs/environment.go              # API structs
templates/repo/settings/environments*.tmpl, templates/repo/actions/…  # UI
web_src/js/features/repo-environments.ts    # only if interactivity is needed
options/locale/locale_en-US.json
tests/integration/actions_environment_*_test.go
docs/ (user-facing guide, concise)
```

**Structure Decision**: Single Go web application following the existing layering (models → services → routers → templates). No new top-level directories. Gate logic lives in one service file so the web, API and callback entry points share identical enforcement (spec: "permissions identical to the UI").

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Fail-closed audit variant (new `audit.RecordStrict`-style helper writing inside the decision transaction) | FR-019: today `audit.Record` only logs a write error and returns nothing | Using `Record` would apply approvals/break-glass without a record, violating FR-019/SC-004 |
| New job status `awaiting_approval` | Spec requires a distinct paused state, separate from fork-run `NeedApproval` and `blocked` | Reusing `blocked` would conflate dependency waits with gates and break the emitter's resolution logic |
