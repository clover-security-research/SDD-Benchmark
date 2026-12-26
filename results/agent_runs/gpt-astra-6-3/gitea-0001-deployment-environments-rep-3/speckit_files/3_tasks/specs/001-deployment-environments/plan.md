# Implementation Plan: Deployment Environments & Approval Gates

**Branch** `001-deployment-environments` (Spec Kit identifier, checkout detached at `23836eb610`) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Bind protection to each concrete Actions job attempt. Keep runners unaware of pending jobs and deliver scoped values only after a durable authorization decision. Ship repository controls and evidence together in 1.28. Extend the same state machine to shared environments, external decisions, emergency release and history in 1.29.

## Technical Context

- Go 1.27 (toolchain 1.27.4), actionslib, XORM, existing Actions runner RPC, Go templates, Vue and TypeScript. Gitea server and existing runners on supported platforms.
- Relational storage across Gitea database backends plus independently protected audit checkpoints. No new scheduler service. Use indexed bounded sweeps, batched membership queries and paginated reads. Scale by concrete jobs, distinct reviewers and events. Keep network calls outside transactions.
- Go unit and integration tests, Vitest for client logic and Playwright for browser workflows. Measure isolation, gate coverage, timing, evidence integrity and review usability against SC-001–006 in [quickstart](quickstart.md).

## Constitution Check

Before design, .specify/memory/constitution.md contains only unratified placeholders. No constitutional gates apply. Repository checks cover prior art, dependency direction, migration portability, tests and generated API documentation. After design these pass at planning level. The design keeps authorization in Go, preserves runner compatibility and records decisions in [research](research.md). Actual implementation checks remain for implementation.

## Project Structure

### Documentation (this feature)

Under specs/001-deployment-environments, [data-model.md](data-model.md) defines persistence and transitions, [contracts/environments.md](contracts/environments.md) defines interfaces, and research.md and quickstart.md record decisions and validation.

### Source Code (repository root)

| Area | Planned integration |
| --- | --- |
| modules/setting, custom/conf, docs | Add [actions] ENVIRONMENTS default false. Document audit prerequisite, trusted code, unprotected targets, recovery and rollout. |
| models/actions, models/audit, modelmigration | Store scoped records and conditional transitions. Register actions:environment and append compatible migrations. |
| services/actions, services/audit | Centralize policy, comparisons, authorization, reconciliation, payload assembly and required audit writes. |
| routers/web, routers/api/v1, modules/structs | Thin web and REST adapters with shared authorization, scoped DTOs and Swagger annotations. |
| templates/repo, templates/org, web_src/js/components | Settings, review and history views plus ActionRunSummaryView.vue and ActionRunJobView.vue. Localize in options/locale/locale_en-US.json. |
| tests/integration, tests/e2e | Exercise actual routes, runner claims, audit export and review interactions. |

## Delivery sequence

### 1.28 pilot

1. Establish flag, storage and audit first (FR-001–004, 015–016). Extend admin audit filtering and export with read-only auditor permission scoped to authorized repositories. Provide a required writer returning errors in the same transaction as transitions. Commit denied events independently when business writes roll back. Capture UTC, principal type/ID, scope, repository, environment ID/name, action, result, reason, full deployment identity, initiating actor and policy, with explicit inapplicable fields. Use allowlisted metadata only.
2. Chain canonical audit records by sequence under serialized head updates. Sign sequence and digest with a dedicated key outside the database and append checkpoints to operator-controlled append-only storage before exposing authorization to dispatch. Reconcile committed but uncheckpointed events after restart. Block starts on gaps or unavailable checkpoints. Verify export against trusted head and retained predecessor, including tail loss. Coordinate pruning with audit RETENTION_DAYS, keeping a signed boundary and zero meaning forever. Preserve history separately from expiring evidence.
3. Integrate target binding into initial creation, reusable_workflow.go, matrix.go, job_emitter.go and rerun.go (FR-005–014). Apply [state transitions](data-model.md) before every promotion to waiting. Preserve ordinary needs, concurrency and max-parallel checks. Reconcile held jobs via existing scheduling infrastructure and wake emitter after changes. Notify deduplicated eligible reviewers through existing notifications on entry with a scoped run link. Close attempts from cancel.go and completion paths.
4. Extend CreateTaskForRunner with a service-supplied transactional authorization check to avoid model-to-service imports. Require binding for declared jobs. In services/actions/task.go recheck claim ownership, flag, trust, current policy, votes and evidence before buildRunnerTask returns. Overlay fresh environment maps last on ordinary secrets and variables. Preserve token restrictions and runner secret masking. Exclude values from expressions before dispatch, diagnostics and persisted outputs passed to other jobs. Fail closed on assembly errors.
5. Deliver web and API together (FR-017). Use repository Git comparison and permission services for each review. Test disabled rollout, deletion, concurrent changes, first deployment and repeat before enabling any pilot repository.

### 1.29 extension

Add owner administration and transfer/conflict reconciliation first (FR-018). Add restricted outbound delivery and authenticated callbacks (FR-019–020), then audited emergency confirmation and scoped history (FR-021–022). Apply webhook destination restrictions on every attempt including DNS resolution. Never follow redirects. Reuse evidence, claim and cancellation paths. Defer OIDC changes and orchestration.

## Complexity Tracking

No constitutional exceptions. Independent checkpoints address deletion of the final audit record. Durable delivery records support recovery without holding database locks across network requests.
