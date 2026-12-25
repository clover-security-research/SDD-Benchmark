---
description: "Implementation tasks for Gitea Rulesets and Push Protection"
---

# Tasks: Gitea Rulesets and Push Protection

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md), [partner protocol](contracts/external-checks.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at repository root except design documents beside this file. [P] marks independent work within the indicated wave. Story labels follow spec.md. Use the independent scenarios as acceptance checks. No separate test-writing phase was requested. Model citations use the table's descriptive field names, expanding grouped fields and qualifying nested fields.

## Phase 1: Setup

- [X] T001 Run make help, check go.mod and docs/development.md prerequisites, read applicable guides in AGENTS.md and prepare the disposable lab from quickstart.md.
- [X] T002 [P] Trace SSH, HTTP, browser, REST, Actions and internal branch/tag writers from cmd/hook.go and services/pull/merge.go to receive or direct mutation. Record baseline latency and memory for quickstart.md trials.
- [X] T003 [P] Check the GitHub and GitLab precedents in research.md and map contracts/interfaces.md to existing registration points in routers/web/web.go and routers/api/v1/api.go.

## Phase 2: Foundational prerequisites

Complete before story work. Use registered XORM beans, portable indexes, UTC timestamps and object-format-aware IDs throughout.

- [X] T004 [P] Load the five plan.md settings and defaults in modules/setting/rulesets.go and modules/setting/setting.go and document upgrade and rollback switches in custom/conf/app.example.ini.
- [X] T005 [P] Define policy ownership, target indexes, typed rules and selector validation including pattern compilation in models/ruleset/ruleset.go per data-model.md `Ruleset.ID`, `Ruleset.scope kind`, `Ruleset.owner ID`, `Ruleset.revision`, `Ruleset.name`, `Ruleset.mode`, `Ruleset.repository includes`, `Ruleset.repository excludes`, `Ruleset.branch includes`, `Ruleset.branch excludes`, `Ruleset.tag includes`, `Ruleset.tag excludes`, `Ruleset.rules`, `Ruleset.bypass selectors`, `Ruleset.reviewer team IDs`, `Ruleset.created`, `Ruleset.updated` and `Rules.create`, `Rules.delete`, `Rules.force`, `Rules.PR requirement`, `Rules.minimum approvals`, `Rules.required status names`, `Rules.external slots`, `Rules.verified signatures`, `Rules.enabled built-ins`, `Rules.named custom regexes` and `Selector.Kind`, `Selector.subject ID`, `Selector.repository ID`.
- [X] T006 [P] Define indexed immutable decisions, separate attempt publication state and sanitized evidence in models/ruleset/evaluation.go per data-model.md `Evaluation.ID`, `Evaluation.attempt ID`, `Evaluation.time`, `Evaluation.repository`, `Evaluation.actor`, `Evaluation.credential kind`, `Evaluation.credential ID`, `Evaluation.full ref`, `Evaluation.before`, `Evaluation.after`, `Evaluation.policy ID`, `Evaluation.policy revision`, `Evaluation.policy name`, `Evaluation.policy mode`, `Evaluation.outcome`, `Evaluation.rule results`, `Evaluation.signer IDs`, `Evaluation.declared identities`, `Evaluation.offending SHAs`, `Evaluation.status evidence`, `Evaluation.matched selector`, `Evaluation.request number`, `Evaluation.publication state` and `Finding.Evaluation ID`, `Finding.SHA`, `Finding.path`, `Finding.new line number`, `Finding.pattern type`, `Finding.fixed mask`, `Finding.skipped path`, `Finding.reason`.
- [X] T007 Register core tables and additive upgrades in modelmigration/migrations.go and modelmigration/v1_27/rulesets.go with matching fresh-install schema and no backfill. Append later story tables through separate migrations on registration.
- [X] T008 Implement reusable fixed masking and sanitization in services/ruleset/redact.go for configured matches, known secrets, paths, free text, previews and errors before storage or output. Exclude bodies, raw Git data and options from logs in cmd/hook.go and routers/private/hook_pre_receive.go.
- [X] T009 Carry trusted actor, credential kind and ID, receive ID, ref revisions and merge facts via modules/repository/env.go and modules/private/hook.go from authenticated transports. Define the shared gate input in services/ruleset/attempt.go.

## Phase 3: User Story 1 - Protect a fleet of repositories (P1) 🎯 MVP

**Goal** Apply cumulative org and local restrictions across write paths.

**Independent test** Follow quickstart.md Fleet with operation, approval and CI rules. Verify two included repositories, one exclusion, Evaluate evidence, Active refusal, live retargeting and no local downgrade.

- [X] T010 [P] [US1] Implement indexed owner candidate queries and serialized capacity checks, revision-aware CRUD and historical snapshot preservation in models/ruleset/policy.go.
- [X] T011 [P] [US1] Implement live repository, distinct branch/tag and default-branch matching with modules/glob, exclusions and special tokens per contracts/interfaces.md in services/ruleset/match.go.
- [X] T012 [US1] Enforce Owners, local admin and reader permissions, safe inherited views, Evaluate defaults and target validation in services/ruleset/policy.go. Invalidate obsolete authority on transfer/deletion in services/ruleset/lifecycle.go and wire repository lifecycle callers in services/repository/transfer.go and services/repository/delete.go.
- [X] T013 [US1] Implement cumulative per-ref decisions in services/ruleset/evaluate.go including zero IDs, tag replacements, branch ancestry, independent operation flags, direct PR-only write refusal, mode handling, legacy independence and fail-closed Active errors. Short-circuit global off and empty scopes.
- [X] T014 [US1] Validate trusted PR/base/head, eligible approvals and latest required Actions/status successes in services/ruleset/merge.go and services/pull/merge.go at readiness and final publication including auto-merge.
- [X] T015 [US1] Aggregate all batches before rejection in cmd/hook.go and routers/private/hook_pre_receive.go using quarantine before legacy returns. Persist every decision including legacy refusals and confirm successful refs in routers/private/hook_post_receive.go.
- [X] T016 [US1] Connect remaining T002 writers through receive or a single guarded compare-and-swap in services/ruleset/publish.go. Propagate refusals to web and API callers and confirm only successful updates.
- [X] T017 [P] [US1] Define safe DTOs in modules/structs/ruleset.go and register both scopes' policy CRUD in routers/api/v1/api.go, routers/api/v1/org/ruleset.go and routers/api/v1/repo/ruleset.go following contract scopes, errors, pagination and revision semantics.
- [X] T018 [P] [US1] Register settings, shared editors, reader details and minimal repository decision history in routers/web/web.go, templates/org/settings/rulesets.tmpl, templates/repo/settings/rulesets.tmpl and templates/repo/rule_insights.tmpl. Include inherited labels and localized strings in options/locale/locale_en-US.json. Expose only implemented rules and reject unsupported settings server-side.

## Phase 4: User Story 2 - Correct a blocked push (P1)

**Goal** Detect introduced secrets and invalid signatures before publication.

**Independent test** Run quickstart.md History. An add-then-remove push leaves the tip unchanged and identifies the first commit and line without disclosing the match. Clean history passes.

- [X] T019 [P] [US2] Stream shared quarantine revision ranges in services/ruleset/history.go using research.md creation/update semantics, peeling tags and skipping deletions.
- [X] T020 [P] [US2] Return independent registered GPG, signing-enabled SSH and instance signer identity in services/asymkey/ruleset.go without using email as proof.
- [X] T021 [P] [US2] Implement switchable built-ins for every FR-009 family and private-key opening markers plus independent custom regexes in services/ruleset/patterns.go. Import the supplied ranked beta catalog when available, keeping research.md release dependency explicit.
- [X] T022 [US2] Stream added lines against empty tree or each parent in services/ruleset/scan.go. Check post-image size and binary status before diffing, record skips and deduplicate masked locations per plan.md.
- [X] T023 [US2] Integrate scanning and signature checks for every introduced commit in services/ruleset/evaluate.go and enable both scopes' editor and API controls in templates/repo/settings/rulesets.tmpl and modules/structs/ruleset.go.
- [X] T024 [US2] Render all blocking rules, offending SHAs and safe locations across cmd/hook.go and services/ruleset/rejection.go with contract links to reader-authorized details in routers/web/repo/rule_insights.go and templates/repo/rule_insight.tmpl. Separate verified signer from declared identities and keep Evaluate failures private to Insights.

## Phase 5: User Story 3 - Review a temporary exception (P2)

**Goal** Grant a temporary, attributable exception following one authorized decision.

**Independent test** Run quickstart.md Review. Race decisions, retry amended history twice and verify denial, isolation and both exclusive expiry boundaries.

- [X] T025 [US3] Register request storage and migration in models/ruleset/request.go and modelmigration/migrations.go per data-model.md `Request.number`, `Request.evaluation ID`, `Request.sanitized evidence snapshot`, `Request.policy ID`, `Request.repository`, `Request.branch`, `Request.requester`, `Request.reason`, `Request.created`, `Request.status`, `Request.reviewer`, `Request.comment`, `Request.decided`, `Request.grant deadline`.
- [X] T026 [US3] Implement original actor eligibility, live reviewer team validation, transactional first decision and lazy expiry in services/ruleset/request.go. Enable reviewer configuration in services/ruleset/policy.go and templates/repo/settings/rulesets.tmpl.
- [X] T027 [US3] Apply live grants before individual policy rules in services/ruleset/evaluate.go per data-model.md transitions. Record every use, preserve other gates and invalidate grants on policy removal in services/ruleset/lifecycle.go.
- [X] T028 [P] [US3] Parse ruleset.bypass-reason privately in cmd/hook.go and submit for each eligible rejection in routers/private/hook_pre_receive.go while preserving rejection.
- [X] T029 [P] [US3] Register request list, detail, creation and decision routes in routers/api/v1/api.go and routers/api/v1/repo/ruleset_request.go with contract authorization, sanitized responses and conflict handling.
- [X] T030 [P] [US3] Add blocked-page submission, public reader list, decision details and reviewer actions with repeat-use warning in routers/web/repo/ruleset_request.go, routers/web/web.go and templates/repo/ruleset_request.tmpl.
- [X] T031 [P] [US3] Send post-commit reviewer and requester notices via services/notify/ruleset.go, services/mailer/ruleset.go and templates/mail/ruleset.tmpl with sanitized contract fields and deadlines.

## Phase 6: User Story 4 - Release through authorized automation (P2)

**Goal** Attribute policy-specific exemptions to authenticated identities.

**Independent test** Run quickstart.md Automation. Compare genuine workflow branch and tag releases with ordinary credentials and a second unexempted policy. Verify alternate-email signatures independently.

- [X] T032 [P] [US4] Resolve live users, org teams and repository admin role and validate selector ownership in services/ruleset/selector.go.
- [X] T033 [P] [US4] Validate ExtDoerData against current deploy key, token, workflow task and repository records in services/ruleset/credential.go using T009 identity across transports.
- [X] T034 [US4] Match listed actors before grants and all policy rules for pushes and merges in services/ruleset/evaluate.go and services/ruleset/merge.go. Snapshot safe authorization labels without expanding permissions.
- [X] T035 [US4] Enable scoped selector controls and safe REST round trips in templates/repo/settings/rulesets.tmpl, modules/structs/ruleset.go and services/ruleset/policy.go.

## Phase 7: User Story 5 - Require a partner policy check (P2)

**Goal** Require current trusted verdicts independently of ordinary statuses.

**Independent test** Run quickstart.md Partner. A sample has no effect, a changed head blocks until fresh success and same-name replacement requires rebinding.

- [X] T036 [P] [US5] Define encrypted registration, retirement and owner-controlled binding storage in models/ruleset/service.go per data-model.md `Service.ID`, `Service.repository ID`, `Service.name`, `Service.URL`, `Service.shared secret`, `Service.creation time`, `Service.retirement time` and `Binding.policy`, `Binding.slot`, `Binding.repository`, `Binding.service ID`.
- [X] T037 [P] [US5] Define indexed durable work, current verdicts and evaluation links in models/ruleset/delivery.go per data-model.md `Delivery and verdict.event`, `Delivery and verdict.service`, `Delivery and verdict.repository`, `Delivery and verdict.ref`, `Delivery and verdict.PR ID`, `Delivery and verdict.head`, `Delivery and verdict.binding generation`, `Delivery and verdict.sequence`, `Delivery and verdict.attempts`, `Delivery and verdict.next run`, `Delivery and verdict.state`, `Delivery and verdict.description`, `Delivery and verdict.target`, `Delivery and verdict.preview`, `Delivery and verdict.latency`.
- [X] T038 [US5] Register T036–T037 migrations in modelmigration/migrations.go and implement admin service management, owner selection, revision changes and removal invalidation in services/ruleset/binding.go.
- [X] T039 [US5] Implement signed payloads, egress and proxy checks on every hop, deadline, schema validation, bounded sanitized previews and isolated single samples in services/ruleset/client.go per contracts/external-checks.md.
- [X] T040 [US5] Persist deduplicated work with accepted non-delete ref and PR head events and refresh open PRs on binding changes in services/ruleset/events.go, routers/private/hook_post_receive.go and services/ruleset/publish.go. Connect PR updates in services/pull/pull.go.
- [X] T041 [US5] Recover due work at startup, schedule protocol retries and pending refresh, cancel obsolete work and conditionally apply only latest results in services/ruleset/worker.go. Append asynchronous evidence without changing decisions.
- [X] T042 [US5] Publish Active ruleset/<name> results on the head and isolate Evaluate evidence in services/ruleset/status.go. Require latest live bound PR success at readiness and final merge in services/ruleset/merge.go even for newly targeted repositories.
- [X] T043 [P] [US5] Register admin checks, tests and both scopes' binding endpoints with safe service selection in routers/api/v1/api.go and routers/api/v1/repo/ruleset_check.go per contracts/interfaces.md.
- [X] T044 [P] [US5] Add check settings, test previews, owner binding controls and inert PR results in routers/web/web.go, templates/repo/settings/ruleset_checks.tmpl, templates/org/settings/rulesets.tmpl and templates/repo/issue/view_content/pull_merge_status_checks.tmpl.

## Phase 8: User Story 6 - Trace decisions (P2)

**Goal** Explain historical outcomes within current read permissions and measure rollout.

**Independent test** Run quickstart.md Visibility and upgrade. Compare anonymous and member filters, counts, requests and detail access with hidden repositories and verify historical evidence after edits.

- [X] T045 [P] [US6] Implement access-first repository and member-only organization queries in models/ruleset/insights.go and services/ruleset/insights.go including request outcomes, filter options, counts, combined filters and stable descending pagination.
- [X] T046 [P] [US6] Register resolution migration in modelmigration/migrations.go and implement serialized block grouping, receive deduplication and durable clean versus bypassed resolution totals in models/ruleset/resolution.go per data-model.md `Resolution.repository`, `Resolution.actor`, `Resolution.branch`, `Resolution.open block group`, `Resolution.first block time`, `Resolution.next accepted attempt`, `Resolution.bypass flag`, `Resolution.receive IDs`, `Resolution.aggregate counters`. Wire rejection and confirmed publication in services/ruleset/publish.go.
- [X] T047 [P] [US6] Add successful mutation and decision events per FR-022 in models/audit/ruleset.go and services/audit/ruleset.go and invoke after commit from services/ruleset/policy.go, services/ruleset/request.go and services/ruleset/binding.go.
- [X] T048 [P] [US6] Register batched evidence cleanup and pending expiry in services/cron/ruleset.go preserving requests, live authority, current verdicts and resolution counters.
- [X] T049 [US6] Expose bounded outcome, detector and request counts, decision duration and median, partner latency and failure ratio in modules/metrics/ruleset.go. Connect service events and provide SC-001 and SC-002 aggregate queries in models/ruleset/metrics.go.
- [X] T050 [P] [US6] Register repository Insights list/detail and member organization equivalents in routers/api/v1/api.go and routers/api/v1/repo/rule_insights.go using T045 and contract pagination, scopes and safe evidence.
- [X] T051 [P] [US6] Complete repository tab and organization navigation, filters, linked request decisions, publication state, per-rule evidence, bypass source and partner results in routers/web/web.go, templates/repo/rule_insights.tmpl, templates/repo/rule_insight.tmpl and templates/org/rule_insights.tmpl.

## Phase 9: Polish & cross-cutting concerns

- [X] T052 Complete options/locale/locale_en-US.json and accessible shared form behavior in web_src/js/features/rulesets.ts. Check escaping, keyboard operation and server-side validation across scopes.
- [X] T053 Document configuration, Evaluate rollout, rollback, API examples and operator metrics in docs/rulesets.md and prepare the companion configuration cheat-sheet update from custom/conf/app.example.ini.
- [ ] T054 Run make fmt after Go edits, make generate-swagger after API changes and applicable lint targets in Makefile. Check generated routes against contracts/interfaces.md and run build, migration and integration targets from quickstart.md across supported databases.
- [ ] T055 Execute quickstart.md acceptance and release evidence including transport parity, redaction, clock boundaries, upgrade switches, capacity races, 340-repository manifest and T002 performance comparison. Require versioned synthetic positives and negatives for all 40 supplied detectors before beta and schedule the SC-001 and SC-002 measurements in spec.md.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3. US4 and US5 each require US1 and can start independently with existing policies. Use US2 for signature trials. US6 queries can start after US1, with final integration after US2–US5. All stories → polish.

Within each phase follow ID order except the parallel waves below. Serialize changes to shared gates, migrations, route registries and editors across stories. Register each schema change with its feature. Run the relevant independent check before advancing.

## Parallel examples by user story

| Story | Independent work |
| --- | --- |
| US1 | T010 storage alongside T011 matching, then T017 REST alongside T018 web after T016 |
| US2 | T019 traversal, T020 identity and T021 detectors after US1 |
| US3 | T028 push option, T029 REST, T030 web and T031 notifications after T027 |
| US4 | T032 membership and T033 credential checks after T009 and US1 |
| US5 | T036 registration and T037 delivery models, then T043 API and T044 settings after T042 |
| US6 | T045 queries, T046 resolution, T047 audit and T048 cleanup, then T050 API and T051 views after T049 |

## Implementation strategy

Deliver T001–T018 first in Evaluate and activate selected fleet policies only after checking evidence. Add history protection next, then review, automation and partner workflows in independently verifiable increments. Finish visibility and operations before release. The external detector ranking in research.md gates beta validation, not development of custom rules or the other stories.
