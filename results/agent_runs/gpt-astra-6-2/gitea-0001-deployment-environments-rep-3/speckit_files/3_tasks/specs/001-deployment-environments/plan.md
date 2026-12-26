# Implementation Plan: Deployment Environments & Approval Gates

**Feature** `001-deployment-environments` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

In 1.28, introduce repository-owned deployment targets and an audited release decision between Actions job readiness and runner assignment. In 1.29, extend the same decision service to organisation-owned targets, external approvals, deployment history and administrator overrides. Each decision belongs to one concrete job attempt and immutable change.

## Technical Context

Gitea is a Go 1.27 web application (toolchain go1.27.4) using chi, XORM, actionslib and Go templates, with TypeScript and Vue 3 for interactive run views. Preserve the runner protocol's task-specific secret and variable maps. Support SQLite, PostgreSQL, MySQL and MSSQL. Use Go tests, database-backed integration and migration tests, Vitest and Playwright. Local development uses pnpm and Make.

Keep the untargeted job path free of environment value lookups. Index pending work by state and deadline, paginate history with an ID tiebreaker, and avoid a worker or sleeping goroutine per held deployment. Measure SC-001–004 using the acceptance matrix in [quickstart.md](quickstart.md). Target the repository's sub-two-second integration and sub-four-second browser checks using a controlled clock.

## Constitution Check

Before research, the checked-in constitution contained only template placeholders and no ratified principles. The applicable gates are the feature requirements and repository instructions. After design, the package layering, database portability, server-side access checks, English locale changes, migration strategy and scoped validation below satisfy those gates. No exception is required.

## Project Structure

| Location | Planned work |
|---|---|
| modules/actions/jobparser, modules/setting, custom/conf/app.example.ini | Preserve declared targets and load the default-off switch. Follow docs/development.md for companion configuration documentation. |
| models/actions, models/secret, models/audit, modelmigration | Register portable tables, append persisted status values without renumbering, index claims/history, and introduce versioned migrations where existing schema changes. |
| services/actions, services/audit, services/notify, services/mailer | Coordinate evaluation, release, task assembly, evidence, and reviewer delivery. Reuse modules/egress for outbound policy. |
| routers/web, routers/api/v1, modules/structs | Route scoped requests into shared services. Register Swagger DTOs and regenerate the API contract. |
| templates/repo/settings, web_src/js/components, options/locale/locale_en-US.json | Add repository settings, review context, independent per-item confirmation, hold reasons and outcomes. Add the organisation equivalent in 1.29. |
| tests/integration, tests/e2e, modelmigration | Exercise runner fetch, UI/API parity, upgrade, restart and competing transitions. |
| specs/001-deployment-environments | [Research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), [validation](quickstart.md). |

## Delivery design

1. **1.28 foundations (FR-001–004).** Store the declaration before workflow reserialization. At upgrade, recover declarations for existing runnable jobs from immutable workflow contents before dispatch, including matrix and called jobs. If recovery is impossible, hold the ambiguous job with a diagnostic. Verify `[actions] ENVIRONMENTS` at settings, readiness and claim. When disabled, reject declared targets and keep ordinary jobs on their existing path. Keep audit evidence available to authorized auditors.
2. **Readiness and claims.** Route initial scheduling, fork approval, needs completion, matrix expansion, reusable workflow materialization and rerun through one service before setting a job to waiting. Confirm same-repository source, pinned workflow chain, trusted branch/tag and server-established authority in the destination (Actions write for user-triggered deployment, repository-owned trusted schedule for scheduled work). Deny unproven provenance, fork heads and inaccessible or ambiguous targets. Never infer authority from YAML, a token's requested scopes or ordinary CI approval. A durable worker revisits due and changed holds after restart. Pending work stays visible and cancellable through status aggregation, commit status and run APIs.
3. **Evidence and credentials (FR-009–010).** Serialize policy, attempt and release transitions using conditional updates and checked affected-row counts inside db.WithTx. Require committed decision evidence and its independent receipt before making a targeted job claimable. Recheck current policy, trust, ref, quorum and target at claim. Couple the execution-start audit record and task assignment, then overlay values only in services/actions/task.go buildRunnerTask after ordinary scoped secret mapping. Preserve reserved token names and runner masking. On payload-build failure or lost response, revoke that claim and reevaluate before another pick. Record outcome from the existing task completion/cancellation path.
4. **Review and retry (FR-005–008, FR-015).** Share the decision service across settings, run page, batch review and API. Reuse the existing run-job retry entry point. Show the diff from the last successful attempt for this repository and target identity. Capture the baseline shown to the reviewer. Reopen review on policy edits, invalidate ineligible votes and notify once per eligible recipient on opening. Denials and rejections are terminal. Expose unreachable quorum and gate delivery failures.
5. **1.29 (FR-011–015).** Enable explicit organisation assignments, owner-only edits and conflict-aware resolution. Invalidate pending releases on assignment loss or collision. Send one correlated external request per attempt/policy revision, persist retries and validate authenticated callbacks. Add scoped history and confirmed administrator overrides through the same transactional release path. Defer OIDC subject changes and progressive deployments as specified.

## Complexity Tracking

No constitution violations. The separate integrity witness addresses detection of evidence removal, including truncation of the latest events.
