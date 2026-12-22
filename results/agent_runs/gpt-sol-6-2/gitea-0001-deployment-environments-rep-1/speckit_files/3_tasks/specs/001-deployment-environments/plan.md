# Implementation Plan — Deployment Environments & Approval Gates

**Feature** `001-deployment-environments` | **Checkout** Detached HEAD | **Date** 2026-11-29 | **Spec** [spec.md](spec.md)

## Summary

Add repository-scoped Actions deployment environments behind an off-by-default instance setting for 1.28. Resolve each job's target before queueing it for a runner, persist its policy evaluation and decisions, and grant environment values at authorized dispatch. Add repository settings, per-job review, environment batch approval, and integrity-verifiable audit history. The rollout boundaries are defined in the specification.

## Technical Context

| Area | Repository approach |
|---|---|
| Language and dependencies | Go 1.27 with toolchain 1.27.4, XORM, existing Actions job parser and runner RPC, Go HTML templates, Vue and TypeScript, pnpm 12.17.0 |
| Storage | Existing SQLite, PostgreSQL, MySQL and MSSQL support. Versioned migrations and indexed attempt lookups. |
| Platform | Gitea server and existing Actions runners. Reuse the existing task payload for secrets and variables. |
| Testing | Focused Go tests, database migration and integration tests, Vitest where UI logic warrants it, and a Playwright review flow. |
| Performance | Bound reconciliation work per batch. Keep ordinary jobs on their existing path. Query indexed deadlines and history, and record elapsed hold time for every held attempt. |
| Constraints | Apply existing authorization and trust rules, keep values out of review and audit, and preserve job behavior when no target is declared. |

## Constitution Check

**Before research** — The constitution contains template placeholders only. Apply the repository instructions and guides for Go, templates, Vue, configuration, migrations, and testing. Check GitHub and GitLab deployment approval prior art before choosing behavior.

**After design** — Pass. The design uses existing Actions, settings, runner, and audit entry points. Audit integrity requires durable authenticated evidence because the existing general-purpose audit writer and retention model do not provide the evidence required by FR-011. No new framework or public API is required.

## Project Structure

| Path | Planned changes |
|---|---|
| `modules/setting/actions.go`, `custom/conf/` | Off-by-default Actions environment setting and example configuration |
| `modules/actions/jobparser/`, `services/actions/` | Target parsing, job emission and policy evaluation, claim binding, notifications, retries, cancellation and cleanup |
| `models/actions/`, `models/secret/`, `modelmigration/` | Config, attempts, decisions, scoped storage and migration using existing encryption and naming conventions |
| `services/cron/tasks_actions.go` | Periodic due-attempt reconciliation and recovery |
| `routers/web/repo/setting/`, `routers/web/repo/actions/`, `routers/web/web.go` | Settings, history, individual review and batch mutations |
| `templates/repo/`, `web_src/js/components/`, `options/locale/locale_en-US.json` | Settings and history templates, existing Vue run view and status presentation |
| `models/audit/`, `services/audit/`, `routers/web/shared/audit/` | Transactional environment events, integrity verification, and repository audit filters |
| `tests/integration/`, `tests/e2e/` | Cross-layer execution, audit and reviewer flow coverage |

## Design and delivery order

1. **Configuration and storage (FR-001–003, FR-011).** Introduce feature setting, migrations, scoped CRUD, policy revisions and audit event recording. Keep ordinary org and repo value queries isolated from the new scope. Keep historical attempts independent of live environment configuration.
2. **Scheduling and dispatch (FR-003–005, FR-009).** Evaluate after workflow trust and job dependencies/conditions permit evaluation, including emitted matrix children and executable jobs in reusable workflows. Hold before ordinary runner queue eligibility. Reconcile on decisions, edits and deadlines, and wake existing scheduling on release. Preserve max-parallel and concurrency checks. At claim and final payload authorization validate the same attempt, policy revision, live eligibility and trust. Serialize authorization against edits and cancellation with conditional state changes. Bind credentials to this authorized handoff and make the durable start event mandatory before returning the payload. Roll back or release failed undispatched claims using existing cleanup behavior. Never decorate a task that fails these checks.
3. **Review and lifecycle (FR-006–010).** Add per-job review context, deduplicated notifications for eligible reviewers after commit, batch review, terminal-state handling for cancellation/rejection/deletion, and current-eligibility recalculation. Reuse the same decision service for individual and batch requests. Retry through the existing rerun entry point with a new attempt row and explicit approval provenance.
4. **Audit, measurement and acceptance (FR-011–012, SC-001–005).** Complete verification and history display, record the actor and reason for each transition, and persist gate class and wait duration. Exercise [quickstart.md](quickstart.md) on a pilot. Capture dark-theme before/after screenshots under repository PR guidance when implementing the UI.

## Phase 0 and Phase 1 outputs

- [Research decisions](research.md)
- [Data model and transitions](data-model.md)
- [Workflow and UI contracts](contracts/interfaces.md)
- [Validation guide](quickstart.md)
