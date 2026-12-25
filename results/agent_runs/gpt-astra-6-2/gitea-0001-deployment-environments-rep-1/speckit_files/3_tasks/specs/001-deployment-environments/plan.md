# Implementation Plan: Deployment Environments & Approval Gates

**Feature** `001-deployment-environments` · **Checkout** detached HEAD at `23836eb610` · **Date** 2026-12-24 · **Input** [Feature specification](spec.md)

## Summary

Add one deployment attempt to each executable Actions job that names an environment. Gitea resolves the trusted source and target, holds the job until its rules pass, records release evidence and supplies scoped values when constructing that job’s runner task. Ship repository environments and native gates in 1.28. Extend the same attempt and evidence model to shared targets, external decisions, history and emergency release in 1.29.

## Technical Context

| Area | Implementation choice |
|---|---|
| Platform | Existing Gitea server and runner protocol. Go 1.27 (toolchain 1.27.4), chi, XORM, Go templates, Vue 3 and TypeScript. |
| Persistence | Additive models and indexes for SQLite, PostgreSQL, MySQL and MSSQL. Independent durable checkpoint storage for audit integrity. |
| Performance | Keep ordinary jobs on the existing scheduling path. Index held attempts by deadline, use bounded recovery batches, page pending/history by stable time and ID, wake runners only after commit. Held jobs occupy no runner. |
| Scale and boundaries | Concurrent reviewers, runners and multiple server processes. One release per concrete job evaluation. Gates control eligibility; deployment steps execute on existing runners. |
| Verification | Go unit and migration tests, DB-backed integration with runner fetch, Playwright for review selection. Pilot criteria SC-001 through SC-005 in the validation guide. |

## Constitution Check

**Before research.** The project constitution is an unratified placeholder with no enforceable project-specific gates. Apply the supplied repository instructions and development guides. The design must fit the existing dependency direction, preserve ordinary Actions behavior and establish audit evidence before dispatch.

**After design.** Pass. The feature uses existing server, scheduler, runner payload and database infrastructure. The independent audit checkpoint addresses deletion of a database suffix. The contracts, data model and validation guide cover repository and organization permissions, job isolation, concurrency and evidence integrity. No constitutional exception is required.

## Project Structure

| Path | Planned change |
|---|---|
| `modules/setting/actions.go`, `custom/conf/app.example.ini` | Default-off ENVIRONMENTS switch, operator guidance for audit witness, companion config cheat-sheet update per development guide. |
| `modules/actions/jobparser/`, `services/actions/`, `models/actions/` | Parse target before typed clone, resolve executable job provenance, hold/release/retry and dispatch. |
| `models/secret/`, `modules/secret/`, `services/secrets/` | Reuse encryption and validation for isolated environment values. |
| `modelmigration/migrations.go`, `modelmigration/v29/` | Append forward-only schema changes at the migration registry tip in this checkout. Keep 1.28 and 1.29 product scope distinct from migration numbering. |
| `services/audit/`, `models/audit/`, `routers/web/shared/audit/` | Mandatory transactional event family, integrity verification and scoped log filtering. |
| `routers/web/repo/`, `routers/web/org/`, `templates/`, `web_src/js/`, `options/locale/locale_en-US.json` | Settings, pending list, run details, comparison, review, history and scoped audit views. |
| `routers/api/v1/`, `modules/structs/`, `services/notify/`, `modules/egress/` | Authorized REST DTOs and Swagger registration, reviewer notification and outbound service policy. |
| `tests/integration/`, `tests/e2e/` | Runner/API and reviewer-facing acceptance scenarios. |

### Delivery sequence

1. **Storage, configuration and evidence (FR-001, FR-002, FR-010, FR-011).** Register additive tables and migration indexes. Add required environment evidence writes to the existing audit family and scoped search/export. Implement audit witness recovery and verification before enabling management and release. Couple configuration changes with evidence in the same transaction. Show only authorized evidence regardless of the optional general audit switch.
2. **Scheduling and values (FR-003–FR-005, FR-008, FR-009).** Centralize deployment admission across insertRunJob, the job emitter, ApproveRuns, matrix/reusable expansion and execRerunPlan. SourceTaskID result-only copies reuse existing outcomes. Append a held job status without renumbering persisted statuses; update aggregation, cancellation, timeout, commit status, API/UI serialization and concurrency handling. On release re-enter normal scheduling and recheck ordinary slots. Guard claimJobForRunner independently. Merge environment values last in buildRunnerTask, after ordinary values and reusable-workflow secret filtering, only for the authorized concrete task.
3. **Native review (FR-006, FR-007, FR-016).** Resolve human repository rights through the existing permission and organization team membership services. Snapshot the last successful deployment in the same repository/target. Use pinned commit comparison and workflow links. On first deploy show that there is no predecessor. A batch submits only individually inspected immutable selections. Deliver reviewer notifications after hold commit, deduplicated per attempt and person, with links and no values.
4. **Organization and external governance (FR-012–FR-016).** Add org-owner share management, authoritative inherited lookup and invalidation on unsharing or transfer. Use restricted egress, asynchronous delivery and a separate authenticated decision endpoint. Extend history and evidence to include overrides. Run the same release operation from callback, timer, reviewer and admin paths.
5. **Rollout.** Drain old scheduler/runner-serving nodes before allowing new targeted work. At upgrade inspect queued legacy jobs against immutable workflow source where typed serialization dropped declarations. If the source cannot establish eligibility, cancel the affected job with a visible rerun reason. Keep historical completed jobs intact. Disabling environments blocks unclaimed targeted jobs and hides management; retain history and audit access. Re-enabling requires fresh gate evaluation. Test upgrade with targeted and ordinary queued jobs and rollback of the flag before pilot enablement.

### Design artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)

Phase 1 ends with these design artifacts. Task generation runs separately.
