# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: Spec Kit feature `001-deployment-environments` (detached HEAD `23836eb610`) | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: `specs/001-deployment-environments/spec.md`

## Summary

Add an opt-in Actions deployment check between ordinary job eligibility and runner scheduling. Persist each proposal and its evidence before exposing it for review. Use the same service for UI, API, timer reconciliation and runner claims. Ship repository controls and audit together in 1.28 before the January 22, 2027 freeze. Extend that boundary for shared policy, callbacks, incident overrides and history in 1.29.

## Technical Context

- **Language/Version** — Go 1.27, Go HTML templates, TypeScript 6, Vue 3.5, CSS and pnpm 12.
- **Primary dependencies** — Existing Actions workflow parser, Git comparison, team and repository permission services, XORM, cron, notification and audit infrastructure, API v1 and Swagger. Promote existing indirect doublestar/v4 for full ref matching.
- **Storage** — SQLite, PostgreSQL, MySQL and MSSQL via model registration and versioned migrations. Preserve existing status numbers and legacy jobs.
- **Testing** — Go unit and integration suites, migration tests, Vitest and Playwright.
- **Target platform / project type** — Self-hosted Gitea web service and existing Actions runners. No new runner protocol.
- **Performance goals** — No environment lookup for known untargeted jobs. Evaluate unrestricted jobs inline. Wake on decisions and scan due holds in indexed batches every minute, with no early timer release.
- **Constraints** — Default off, no token elevation, durable evidence before dispatch, no plaintext credentials in review data. Coordinate fleet upgrades and identical settings before enabling.
- **Scale/scope** — One deployment per executing targeted job attempt, including matrix children. Paginate reviews and history. Bound work by due rows and selected IDs. OIDC claims, rollout helpers and orchestration remain outside scope.

## Constitution Check

**Before research — pass.** The constitution contains placeholders only. Apply AGENTS.md and FR-001–020. Existing stack, upstream comparison and separate release boundaries fit those constraints.

**After design — pass.** [Research](research.md) records alternatives. [Data model](data-model.md) covers isolation and atomic evidence. [Contracts](contracts/interfaces.md) enforce shared authorization. [Validation](quickstart.md) covers all five stories. No unresolved choices or exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md
```

### Source Code (repository root)

```text
modules/setting/                 custom/conf/app.example.ini
models/actions/                  models/audit/          modelmigration/
services/actions/                services/audit/        services/cron/
routers/web/repo/                routers/web/org/       routers/api/actions/runner/
routers/api/v1/                  modules/structs/       routers/api/v1/swagger/
templates/repo/                  templates/org/         web_src/js/components/
options/locale/locale_en-US.json tests/integration/     tests/e2e/
```

**Structure decision** — Keep policy orchestration in services/actions. Pass a service validation callback into model claim transactions to preserve package direction. Keep handlers thin and reuse existing Actions view data and RepoActionView.vue.

## Delivery design

### 1.28 repository controls (FR-001–015)

1. Add ENVIRONMENTS to Actions settings and example configuration, with companion documentation repository cheat-sheet change. Register additive schema and audit actions first. Mark legacy queued jobs unclassified and inspect stored workflow before claim. Block ambiguous targeted work until retry. Drain older schedulers before activation.
2. Wire admin settings, value mutation and policy revision checks to one transactional service. Resolve actual event ref and immutable SHA from server records. Require trusted repository-owned source, existing Actions authorization and repository-secret eligibility even when no values exist. Deny unresolved provenance and fork heads including pull_request_target after workflow approval. Preserve token scopes.
3. Route runnable transitions in services/actions/{run,job_emitter,approve,rerun,reusable_workflow}.go through evaluation after needs, conditions and expansion. Skip nonexecuting parents. Append StatusAwaitingApproval in models/actions/status.go. Update AggregateJobStatus, attempts, cancellation, concurrency, commit status (pending), API conversion, status icons and run polling. Surface holds even while siblings run. Wake via services/cron/tasks_actions.go and decision changes, then re-enter normal concurrency and max-parallel scheduling. Notify deduplicated eligible reviewers after commit using existing notification delivery and run links.
4. In claimJobForRunner check current authorization and pin encrypted inputs in the claim transaction. In buildRunnerTask overlay only task-local Secrets and Vars after ordinary lookup. Never put scoped values in global expression contexts. On assembly failure discard the claim snapshot and repeat validation on reclaim. Verify runner masking and redact dispatched secrets before UpdateLog persists rows, retaining encrypted task masking inputs through final log ingestion. Prevent disclosure through debug payloads.
5. Connect routers/web/repo/actions/view.go, repository settings and API v1 to the same review projections and rerun service. Preserve original initiator and new TriggerUserID. Create fresh proposals only for reexecuted jobs, excluding copied terminal ancestors. Wire cancellation, supersession, timeout, cleanup and task completion into evidence before pruning. Register API bodies and responses in modules/structs and Swagger. Use semantic controls, existing fetch helpers, tw-* utilities and English locale keys.

### 1.29 extensions (FR-016–020)

Add organization settings and repository grants with indexed resolution. Reconcile affected holds on grant, ownership and policy changes. Dispatch external requests after commit with bounded retries and the same request identity. Serialize callback, rejection and override through the deployment transition service. Project repository history from retained outcomes with run visibility checks. Keep audit access independent of history.

## Complexity Tracking

No constitution violations.
