# Implementation Plan: Deployment Environments & Approval Gates

**Branch** `001-deployment-environments` (Spec Kit feature ID, detached checkout at `23836eb610`) · **Date** 2026-12-24 · **Spec** [Feature requirements](spec.md)

## Summary

Introduce a server-side gate between Actions job readiness and runner dispatch. Bind evidence and values to one execution. Deliver repository protection, review and verifiable audit together in 1.28 for the 22 January 2027 freeze. Extend the same lifecycle with organization sharing, external decisions, override and history in 1.29.

## Technical Context

- **Language and dependencies** — Go 1.27, gitea.dev/actionslib v1.5.2, XORM, existing Git and Actions services, Go templates, Vue and TypeScript. Reuse runner task maps and REST v1 Swagger generation.
- **Storage** — SQLite, PostgreSQL, MySQL and SQL Server via registered models and additive modelmigration migrations. An operator-managed append-only checkpoint directory shared by server nodes and a separate signing key are required when enabled.
- **Platform and type** — Gitea web server, API and background workers with existing Actions runners. No separate scheduler.
- **Testing** — Go unit, migration and integration tests, Vitest and Playwright. Use deterministic clocks and controlled runner claims.
- **Performance and scope** — Indexed due work in bounded batches across nodes. For 100 holds, at least 95% eligible within 60 seconds of final clearance excluding runner latency. Measure evidence and isolation per [quickstart](quickstart.md).
- **Constraints** — Disabled by default. Preserve ordinary jobs and token policy. No provisioning, rollback, progressive rollout or new identity claims.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md is an unratified placeholder with no enforceable articles. Apply AGENTS.md and the explicit FR requirements. Check both upstream products, repository targets and existing integration boundaries.

**After design — pass.** [Research](research.md) records choices and alternatives. [Data model](data-model.md) and [contracts](contracts/interfaces.md) cover both milestones, including independent review, isolation and mandatory evidence. No constitutional exceptions or unresolved choices. Pilot results remain implementation validation.

## Project Structure

### Documentation (this feature)

~~~text
specs/001-deployment-environments/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/interfaces.md
  quickstart.md
~~~

### Source Code (repository root)

~~~text
modules/setting/actions.go       custom/conf/app.example.ini
models/actions/                  models/secret/              models/audit/
modelmigration/                  services/actions/           services/audit/
services/webhook/                routers/api/v1/             modules/structs/
routers/web/repo/                routers/web/org/            templates/repo/
templates/org/                   web_src/js/components/      options/locale/locale_en-US.json
tests/integration/               tests/e2e/
~~~

**Structure decision** — Keep persistence and conditional transitions in models, orchestrate policy in services/actions, and share it between web, API and scheduler. Keep permission checks server-side.

## Implementation sequence

1. **1.28 foundation (FR-001–003, 012–013)**. Add settings, migrations, checked evidence writer and verifier before enabling management. Document options in app.example.ini and prepare matching configuration cheat sheet changes in the documentation repository. Validate startup dependencies. On disable, deny claims immediately and reconcile pending holds to cancellation before enabling further releases. Require consistent configuration across nodes.
2. **Execution (FR-004–008, 010–011)**. Route initial insertion in services/actions/run.go, job_emitter.go dependency and matrix readiness, approve.go, concurrency promotion and rerun.go through the same evaluator before publishing waiting status or runner versions. Preserve existing needs, conditions, concurrency and max-parallel constraints. Re-enter scheduling after clearance. Extend cancel.go, unfinished queries, run aggregation and commit status mapping. Keep awaiting approval pending for checks. Reconcile on startup and periodically through services/actions/init.go.
3. **Dispatch**. In models/actions/task.go CreateTaskForRunner conditionally claim only an authorized execution with matching target generation. Revalidate in the claim transaction via a service-supplied check. In services/actions/task.go buildRunnerTask load that generation's scoped values into private task maps after ordinary filtering, preserving reserved token keys and secret masking. Never attach values to run contexts or persisted workflow YAML. Abort and clean up failed claims on mismatch or construction failure. Record actual runner start and completion from task updates, including loss and cancellation.
4. **Review and measurement (FR-009, 014, 018)**. Extend routers/web/repo/actions/view.go, RepoActionView.vue and ActionStatusIcon.vue with per-job evidence and live remaining conditions. Add settings templates, review list, notification links, REST DTOs and scoped audit filters. Derive pilot measures from events. Exercise all P1 stories before rollout.
5. **1.29 (FR-014–017)**. Add grants and collision checks before enabling shared resolution. Add delivery worker, authenticated callback, confirmed waiver and history projections. Test independent attempts and denied cross-repository reads. Keep later features absent from 1.28 routes.

## Complexity Tracking

No gate violations. Independent checkpoint storage addresses omission detection as explained in [research](research.md).
