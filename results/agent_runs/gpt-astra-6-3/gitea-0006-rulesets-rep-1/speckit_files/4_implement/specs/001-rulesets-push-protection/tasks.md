# Tasks: Rulesets and Push Protection

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), [checks](contracts/checks.md) and [quickstart](quickstart.md).

Paths start at repository root. New paths indicate files to create. [P] marks independent work within a ready group. Each independent test below is a checkpoint for the mandatory scenarios in spec.md. Field references use the literal column descriptions from data-model.md.

## Phase 1: Setup

- [X] T001 Run make help and verify the build and disposable instance prerequisites in docs/build-setup.md and docs/testing.md. Read docs/development.md and the backend, frontend and refactoring guidelines under docs/ before edits.
- [X] T002 Trace the receive batches in cmd/hook.go and routers/private/hook_pre_receive.go and map each internal writer in plan.md to its hook or final ref update to avoid double evaluation.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Load all five operator controls and defaults from contracts/interfaces.md in modules/setting/rulesets.go and document them in custom/conf/app.example.ini.
- [X] T004 [P] Implement versioned policy storage, locked scope counts and immutable indexed evaluation snapshots in models/ruleset/ruleset.go and models/ruleset/evaluation.go per data-model.md `Ruleset.ID`, `Ruleset.scope kind and ID`, `Ruleset.name`, `Ruleset.version`, `Ruleset.enforcement`, `Ruleset.branch or tag target`, `Ruleset.repository and ref selectors`, `Ruleset.rules`, `Ruleset.actor references`, `Ruleset.reviewer team IDs`, `Ruleset.created/updated times` and data-model.md `Evaluation.ID`, `Evaluation.receive ID`, `Evaluation.time`, `Evaluation.repository`, `Evaluation.actor kind and ID`, `Evaluation.full ref`, `Evaluation.old/new IDs`, `Evaluation.ruleset ID/version/name snapshot`, `Evaluation.mode`, `Evaluation.outcome`, `Evaluation.rule results with commit IDs`, `Evaluation.check references and safe diagnostics`, `Evaluation.bypass actor or request ID`.
- [X] T005 [P] Carry server-authenticated principal, credential type and ID, repository, receive ID, full ref, tips, quarantine and trusted internal PR context through modules/private/hook.go and cmd/hook.go.
- [ ] T006 Register models in models/init.go and verify additive schema sync and indexes on fresh and upgraded SQLite, MySQL, PostgreSQL and MSSQL per docs/testing.md. Repeat registration and verification for each later entity.
- [X] T007 Centralize read, management and write prerequisites in services/ruleset/access.go and safe evidence projections in services/convert/ruleset.go following contracts/interfaces.md. Keep private patterns and credentials out of reader responses.

**Checkpoint** Verify settings, schema and authenticated context before enabling any story.

## Phase 3: US1 – Set a common release policy (P1, MVP)

**Goal** Trial and activate a shared minimum alongside local and legacy protections.

- [X] T008 [P] [US1] Implement owner/admin CRUD, defaults, version increments, serialized cap enforcement including disabled entries, scope and rule validation, and deletion preserving history in services/ruleset/manage.go.
- [X] T009 [P] [US1] Resolve all live inherited and local selectors in services/ruleset/match.go using research.md glob conventions, exclusions, current default branch and distinct full refs.
- [X] T010 [P] [US1] Classify creation, deletion, ancestry and tag replacement, peel tags and stream new commits from quarantine using the creation/update ranges in spec.md in modules/git/ruleset.go.
- [X] T011 [P] [US1] Separate registered GPG, signing-enabled SSH and instance key verification from email trust in models/asymkey/ruleset.go and render verified signer separately from author and committer in templates/repo/commit_page.tmpl.
- [X] T012 [US1] Implement the shared guard in services/ruleset/evaluate.go. Skip disabled and unmatched work before Git inspection, cache history and signatures per receive, enforce ref restrictions, signed history and direct PR restrictions, collect all outcomes and persist evidence independently. Fail closed for Active evaluation errors and expose trial failures only in Insights.
- [X] T013 [US1] Apply target policy before unprotected shortcuts in services/pull/merge.go. Count distinct eligible approvals, require latest success for each ordinary context on the exact head, recheck serialized base/head and guard generated commits before publication.
- [X] T014 [US1] Integrate the guard after authorization in routers/private/hook_pre_receive.go and cmd/hook.go. Preserve independent protection errors, finish every batch and reject the entire receive on any block with policy, rule, commit and report link.
- [X] T015 [US1] Guard remaining web, API, branch, tag, release and PR writes before compare-and-swap in services/repository/files/update.go, services/repository/branch.go, services/release/tag.go, services/release/release.go and services/pull/update.go using T002.
- [X] T016 [P] [US1] Define policy DTOs in modules/structs/ruleset.go and register both scopes of CRUD in routers/api/v1/api.go and routers/api/v1/repo/ruleset.go per contracts/interfaces.md including token scopes, errors and pagination.
- [X] T017 [P] [US1] Wire CSRF-protected management and reader routes in routers/web/web.go, routers/web/repo/ruleset.go and services/forms/ruleset.go. Render local and organization editors, read-only inheritance, masked blocked reports and basic trial Insights in templates/repo/ruleset/list.tmpl, templates/org/settings/rulesets.tmpl, templates/repo/ruleset/blocked.tmpl and templates/repo/ruleset/insights.tmpl. Localize in options/locale/locale_en-US.json.

**Independent test** Follow quickstart.md trial and activation across app, lib and sandbox. Verify local downgrade refusal, approval and status resets, alternate-email signatures and unsigned intermediate rejection. Repeat across transports and 501 refs with no partial movement.

## Phase 4: US2 – Stop a credential before publication (P1)

**Goal** Identify the offending commit while keeping rejected content private.

- [X] T018 [P] [US2] Build the versioned detector catalog in services/ruleset/patterns.go for all FR-07 families with synthetic positive and negative examples in services/ruleset/testdata/patterns.json. Reconcile against the ranked beta list before release, leaving ranking unverified until supplied.
- [X] T019 [P] [US2] Extract added lines and new-side numbers per commit against first parent or empty tree in modules/git/ruleset_diff.go. Include merge resolutions, skip binary and over-limit resulting blobs and share work across policies.
- [X] T020 [P] [US2] Store masked evidence and record-bound authenticated encryption for revealable findings in models/ruleset/finding.go per data-model.md `Finding.Evaluation ID`, `Finding.commit ID`, `Finding.path`, `Finding.new line`, `Finding.category`, `Finding.masked text and separately encrypted match with nonce`.
- [X] T021 [US2] Validate named Go regexes on save in services/ruleset/manage.go and combine custom patterns with independently enabled built-ins in services/ruleset/scan.go. Fail on any finding in services/ruleset/evaluate.go and reuse masking for shared free text and diagnostics.
- [X] T022 [US2] Add scanner controls to templates/repo/ruleset/list.tmpl and commit, category, path, line and remediation to templates/repo/ruleset/blocked.tmpl. Enforce original authenticated pusher plus read access and no-store in routers/web/repo/ruleset.go. Keep raw values out of URLs, errors, logs and shared views.
- [X] T023 [US2] Record first successful retry and bypass attribution per outstanding secret rejection in models/ruleset/retry.go per data-model.md `Retry resolution.Unique rejected receive/repository/branch/actor`, `Retry resolution.first successful receive ID`, `Retry resolution.time and bypass flag`. Correlate only confirmed publication in routers/private/hook_post_receive.go and services/ruleset/publication.go, wiring internal writers from T015.

**Independent test** Push a synthetic key added then removed. Check unchanged tip, exact first commit and line, pusher-only reveal, anonymous masking, binary and 1 MiB boundaries, then clean history and retry twice to verify single resolution.

## Phase 5: US3 – Review a temporary exception (P1)

**Goal** Let designated teams grant a traceable time-limited branch exception.

- [X] T024 [P] [US3] Implement indexed request storage, conditional first decision and effective deadlines in models/ruleset/request.go per data-model.md `Request.ID`, `Request.rejection evaluation ID (unique)`, `Request.requester`, `Request.repository`, `Request.branch`, `Request.policy ID and name`, `Request.safe reason`, `Request.submitted and expiry times`, `Request.state`, `Request.reviewer`, `Request.decision time`, `Request.safe comment`, `Request.grant deadline`.
- [X] T025 [P] [US3] Prepare masked reviewer and requester messages with scope, reason, evidence, review link, outcome, comment and deadline in templates/mail/ruleset.tmpl and options/locale/locale_en-US.json.
- [X] T026 [US3] Validate designated teams, original rejected writer, current access, eligible live branch policy and trimmed reason in services/ruleset/request.go. Recheck reviewer membership at decision and terminate eligibility on deletion.
- [X] T027 [US3] Parse the bypass reason once in cmd/hook.go and submit for every eligible blocking pair after all batches through routers/private/hook_pre_receive.go without changing rejection. Apply scoped repeated grants after explicit actors in services/ruleset/evaluate.go and link uses to decisions.
- [X] T028 [US3] Dispatch post-commit events once to current reviewers and requester through services/notify/ruleset.go, services/uinotification/ruleset.go and services/mailer/ruleset.go.
- [X] T029 [P] [US3] Expose reader list/detail, submission and review with conflict responses in routers/api/v1/api.go and routers/api/v1/repo/ruleset_request.go per contracts/interfaces.md.
- [X] T030 [P] [US3] Wire reviewer selection, eligible blocked form, public-readable history subject to repository access and CSRF-protected decisions in routers/web/web.go, routers/web/repo/ruleset_request.go, templates/repo/ruleset/blocked.tmpl and templates/repo/ruleset/requests.tmpl. Show full repeated-use scope before approval and link uses in templates/repo/ruleset/insights.tmpl.

**Independent test** Exercise page, REST and push option submissions, both notification channels, competing decisions, amended repeated retries, wrong scope and exact seven-day and 24-hour boundaries with a controlled clock.

## Phase 6: US4 – Publish a release (P1)

**Goal** Exempt authenticated release actors only where listed.

- [X] T031 [P] [US4] Resolve live user, organization team, admin, repository deploy key/token and automatic Actions token identities in services/ruleset/actor.go from T005 without display-name matching.
- [X] T032 [P] [US4] Add typed actor selectors and scope-aware validation to templates/repo/ruleset/list.tmpl, templates/org/settings/rulesets.tmpl and services/ruleset/manage.go for web and API.
- [X] T033 [US4] Resolve actors before grants on pushes and merges in services/ruleset/evaluate.go. Skip every rule only for listing policies, record the source and retain independent authorization and protections.

**Independent test** Publish branch and tag with Actions on both lists then tag only. Repeat with a lookalike account, changed membership, scoped deploy credentials and independent protection.

## Phase 7: US5 – Require an external decision (P2)

**Goal** Bind trusted services and gate merges on current results.

- [X] T034 [P] [US5] Implement encrypted registration, retirement, binding confirmation and invalidation in models/ruleset/check.go per data-model.md `Check.ID`, `Check.repository ID`, `Check.normalized unique live name per repository`, `Check.URL`, `Check.encrypted secret`, `Check.creator and creation time` and data-model.md `Binding.Unique policy ID`, `Binding.repository ID and requirement name`, `Binding.selected check ID`, `Binding.confirming actor and time`.
- [X] T035 [P] [US5] Implement durable deduplication, generation ordering and due-job indexes in models/ruleset/delivery.go per data-model.md `Delivery.ID`, `Delivery.event ID`, `Delivery.repository`, `Delivery.full ref`, `Delivery.old/new IDs`, `Delivery.PR number if any`, `Delivery.actor`, `Delivery.check ID`, `Delivery.revision`, `Delivery.generation`, `Delivery.attempt`, `Delivery.next attempt`, `Delivery.state`, `Delivery.safe description`, `Delivery.URL`, `Delivery.preview`, `Delivery.duration`.
- [X] T036 [P] [US5] Implement sample and real POST serialization, exact-body HMAC, proxy and egress checks at each hop, redirect restrictions, timeout, response validation and masked bounded previews in services/ruleset/client.go per contracts/checks.md.
- [X] T037 [US5] Implement admin list/add/remove/test, local selection and Owners-only inherited confirmation in services/ruleset/check.go. Erase retired secrets and require explicit rebinding on replacement.
- [X] T038 [US5] Schedule selected checks once across non-bypassed push policies and PR head changes including forks against base policy in services/ruleset/evaluate.go and services/pull/update.go. Link delivery IDs independently of publication and keep networking asynchronous.
- [X] T039 [US5] Run persistent queued retries, pending PR polling, stale completion suppression and disable checks in services/ruleset/worker.go. Publish revision statuses through services/repository/commitstatus/ruleset.go and retain unavailable revision diagnostics per contracts/checks.md.
- [X] T040 [US5] Require latest trusted service success for exact repository, head and target in services/pull/merge.go. Block absent, replaced or stale bindings regardless of ordinary status names.
- [X] T041 [P] [US5] Register admin check and owner binding endpoints in routers/api/v1/api.go and routers/api/v1/repo/ruleset_check.go with secret-free DTOs in modules/structs/ruleset_check.go per contracts/interfaces.md.
- [X] T042 [P] [US5] Add CSRF-protected registration, test, removal and selection in routers/web/web.go, routers/web/repo/ruleset_check.go and templates/repo/ruleset/checks.tmpl. Render escaped previews in templates/repo/pulls/status_items.tmpl and templates/repo/ruleset/insights.tmpl.

**Independent test** Use the quickstart.md fixture to verify sample isolation, signed requests, redirects, retries, preview bounds, malformed and pending results, new heads, spoofed statuses and owner reconfirmation.

## Phase 8: US6 – Explain a decision (P2)

**Goal** Give readers attributable evidence within repository visibility.

- [X] T043 [US6] Implement visibility-first repository and organization queries in models/ruleset/insights.go and services/ruleset/insights.go. Intersect all four filters before counts and pagination and join snapshots, masked findings, checks and decisions after policy deletion.
- [X] T044 [P] [US6] Expose masked list/detail at both Insights scopes through routers/api/v1/api.go, routers/api/v1/repo/rule_insights.go and services/convert/ruleset.go per contracts/interfaces.md.
- [X] T045 [P] [US6] Wire reader tabs, filter forms, pagination and escaped detail in routers/web/web.go, routers/web/repo/rule_insights.go, templates/repo/ruleset/insights.tmpl and templates/org/rule_insights.tmpl including links to applicable rules and request history.

**Independent test** Combine all filters over four outcomes as anonymous reader and organization member without private access. Compare web and API rows, totals, links and deleted policy history.

## Phase 9: Polish and cross-cutting concerns

- [X] T046 [P] Implement bounded retention including findings, retry links and orphan delivery evidence in services/cron/ruleset.go even when disabled. Preserve required grant history, clean repository deletion and invalidate inherited bindings on transfer in services/repository/delete.go and services/repository/transfer.go.
- [X] T047 [P] Instrument FR-20 outcomes, secret blocks, effective request states, median decision time, delivery latency and terminal failure ratio without identity labels in modules/metrics/ruleset.go. Wire enabled mutation audits with actor, time and subjects through services/audit/ruleset.go at each policy, decision and check mutation.
- [X] T048 [P] Document programmatic setup, activation, remediation, exception scope and check operation in docs/usage/rulesets.md. Complete English strings in options/locale/locale_en-US.json.
- [ ] T049 Run formatting after Go edits, tidy after module changes, regenerate Swagger after API edits and lint touched areas using Makefile targets in specs/001-rulesets-push-protection/quickstart.md. Run its build and suites, checking cap concurrency, global disable including queued work, retention and no-policy behavior.
- [ ] T050 Validate SC-03–06 against specs/001-rulesets-push-protection/quickstart.md at staging and freeze, including confirmed ranked fixtures, signature cases, 100 included and ten excluded repositories, automation, expiry and pilot evidence. Track aggregate SC-01 adoption at day 90 and SC-02 clean resolutions from confirmed retries after release.

## Dependencies & execution order

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → US6 → Polish.

This is the delivery order. US4 can start after US1 and US5 storage and transport after US2. Merge T027 and T033 serially before T038. US3 consumes masked reports, US5 consumes masking and bypass decisions, and US6 integrates every evidence source. Run each checkpoint before advancing. Repeat T006 for new tables and T049 formatting and generation as edits land.

## Parallel examples

| Story | Concurrent tasks once prerequisites are complete |
|---|---|
| US1 | T008–T011 after foundation |
| US2 | T018–T020 after US1 |
| US3 | T024 and T025 after US2 |
| US4 | T031 and T032 after US1 |
| US5 | T034–T036 after US2 |
| US6 | T044 and T045 after T043 |

## Implementation strategy

Deliver US1 first with basic Insights and ordinary statuses. Keep unfinished rule types unavailable until their enforcement lands. Add scanning, review and release automation for the P1 increment, then external decisions and full Insights. Serialize shared route, locale and evaluator edits across stories. Treat the ranked beta list and pilot results as external release evidence, never inferred from examples.
