---
description: "Implementation tasks for Gitea 1.27 rulesets and push protection"
---

# Tasks: Rulesets and Push Protection

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [REST and settings contract](contracts/api-and-settings.md), [external check protocol](contracts/external-checks.md) and [quickstart](quickstart.md).

Paths are repository-relative. New filenames below are implementation targets. Within each phase, write the listed acceptance tests first and confirm they distinguish the missing behavior. A parallel marker applies within the batches identified below.


## Phase 1: Setup

- [X] T001 Use make help and the development guides in docs/development.md, docs/guidelines-backend.md, docs/guidelines-frontend.md, docs/guidelines-refactoring.md and docs/testing.md to prepare the Git/SQLite, mail sink and local check-service fixtures described in specs/001-rulesets-push-protection/quickstart.md.

## Phase 2: Foundational prerequisites

- [X] T002 [P] Load the five rollout settings and defaults from the plan in modules/setting/ruleset.go and custom/conf/app.example.ini. Ensure the instance switch gates feature routes, work dispatch and enforcement.
- [X] T003 [P] Register the shared XORM policy types and owner indexes in models/ruleset/policy.go, using portable serialized options and stable IDs. Implement the definitions in [data-model.md](data-model.md) for `Ruleset.ID`, `Ruleset.owner kind`, `Ruleset.owner ID`, `Ruleset.name`, `Ruleset.revision`, `Ruleset.enforcement`, `Ruleset.created and updated times`, `Ruleset target.Ruleset ID`, `Ruleset target.selected ref kind`, `Ruleset target.ordered include and exclude patterns`, `Rule.Ruleset ID`, `Rule.stable rule ID`, `Rule.kind`, `Rule.structured parameters`, `Owner quota.unique owner kind and ID`, `Owner quota.number of rulesets`, `Bypass entry.ID`, `Bypass entry.ruleset ID`, `Bypass entry.actor kind`, `Bypass entry.actor selector`, `Reviewer assignment.Ruleset ID`, `Reviewer assignment.team ID`, `Reviewer assignment.unique pair`, `Required check selector.parent rule ID`, `Required check selector.kind`, `Required check selector.provider-specific identity`.
- [X] T004 [P] Define immutable per-policy/ref snapshots and indexed, retention-aware evidence reads in models/ruleset/evaluation.go. Implement the definitions in [data-model.md](data-model.md) for `Evaluation.ID`, `Evaluation.operation/attempt ID`, `Evaluation.timestamp`, `Evaluation.repository and original owner`, `Evaluation.ref and kind`, `Evaluation.old and new OIDs`, `Evaluation.operation`, `Evaluation.actor kind and stable ID`, `Evaluation.ruleset ID`, `Evaluation.name`, `Evaluation.revision`, `Evaluation.mode`, `Evaluation.outcome`, `Evaluation.matched bypass entry or request ID`, `Evaluation.reviewer identity for grants`, `Rule evidence.evaluation ID`, `Rule evidence.rule ID`, `Rule evidence.rule kind`, `Rule evidence.decision`, `Rule evidence.failing OIDs`, `Rule evidence.observed and required approvals or check references`, `Rule evidence.applicable findings`, `Rule evidence.verified key identity and fingerprint or instance identity`, `Rule evidence.signature state`, `Rule evidence.declared author`, `Rule evidence.committer`.
- [X] T005 Register the additive schema in modelmigration/migrations.go and modelmigration/v1_27/v343.go. Extend this migration with each subsequent story’s tables and indexes. Verify upgrade from the previous schema with empty policy tables in modelmigration/v1_27/v343_test.go.
- [X] T006 Carry authenticated principal, credential kind/ID, effective repository access, quarantine environment, operation ID and server PR context through cmd/hook.go and routers/private/hook_pre_receive.go. Define the shared ref input and decision types in services/ruleset/evaluate.go.

## Phase 3: US1 — Apply one release policy across repositories (P1, MVP)

**Goal** — Let owners manage layered policy and enforce release review on every ref writer.

**Independent test** — Target two repositories and exclude sandbox-*. Compare Evaluate and Active direct pushes, then merge with one approval against inherited one-approval and local two-approval policies. Check the inherited settings card and reject a local API downgrade.

- [X] T007 [P] [US1] Exercise scope, token permissions, inherited reads, concurrent owner cap and CRUD responses from contracts/api-and-settings.md in tests/integration/api_ruleset_test.go.
- [X] T008 [P] [US1] Exercise the independent test plus SSH/HTTP, web edit, contents write, queued merge, tag creation/deletion, direct deletion, disabled/no-policy and legacy protections in tests/integration/git_push_test.go.
- [X] T009 [US1] Implement atomic revisioned CRUD, cap reservation/release and owner authorization in services/ruleset/policy.go. Validate rule parameters, custom regexes, current team/credential ownership and ref selectors. Default both scopes to Evaluate.
- [X] T010 [US1] Implement current-owner lookup and modules/glob selection in services/ruleset/target.go. Cover transfers, renamed default branch, namespace tokens and exclusion precedence. Skip Git object work for empty, disabled and unmatched policies.
- [X] T011 [US1] Evaluate all matching policies in services/ruleset/evaluate.go. Classify create/delete/non-fast-forward by object format, check PR provenance and approval minimum, and bind native statuses to publisher/context and Actions checks to workflow/job on the current head. Keep unresolved selectors unsatisfied.
- [X] T012 [US1] Resolve user, org team, repository admin and repo deploy key/token bypasses against current access in services/ruleset/actor.go. Skip only the matched policy and snapshot its authorization.
- [X] T013 [US1] Apply aggregate decisions before branch/tag mutations in routers/private/hook_pre_receive.go and services/repository/branch.go. Preserve legacy restrictions, evaluate every updated ref, persist rejections independently of ref transactions, and give Git a policy/rule explanation and blocked-push link. Evaluate-only failures surface in Insights.
- [X] T014 [US1] Use the same decision service in services/pull/check.go and services/pull/merge.go. Revalidate source head, base and expected old ref at final write for every merge strategy. Keep previews free of duplicate history.
- [X] T015 [US1] Expose policy CRUD and reader projections through modules/structs/ruleset.go, routers/api/v1/repo/ruleset.go, routers/api/v1/org/ruleset.go and routers/api/v1/api.go. Apply the contract’s scope, status, visibility, pagination and inheritance rules.
- [X] T016 [US1] Wire owner settings, shared editor, reader routes and inherited cards in routers/web/web.go, templates/repo/settings/rulesets.tmpl and templates/org/settings/rulesets.tmpl. Include target, rule, bypass and reviewer selection, localized labels in options/locale/locale_en-US.json, and CSRF on writes.
- [X] T017 [US1] Expose a basic masked repository decision timeline in templates/repo/ruleset_insights.tmpl and routers/web/repo/ruleset.go so owners can inspect Evaluate results before activation. Cover the owner settings journey in tests/e2e/ruleset-settings.test.ts.

## Phase 4: US2 — Catch a credential before the branch changes (P1)

**Goal** — Inspect every introduced commit and give the pusher a private recovery path.

**Independent test** — Push a synthetic token added then removed. Confirm the old tip, masked Git location and private introducing commit. Confirm another reader cannot open the link, then correct the introducing commit and retry.

- [X] T018 [P] [US2] Cover all 40 detector samples, custom-only, root/merge additions, binary and both sides of the inclusive size boundary in services/ruleset/scan_test.go.
- [X] T019 [P] [US2] Exercise real quarantine rejection, corrected retry and the private detail REST contract in tests/integration/ruleset_block_test.go. Cover owner versus original pusher access in tests/e2e/ruleset-block.test.ts.
- [X] T020 [US2] Implement quarantine-aware commit walks and first-parent added-line diffs in modules/git/ruleset_diff.go per research.md. Handle creates, forced updates, annotated and noncommit tags, empty-tree roots, actual postimage size and per-receive reuse.
- [X] T021 [US2] Add registered GPG/SSH and instance-key signer evidence in services/asymkey/commit.go and consume it in services/ruleset/signature.go. Exercise valid, unsigned, invalid, unknown and differing-email cases in services/asymkey/ruleset_test.go.
- [X] T022 [US2] Implement the 40 family detectors, validated custom patterns and bounded text scanning in services/ruleset/scan.go. Attach signature and secret decisions to each affected ref in services/ruleset/evaluate.go.
- [X] T023 [US2] Persist masked findings and separate encrypted exact matches before rejection in models/ruleset/finding.go. Save shared evidence alone for simulations. Implement the definitions in [data-model.md](data-model.md) for `Finding.ID`, `Finding.evaluation and rule IDs`, `Finding.detector type`, `Finding.commit OID`, `Finding.repository-relative path`, `Finding.one-based line`, `Finding.masked display`, `Private finding.finding ID`, `Private finding.encrypted exact matched text`.
- [X] T024 [US2] Render rule, path, line and recovery link in routers/private/hook_pre_receive.go. Serve exact findings with no-store only to the authenticated original pusher with current access in routers/api/v1/repo/ruleset.go, routers/web/repo/ruleset.go and templates/repo/blocked_push.tmpl. Apply retention to both views.

## Phase 5: US3 — Approve a temporary exception (P2)

**Goal** — Let the pusher request review and use an attributable time-limited decision.

**Independent test** — Submit by page, REST and push option. Check reviewer mail and inbox, deny and retry, then approve a fresh request and retry twice after rebase. Reject another actor/ref, concurrent second decision and retries at expiry.

- [X] T025 [P] [US3] Test idempotent submissions, decision races, current membership and exact seven-day and 24-hour boundaries with a controlled clock in services/ruleset/request_test.go.
- [X] T026 [P] [US3] Exercise REST authorization, three submission paths, notification recipients and redaction, repeated rebased uses and decision history in tests/integration/ruleset_request_test.go.
- [X] T027 [US3] Implement indexed request records and a transactional submit/decide service in models/ruleset/request.go and services/ruleset/request.go. Derive scope from the retained Active rejection, sanitize reason/comment, snapshot safe finding location and enforce all data-model.md review lifecycle guards. Implement the definitions in [data-model.md](data-model.md) for `Bypass request.ID`, `Bypass request.blocking evaluation ID`, `Bypass request.ruleset ID`, `Bypass request.repository ID`, `Bypass request.full branch ref`, `Bypass request.authenticated requester`, `Bypass request.reason`, `Bypass request.submission time`, `Bypass request.decision state`, `Bypass request.reviewer`, `Bypass request.optional comment`, `Bypass request.decision time`, `Bypass request.grant deadline`.
- [X] T028 [US3] Check approved grants at push authorization in services/ruleset/evaluate.go. Match current writer, ruleset, repository and full branch on each use and record the request and reviewer in evidence.
- [X] T029 [US3] Add submit/list/detail/decision endpoints, reviewer controls and request history in routers/api/v1/repo/ruleset.go, routers/web/repo/ruleset.go, templates/repo/blocked_push.tmpl and templates/repo/ruleset_requests.tmpl. Route ruleset.bypass-reason through cmd/hook.go and routers/private/hook_pre_receive.go for each eligible blocked policy without accepting the push.
- [X] T030 [US3] Implement durable recipient/event deduplication and post-commit inbox and email fan-out using models/activities/notification.go, services/notify/ruleset.go, services/uinotification/ruleset.go and services/mailer/ruleset.go. Include masked context on submission and the outcome, comment and applicable retry deadline on decision.

## Phase 6: US4 — Release with the workflow token (P2)

**Goal** — Attribute automatic-token exceptions to the release workflow and its policy.

**Independent test** — Push a release tag and branch update with a writable automatic token. Check the named bypass on each. Add a second unexempted Active policy and verify rejection. Verify a read-only token cannot write.

- [X] T031 [P] [US4] Exercise branch/tag release, read-only and wrong-repository credentials and layered enforcement in tests/integration/ruleset_actions_test.go.
- [X] T032 [P] [US4] Expose the automatic-token entry and its Gitea Actions attribution in templates/repo/settings/rulesets.tmpl and options/locale/locale_en-US.json for both settings scopes through the shared editor.
- [X] T033 [US4] Resolve the authenticated Actions task/run and repository from models/user/user_extdata.go in services/ruleset/actor.go. Connect the explicit selector to policy validation and evidence for pushes and merges, preserving effective token permissions.

## Phase 7: US5 — Require an external policy decision (P2)

**Goal** — Gate merges on the selected external service and current source head.

**Independent test** — Test the connection, get success on a fork PR, change its head, and verify a same-name status cannot unblock it. Complete the new delivery. Replace an inherited registration and require owner rebinding.

- [X] T034 [P] [US5] Cover registration, bindings, admin test and signed completion status/error contracts, fork heads and stale/replaced sources in tests/integration/api_ruleset_check_test.go.
- [X] T035 [P] [US5] Exercise the protocol’s destination/proxy checks, redirects, timeouts, retry classification, response bounds and public diagnostic redaction with local fixtures in services/ruleset/delivery_test.go.
- [X] T036 [US5] Persist registration secrets with the instance encryption facility and implement owner-approved bindings and invalidation in models/ruleset/check.go. Implement the definitions in [data-model.md](data-model.md) for `External check registration.immutable registration ID`, `External check registration.repository ID`, `External check registration.unique name in repository`, `External check registration.service URL`, `External check registration.secret ciphertext`, `External check registration.configuration revision`, `Organization service binding.organization rule ID`, `Organization service binding.repository ID`, `Organization service binding.registration ID and approved revision`, `Organization service binding.approving owner and time`.
- [X] T037 [US5] Implement durable enqueue, retry scheduling and authoritative generation transitions in models/ruleset/delivery.go. Deduplicate shared selections per event. Implement the definitions in [data-model.md](data-model.md) for `Check delivery and result.delivery ID`, `Check delivery and result.repository`, `Check delivery and result.ref`, `Check delivery and result.old and proposed OIDs`, `Check delivery and result.PR ID if any`, `Check delivery and result.actor`, `Check delivery and result.registration and revision`, `Check delivery and result.event generation`, `Check delivery and result.attempts`, `Check delivery and result.state`, `Check delivery and result.next attempt time`, `Check delivery and result.public description`, `Check delivery and result.safe details URL`, `Check delivery and result.timestamps`, `Commit status projection.repository ID`, `Commit status projection.proposed OID`, `Commit status projection.external result ID`, `Commit status projection.corresponding Gitea status ID`.
- [X] T038 [US5] Implement the shared sample/live signed JSON client and queue worker in services/ruleset/delivery.go following contracts/external-checks.md for exact payload, redirect, retry, bounded admin preview and allowlisted public result handling.
- [X] T039 [US5] Schedule targeted push and PR-head deliveries in routers/private/hook_pre_receive.go and services/pull/update.go. Publish ruleset/<name> status for proposed commits, handle deletion without status, and consult the latest selected service revision, binding, event and actual source head in services/ruleset/evaluate.go.
- [X] T040 [US5] Wire registration, removal, test, binding PUT/DELETE and callback routes in routers/api/v1/api.go, routers/api/v1/repo/ruleset_check.go and routers/api/v1/org/ruleset.go. Verify signed callback bytes in constant time, enforce open delivery identity and handle identical or conflicting final retries per contract.
- [X] T041 [US5] Provide admin registration/test controls and owner binding approval in templates/repo/settings/ruleset_checks.tmpl, templates/org/settings/rulesets.tmpl and routers/web/web.go. Present safe public failure details in PR checks and Insights, keeping test output admin-only.

## Phase 8: US6 — Explain a decision to an auditor (P2)

**Goal** — Let readers trace decisions within current repository visibility.

**Independent test** — Compare a failure and approved retry across repository and organization timelines using all four filters. Verify reviewer attribution, anonymous public masking, and restricted private access in both results and totals.

- [X] T042 [P] [US6] Test reader REST and web projection parity, filters, expiry, paging totals and visibility changes in tests/integration/ruleset_insights_test.go.
- [X] T043 [US6] Build shared filterable read queries in models/ruleset/insights.go. Apply current code-read access and organization scope before counting/paging, sort by time and ID, and resolve retained evaluation/request links.
- [X] T044 [US6] Expose organization and repository evaluation and request lists and repository details in routers/api/v1/repo/ruleset.go and routers/api/v1/org/ruleset.go per contracts/api-and-settings.md. Return masked evidence, signer/author/committer, check identities and actor/decision attribution.
- [X] T045 [US6] Wire reader navigation, four filters, linked request decisions and safe rule-level drill-down in routers/web/web.go, templates/org/ruleset_insights.tmpl and templates/repo/ruleset_insights.tmpl. Support public anonymous repository readers and visibility-scoped member aggregates.

## Phase 9: Polish and cross-cutting concerns

- [X] T046 Track corrected and approved resolutions only after confirmed ref movement in routers/private/hook_post_receive.go and services/repository/branch.go. Atomically deduplicate in models/ruleset/resolution.go. Implement the definitions in [data-model.md](data-model.md) for `Resolved block.unique rejection evaluation ID`, `Resolved block.accepted update identity`, `Resolved block.resolution time and kind`.
- [X] T047 Expire all evidence reads at the deadline and batch-purge dependent records in services/cron/tasks_basic.go. Cascade repository cleanup in services/repository/delete.go and retire deleted policy grants while preserving retained historical attribution and independent request history.
- [X] T048 Emit committed scoped audit events for policy CRUD, reviewer decisions and registration changes in services/audit/ruleset.go. Implement finite-label metrics in modules/metrics/collector.go and adoption/resolution aggregates in models/ruleset/report.go using the denominators and milestones in research.md and spec.md.
- [X] T049 Document policy layering, exceptions, checks, privacy and operator defaults alongside custom/conf/app.example.ini. Prepare the user guide and companion config cheat-sheet change through the external documentation workflow in docs/development.md.
- [X] T050 Run make fmt, generate-swagger and swagger-validate for templates/swagger/v1-swagger.generated.json and templates/swagger/v1-openapi3.generated.json. Run applicable Go, template and frontend linters and focused tests, then backend, integration, migration and supported-database suites per specs/001-rulesets-push-protection/quickstart.md.
- [ ] T051 Validate SC-001–005 using specs/001-rulesets-push-protection/quickstart.md: stage with Ostara and Lumen on February 22, verify owner and contributor flows without admin help, capture correction and authorization evidence before March 15 freeze, and schedule the 90-day adoption measurement from April 20 target GA.

## Dependencies and parallel execution

Setup → foundation → US1. Within the foundation, T002–T004 can run together. US1 establishes the management and decision paths. US2, US4 and US5 then extend those paths independently. US3 requires retained US2 rejections. US6 can start with US1 snapshots and seeded evidence, and its full acceptance gate requires US3 decision history. Finish polish after integrating all six stories. Serialize edits to shared evaluator, router, migration and template files across stories.

| Story | Parallel example |
| --- | --- |
| US1 | Write CRUD contract tests alongside real ref-writer scenarios. |
| US2 | Write scanner boundary tests alongside quarantine and access tests. |
| US3 | Write clock/race service tests alongside end-to-end request tests. |
| US4 | Write automatic-token integration tests alongside shared selector UI work. |
| US5 | Write management/callback contract tests alongside transport fixture tests. |
| US6 | Write reader contract tests alongside the visibility-scoped model queries using seeded evaluations and requests. |

## Implementation strategy

Use setup, foundation and US1 as the first demonstrable increment. Validate inheritance, simulated failures and local tightening before activating release policy. Add US2 next for the second P1 outcome. Validate each P2 story with its independent test, then run the shared upgrade, retention, observability and staging gates. Track post-GA adoption on its own measurement schedule.


Implementation note: the checkout already registers migrations 343–369. The additive ruleset migration is registered as 370 under modelmigration/v29 so deployed version numbers keep their meaning.

The companion documentation patch targets the next-release English user guide and config cheat sheet. The planned February 22 pilot, March 15 freeze, April 20 GA, and July 19 adoption readout are external release milestones. No pilot results or adoption figures have been recorded in this checkout.

Local verification passed the build, backend and migration suites, all 12 SQLite integration shards, the focused ruleset tests on all four database engines, and both browser scenarios on Chromium, Firefox, and WebKit. The PostgreSQL, MySQL, and SQL Server feature tests used local file storage and indexing. Both generated API descriptions were regenerated and checked for reproducibility.
