# Implementation Plan: Gitea Rulesets & Push Protection

**Feature** `001-rulesets-push-protection` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Input** [spec.md](spec.md)

## Summary

Add organization and repository rulesets to Gitea's existing write, merge and settings paths. Each matching policy produces its own decision. A write requires ordinary permission, legacy protection approval and permission from every Active ruleset. Evaluate produces evidence without blocking; Disabled skips evaluation. Deploy the schema empty and default new policies to Evaluate.

## Technical Context

| Area | Design |
| --- | --- |
| Platform | Gitea server and Git hook CLI, Go 1.27 (toolchain 1.27.4), Git plumbing, chi, XORM. Go templates with progressive TypeScript, existing Vue 3 for complex controls, pnpm 12.17.0. |
| Storage | Existing SQLite, PostgreSQL, MySQL and MSSQL engines. Additive XORM tables, portable indexes, transactional decisions and durable delivery work. |
| Cost | Indexed owner/repository lookup; exit before opening objects on zero matches. Share commit walks, signature results and scanner matches within an attempt. Stream eligible text blobs up to 1 MiB inclusive. Keep external I/O off the receive and merge paths. |
| Defaults | Feature enabled, built-in patterns enabled, 75 policies per organization or repository, check timeout 10 seconds, Insights retention 180 days. No policy seeded on upgrade. |
| Validation | Go unit and integration suites, Git HTTP/SSH clients, SQLite and database CI, focused Playwright journeys, Swagger validation. |
| Release | Target Ostara/Lumen staging 2027-02-22, freeze 2027-03-15, Gitea 1.27 release 2027-04-20. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained only the unratified template. It supplies no enforceable project principles. The applicable repository gates are the development guidelines, GitHub/GitLab prior-art review, existing architectural layers and the feature specification.

After design, these gates pass. The service owns policy decisions, models own persistence, handlers share permissions and the schema upgrade preserves the no-policy path. [Research](research.md) records the alternatives and prior art. No complexity exception is required.

## Project Structure

| Repository location | Planned responsibility |
| --- | --- |
| models/ruleset, models/db, modelmigration | Policy revisions, evaluations, grants, external check records and indexed list queries. Register new models and use the migration registry for versioned schema changes. |
| services/ruleset, modules/git, services/asymkey | Target resolution, credential matching, per-rule decisions, commit traversal, scanning and key verification. Keep services/ruleset independent of callers by passing authenticated operation and PR facts. |
| cmd/hook.go, routers/private, services/repository, services/release, services/pull | Final write gates, merge eligibility, correlated receive outcomes and check dispatch. |
| services/notify, services/uinotification, services/mailer, services/audit, modules/metrics, services/cron | Decision notifications, audit events, measurements, retry and retention work. |
| routers/web, routers/api/v1, modules/structs, templates, web_src/js, options/locale/locale_en-US.json | Shared management and reader views, Swagger DTOs, PR checks and Git remediation links. |
| modules/setting, custom/conf/app.example.ini | Operator controls under proposed [ruleset] section. Mirror options in the documentation project's configuration cheat sheet during implementation. |
| tests/integration, tests/e2e, models/fixtures | Cross-entry-point enforcement, scope/visibility and contributor journeys. |

Design artifacts under this directory comprise [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

## Integration sequence

1. **Policy foundation (FR-001–003, FR-020–021).** Add schema, settings and management APIs/views. Validate all nested rules before atomically publishing a revision. Resolve ownership and the live default branch on each lookup. Show inherited origin and effective mode in repository settings. Manual API configuration is the rollout path.
2. **Enforcement (FR-003–009).** Pass full ref, expected old/new object IDs, authenticated actor and trusted operation kind into the evaluator. For PR merges, verify base repo/ref, expected current head, required reviews and latest named statuses at the final write. Reuse review eligibility and stale-review handling from services/pull. Direct branch writes fail a PR requirement. Re-evaluate on auto-merge and admin merge. Test FF, merge, squash and rebase paths.
3. **Receive semantics.** Collect all per-ref/per-policy results before returning a denial across hook batches. Preserve legacy branch/tag checks even on a ruleset bypass. Persist masked rejection evidence before responding, independently of the failed Git write. Distinguish intended update from confirmed success in post-receive. Guard direct create/delete/rename and release-tag mutations before changing refs; check both ends of a rename. Correlate internal pushes with the hook to avoid duplicate evaluations. If an Active policy cannot be evaluated or its required evidence cannot be saved, reject the operation with a safe diagnostic.
4. **Review (FR-010–013, FR-019).** Link submission to the rejecting record and validate the contributor and current reviewer configuration. Process Git reasons after recording the block. Commit the decision once, deliver notifications after commit and check time bounds and permissions on every use.
5. **External checks (FR-006, FR-014–016).** Queue one durable delivery per selected registration and relevant push/PR event. PR targeting uses its base policy and the source head SHA, including fork PRs. Publish pending immediately for that head. Persist results before waking mergeability/auto-merge; resolve the current trusted binding again at merge. Test delivery shares the real signer, transport and response sanitizer.
6. **Evidence and operations (FR-017–022).** Constrain both results and totals by repository code-read access before pagination. Preserve historical authority snapshots during cleanup. Record create/edit/delete, approve/deny and check register/remove with scoped audit actions when enabled. Expose counts by outcome, secret family and request state, decision-time and check-latency histograms, and failure/attempt counts for failure rate. Avoid user, ref, repository and secret values as metric labels.

## Release validation

Use the [quickstart](quickstart.md) for SC-003–005. At day 90 calculate SC-001 as organizations with more than 50 repositories and an Active organization policy divided by all organizations of that size. For SC-002 relate blocks to the same contributor, repository, branch and policy until the first confirmed successful retry. Classify each resolved incident once by correction or bypass; exclude unresolved incidents from the denominator. Compare the results to 60% adoption and greater than 80% correction. Present aggregate measurements through existing operator reporting channels.
