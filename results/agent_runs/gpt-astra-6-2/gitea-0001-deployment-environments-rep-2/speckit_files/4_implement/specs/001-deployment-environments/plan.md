# Implementation Plan: Deployment environments and approval gates

**Spec Kit feature** `001-deployment-environments` · **Checkout** detached at `23836eb610` · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Gitea will authorize a deployment for one executable Actions job, against an exact source revision and a versioned environment policy. A runner can claim that job only after the server has verified the source, satisfied every gate, and durably recorded the authorization. Untargeted jobs keep their existing scheduling and credential paths.

Release 1.28 delivers repository environments, independent review, wait and ref rules, retry, settings and review interfaces, core API and audit evidence. The freeze target is 22 January 2027. Release 1.29 extends the same attempt model to organisation sharing, external decisions, emergency waivers and the history API. OIDC claims, progressive delivery and rollback orchestration are outside this design.

## Technical Context

| Area | Implementation context |
| --- | --- |
| Application | Existing Gitea Go service (`go 1.27`, toolchain 1.27.4), actionslib, XORM, existing Actions runner RPC and v1 REST API |
| Web | Go templates for settings and scoped audit, Vue and TypeScript for the run view, existing form components, translations in `options/locale/locale_en-US.json` |
| Storage | Existing SQLite, PostgreSQL, MySQL and SQL Server support. Additive tables and indexed lookups for environments, pending jobs, timer deadlines, attempts and audit evidence. Use the operator-protected receipt journal specified in [research](research.md). |
| Scope and performance | Schedule one deployment per concrete job. Page review queues and history, index due timers and evaluate only affected attempts on a policy change. Hold no runner slot while waiting. Send notifications after commit and perform external I/O outside database transactions. |
| Verification | Go unit tests for policy and time, integration tests for claims, HTTP permissions, persistence and migrations, existing Playwright harness for reviewer selection. Pilot measures are defined in [quickstart](quickstart.md). |

## Constitution Check

**Before research.** The checked-in constitution is an unratified template with no binding principles. The applicable gates are the feature requirements and repository instructions. GitHub and GitLab prior art and the repository development, backend, frontend, testing and refactoring guides were checked before choosing integration points.

**After design.** The design uses Gitea's Actions scheduling, permission checks, audit scopes, runner payload, migrations and web stack. Credential isolation, independent review, audit integrity and rollout requirements have corresponding model, interface and validation coverage. The independent receipt journal serves FR-011. There are no constitution exceptions.

## Project Structure

### Documentation for this feature

| Artifact | Purpose |
| --- | --- |
| [research.md](research.md) | Integration findings, prior art and decisions |
| [data-model.md](data-model.md) | Ownership, persistence, authorization and attempt transitions |
| [contracts/environments.md](contracts/environments.md) | Repository administration and review interfaces |
| [contracts/gates.md](contracts/gates.md) | Organisation sharing, history and gate integration contracts |
| [quickstart.md](quickstart.md) | End-to-end checks and pilot acceptance |

### Source code in the repository

| Area | Integration points |
| --- | --- |
| Configuration and upgrades | `modules/setting/actions.go`, `custom/conf/app.example.ini`, `modelmigration/`, `models/actions/`. Include the versioned configuration cheat-sheet update called for in `docs/development.md`. |
| Workflow admission and scheduling | `modules/actions/jobparser/`, `services/actions/` including job emission, matrix expansion, reusable workflows, rerun, cancellation and task assembly, `models/actions/run_job_queue.go` and job status aggregation |
| Credentials and audit | `models/secret/`, `modules/secret/`, `models/actions/variable.go`, `models/audit/`, `services/audit/`, `services/notify/`, scoped audit routers and templates |
| API, settings and reviews | `routers/api/v1/`, `routers/web/repo/`, `routers/web/org/`, `templates/repo/settings/`, `templates/org/settings/`, `web_src/js/components/RepoActionView.vue`, `options/locale/` |
| Delivery and verification | `modules/egress/`, `services/webhook/` delivery conventions, existing package-level tests, `tests/integration/`, `tests/e2e/` |

## Implementation sequence

1. **Establish the 1.28 upgrade boundary (FR-001–004).** Add the default-off setting and persisted declaration to the job parser, clone and expansion paths. Preserve the difference between an absent field and an invalid target. For pre-upgrade queued jobs, inspect their original pinned workflow before dispatch because older schedulers may have discarded the declaration during YAML normalization. Require all schedulers and API nodes to run the new build before enabling environments. Keep historical rows readable. New attempts, including reruns of legacy jobs, must recover the declaration from the exact workflow revision or stop if it cannot be established. Recheck the flag at admission and dispatch. A disabled feature terminates a targeted job with an actionable explanation.
2. **Persist environments and evidence (FR-002, FR-010–011).** Introduce repository administration with mandatory audit, scoped value rows, write-only secret replacement and policy revisioning. Normalize names and enforce uniqueness in the database. In a transaction persist each change with actor, immutable environment identity, applicable policy, event and receipt outbox entry. Register the event family in scoped audit filters, including access when general logging is disabled. Preserve evidence through deletion, retention sweeps and name reuse. Include verifier output for missing, reordered, altered or truncated records.
3. **Gate scheduling and dispatch (FR-003–007).** Capture repository and head ref provenance from the original event, including fork trust independently of run approval. Check actual source repository, ref kind and name, job permissions, and environment scope. Inspect reusable workflow sources before trusting executable code. On entry to a gate store held time, policy revision and deadline. Append a nonterminal job status for `awaiting_approval` without renumbering persisted statuses. Update run summary, dependency blocking, cancellation, commit-status mapping and notification rendering. An indexed due-time worker resumes evaluation after restart. Votes, timers and requests enqueue the same idempotent evaluator. Unprotected targets still pass through authorization.
4. **Authorize exactly one task (FR-004, FR-006–007, FR-011).** Gate transitions and runner claims use a version-checked transaction keyed by the current job and deployment. After the authorization receipt is durable, reread current flag, source trust, environment identity, policy, membership and quorum at dispatch. Serialize policy changes and conflicting terminal transitions against the same version. In the successful dispatch transaction read the approved values, bind the task claim and record start. Return its private payload only after commit, using existing runner `Secrets` and `Vars` fields. On assembly failure or abandoned claim, discard the payload, record the outcome and re-enter evaluation before any new dispatch. Ensure existing claim cleanup cannot put a protected job directly back into circulation.
5. **Expose review, retry and evidence (FR-007–011, FR-015).** Notify eligible reviewers with access-checked links. Show held gates, deadline, remaining quorum, exact revisions, comparison and per-attempt results on run and environment pages. Use the last successful deployment for the same target and source repository as the comparison baseline. Roll policy edits forward to a fresh evaluation and invalidate stale forms. Route web and API review through one service. Route failed deployments through the existing rerun path with a new attempt. Carry human votes only under the equivalence rules in the data model. Complete or cancel the attempt from actual job outcomes. Expose start, end and hold intervals to scoped audit queries and exports.
6. **Extend the same boundary in 1.29 (FR-012–015).** Add organisation grants and collision checks on grant, rename, create and lookup. Recheck grants at dispatch. Deliver gate requests through a durable outbox and the existing egress policy. Match authenticated callbacks to the exact outstanding request and policy. An administrator can waive named outstanding gates only after recording an incident reason. Show external delivery state, waivers and history to authorized readers. Validate 1.28 rows on upgrade without interpreting an absent external rule as pending.

## Validation and rollout

Keep unit tests focused on ref matching, live quorum, deadlines and equivalence. Exercise multi-node claim races, audit outages and retry paths with transaction-level integration tests. Run migrations against each supported database and verify existing Actions tests with the setting off. Regenerate Swagger after v1 changes, run `make fmt` after Go edits, and lint affected Go, JS, CSS and templates. Follow the [quickstart](quickstart.md) on a disposable instance before the pilot. Disabling the feature stops future targeted dispatches and keeps historical audit evidence available. Credentials already delivered to a running task follow existing job cancellation and secret rotation procedures.
