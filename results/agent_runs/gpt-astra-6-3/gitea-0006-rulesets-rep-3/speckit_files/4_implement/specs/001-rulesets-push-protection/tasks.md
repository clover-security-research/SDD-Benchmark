# Tasks: Gitea Rulesets & Push Protection

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [management contract](contracts/management.md), [partner protocol](contracts/external-checks.md) and [validation](quickstart.md).

Paths are repository-relative. [P] marks independent work within a group once its prerequisites are ready. New filenames are proposed. The model table uses prose, so field citations use its record names and field descriptions.

## Phase 1: Setup

- [X] T001 Run make help, check the toolchain and disposable installation against specs/001-rulesets-push-protection/quickstart.md, read docs/development.md, docs/guidelines-backend.md, docs/guidelines-frontend.md, docs/guidelines-refactoring.md and docs/testing.md, and capture baseline push timings with no policies.
- [X] T002 [P] Load all six plan defaults and overrides in modules/setting/ruleset.go and modules/setting/setting.go and document them in custom/conf/app.example.ini.
- [ ] T003 [P] Build reusable synthetic actors, repositories, Git remotes, mail sink and controllable clock fixtures in tests/integration/ruleset_helpers_test.go following quickstart.md.

## Phase 2: Foundational prerequisites

- [ ] T004 [P] Cover empty upgrade, existing protections and concurrent last-slot creation on supported databases in modelmigration/migrations_test.go and models/ruleset/scope_test.go.
- [ ] T005 [P] Define immutable authenticated write, ref, quarantine, PR and publication facts plus evaluator interfaces in services/ruleset/context.go without importing pull or repository services.
- [X] T006 Implement XORM registration, portable indexes and typed versioned snapshots in models/ruleset/schema.go for data-model.md Owner scope.organization or repository, Owner scope.owner ID, Owner scope.count, Owner scope.revision, Ruleset.ID, Ruleset.owner scope, Ruleset.version, Ruleset.name, Ruleset.mode, Ruleset.target kind, Ruleset.repository and ref selectors, Ruleset.rule parameters, Ruleset.created/updated times.
- [X] T007 [P] Define evidence and incident storage in models/ruleset/evaluation.go per data-model.md Evaluation.ID, Evaluation.attempt ID, Evaluation.policy ID/version, Evaluation.safe snapshot, Evaluation.actor ID, Evaluation.principal kind, Evaluation.repository ID, Evaluation.full ref, Evaluation.old/new OIDs, Evaluation.PR/head, Evaluation.time, Evaluation.outcome, Evaluation.per-rule evidence, Evaluation.exemption source, Evaluation.request ID, Evaluation.publication, Finding.Evaluation ID, Finding.detector ID/type, Finding.commit OID, Finding.path, Finding.one-based line, Finding.mask, Finding.encrypted match, Block incident.contributor, Block incident.repository, Block incident.branch, Block incident.policy, Block incident.clean or bypassed.
- [ ] T008 [P] Define identity, review and outbox storage in models/ruleset/request.go per data-model.md Principal and reviewer.Ruleset ID, Principal and reviewer.kind, Principal and reviewer.subject ID, Principal and reviewer.repository ID, Principal and reviewer.workflow identifier, Principal and reviewer.reviewer team IDs, Request.ID, Request.repository-local number, Request.rejection evaluation ID, Request.requester, Request.repository, Request.branch, Request.policy, Request.safe reason, Request.created time, Request.state, Request.reviewer, Request.comment, Request.decided time, Request.grant deadline, Notification intent.Event, Notification intent.recipient, Notification intent.channel, Notification intent.delivery state, Notification intent.retry time.
- [ ] T009 [P] Define source and result storage in models/ruleset/check.go per data-model.md External registration.ID, External registration.repository, External registration.name, External registration.generation, External registration.destination, External registration.encrypted secret, External registration.created/removed times, Required source.Policy ID, Required source.repository ID, Required source.logical check, Required source.source discriminator, Required source.workflow and job, Required source.authenticated publisher and context, Required source.external ID and generation, Delivery/result.event ID, Delivery/result.registration generation, Delivery/result.repository, Delivery/result.target ref, Delivery/result.PR, Delivery/result.revision, Delivery/result.sequence, Delivery/result.attempts, Delivery/result.next run, Delivery/result.state, Delivery/result.safe description/link/diagnostic, Delivery/result.elapsed time, Delivery/result.latest authoritative attempt.
- [X] T010 Register all models and additive schema migration in modelmigration/v1_27/rulesets.go and modelmigration/migrations.go without converting legacy protections. Run make test-migration.
- [X] T011 Implement transactional owner reservation, release, initial insertion races, version checks, grant invalidation and historical preservation in models/ruleset/scope.go following data-model.md Owner scope.count and Ruleset.version.
- [X] T012 Centralize feature gating, parent-scoped authorization, current membership, token scopes, visible repository queries and safe reader projections in services/ruleset/access.go. Apply contracts/management.md to all subsequent routes.

**Checkpoint** Confirm portable upgrade, unchanged legacy behavior, cap enforcement and shared authorization before starting stories.

## Phase 3: User Story 1 - Protect production branches across repositories (P1, MVP)

**Goal** Preview and activate inherited and local controls. **Independent test** Use two production repositories and an excluded sandbox. Compare preview evidence, unchanged blocked refs and a reviewed green merge. Refuse inherited edits even after local removal.

### Tests

- [ ] T013 [P] [US1] Cover management contract CRUD, defaults, error codes, stale updates, hidden IDs, cap and inherited permissions in tests/integration/api_rulesets_test.go.
- [ ] T014 [P] [US1] Exercise quickstart.md rollout across HTTP, SSH, browser, API and merges including mixed batches, legacy denials, disabled mode, stale heads and impersonating check names in tests/integration/ruleset_push_test.go.
- [X] T015 [P] [US1] Test symbolic targets, slash globs, exclusions, branch/tag collisions, repository lifecycle and invalid configurations in services/ruleset/match_test.go.

### Implementation

- [X] T016 [US1] Resolve both live scopes using modules/glob, current metadata and data-model.md Ruleset.repository and ref selectors in services/ruleset/match.go. Validate modes, targets, approvals and supported rule combinations before saving in services/ruleset/policy.go.
- [X] T017 [US1] Bind manager-selected Actions workflow/job and authenticated status publisher/context in services/actions/commit_status.go, models/git/commit_status.go and services/ruleset/check.go. Resolve latest trusted attempts on the current PR head independently of display names.
- [X] T018 [US1] Compose all matching policies in services/ruleset/evaluate.go, enforcing creation, deletion, ancestry-based force and tag replacement, trusted PR context even at zero approvals, GetGrantedApprovalsCount and selected checks. Preserve every failure and separate preview diagnostics.
- [X] T019 [US1] Persist decisions outside ref rollback in models/ruleset/evaluation.go and services/ruleset/evaluate.go per data-model.md Evaluation.outcome and Evaluation.publication. Fail closed on Active evaluation or storage errors, skip disabled and empty scopes, and return safe per-policy explanations.
- [X] T020 [US1] Carry authenticated facts and generateGitEnv quarantine through cmd/hook.go and routers/private/hook_pre_receive.go after authorization before legacy exits. Process every batch, combine denials, reject the whole receive and confirm accepted refs in routers/private/hook_post_receive.go.
- [ ] T021 [P] [US1] Guard direct branch, tag, rename and release mutations in services/repository/branch.go, services/release/release.go and routers/api/v1/repo/tag.go with expected old IDs, delete/create rename checks and publication confirmation. Keep Git-backed file writes on one hook evaluation.
- [ ] T022 [P] [US1] Integrate eligibility and locked base/head/PR revalidation at CheckPullBranchProtections and doMergeAndPush in services/pull/merge.go. Pass trusted merge facts to receive and inspect resulting commits separately from PR checks.
- [ ] T023 [P] [US1] Implement annotated policy DTOs and both CRUD scopes plus minimal masked evaluation reads in modules/structs/ruleset.go, routers/api/v1/repo/ruleset.go, routers/api/v1/org/ruleset.go and routers/api/v1/api.go using contracts/management.md.
- [ ] T024 [US1] Wire CSRF-protected settings, reader details, inherited rows and preview evidence in routers/web/web.go, routers/web/repo/ruleset.go, routers/web/org/ruleset.go, templates/repo/settings/rulesets.tmpl and templates/org/settings/rulesets.tmpl. Localize this and subsequent UI in options/locale/locale_en-US.json.

## Phase 4: User Story 2 - Find and remove credentials before publication (P1)

**Goal** Stop introduced secrets and explain remediation. **Independent test** Push a synthetic secret removed at the tip, inspect the exact finding privately, verify anonymous masking, then rewrite and publish clean history while retaining the failure.

### Tests

- [X] T025 [P] [US2] Cover roots, merges, creation exclusions, deletion, multiline additions, binary detection, exact size cutoff and untruncated intermediate diffs in services/ruleset/scan_test.go.
- [X] T026 [P] [US2] Verify rejection links, pusher-only access, no caching, masked API and public reads, clean retry and incident counts across write channels in tests/integration/ruleset_block_test.go.

### Implementation

- [ ] T027 [P] [US2] Implement shared quarantine-aware walks in services/ruleset/history.go per plan.md, peeling annotated tags and sharing commits and blob reads across policies.
- [ ] T028 [P] [US2] Add versioned detector loading, operator toggle and custom Go regexp validation in services/ruleset/detector.go. Expose policy controls in templates/repo/settings/rulesets.tmpl and templates/org/settings/rulesets.tmpl with manager-only expressions.
- [ ] T029 [US2] Obtain the authoritative beta catalog and synthetic fixtures for services/ruleset/patterns.json and services/ruleset/detector_test.go. Verify all 120 entries and every FR-09 family. Block release if unavailable and continue independent custom scanning work.
- [X] T030 [US2] Stream first-parent or empty-tree added lines with Git binary and new blob size checks in services/ruleset/scan.go. Integrate all matches into services/ruleset/evaluate.go and store masks separately from modules/secret ciphertext per data-model.md Finding.encrypted match.
- [X] T031 [US2] Return absolute blocked links, policy, rule and safe locations via cmd/hook.go and services/ruleset/evaluate.go including browser/API errors. Add uncached original-pusher findings and rotation/history guidance in routers/web/web.go, routers/web/repo/ruleset_block.go and templates/repo/ruleset_block.tmpl.
- [X] T032 [US2] Atomically open, coalesce and resolve incidents from actual blocks and confirmed first publications in models/ruleset/incident.go and services/ruleset/evaluate.go per data-model.md Block incident.clean or bypassed.

## Phase 5: User Story 3 - Verify signed releases and permit automation (P1)

**Goal** Verify every introduced commit and recognize explicit principals. **Independent test** Compare differing-email valid signatures with an unsigned intermediate commit. Publish a tag and branch as a listed workflow, then confirm ordinary credentials and legacy denials still block.

### Tests

- [ ] T033 [P] [US3] Cover registered GPG subkeys, signing SSH keys, instance signatures, invalid and unknown keys, email independence and unchanged trust badges in services/asymkey/commit_test.go.
- [ ] T034 [P] [US3] Exercise quickstart.md release cases, scoped principal IDs, membership changes, merge exemptions, overlapping policies and denied writes in tests/integration/ruleset_release_test.go.

### Implementation

- [X] T035 [P] [US3] Extract key verification before identity classification in services/asymkey/commit.go and models/asymkey/gpg_key_commit_verification.go preserving namespace, usage and trust checks.
- [X] T036 [P] [US3] Propagate authenticated user, team, Admin, deploy key, token and automatic workflow facts through cmd/hook.go and routers/private/hook_pre_receive.go. Resolve current policy-specific matches in services/ruleset/principal.go per data-model.md Principal and reviewer.repository ID and Principal and reviewer.workflow identifier.
- [X] T037 [US3] Apply exemptions before costly rules on pushes and merges in services/ruleset/evaluate.go. Reuse history walks for signatures and expose bypass actor, verification, signer key, author and committer separately in modules/structs/ruleset.go and templates/repo/ruleset_verification.tmpl.
- [X] T038 [US3] Add signing and bypass editors to templates/repo/settings/rulesets.tmpl and templates/org/settings/rulesets.tmpl and validate principal scope on both API and settings saves in services/ruleset/policy.go.

## Phase 6: User Story 4 - Review an exception for a fixture (P2)

**Goal** Grant traceable temporary push exceptions. **Independent test** Request review on a rejected push, check both channels, race two decisions and retry rebased pushes inside and outside the approved scope and time.

### Tests

- [ ] T039 [P] [US4] Exercise management contract request submission, Git option, reviewer authorization, concurrent conflict, notifications and masked histories in tests/integration/ruleset_request_test.go.
- [ ] T040 [P] [US4] Cover exact deadlines, denial, revoked access, repeated uses, changed findings and unrelated users, branches, policies, tags and merges in services/ruleset/grant_test.go.

### Implementation

- [X] T041 [US4] Implement eligible rejection lookup, local numbering, deduplication, atomic first decision with notification intents and read/write expiry in models/ruleset/request.go and services/ruleset/review.go per data-model.md Request.state and Request.grant deadline.
- [X] T042 [P] [US4] Consume ruleset.bypass-reason privately in cmd/hook.go and routers/private/hook_pre_receive.go after durable rejection. Suppress logging and forwarding, return each eligible request number and retain rejection.
- [X] T043 [P] [US4] Recheck write access and live scope on every retry in services/ruleset/evaluate.go, recording all uses per data-model.md Evaluation.request ID. Reconcile overdue pending rows in services/cron/ruleset.go.
- [ ] T044 [P] [US4] Dispatch idempotent retryable notices after commit through services/notify/ruleset.go, services/uinotification/ruleset.go, services/mailer/ruleset.go and templates/mail/ruleset.tmpl with reauthorized recipients and all safe contract fields.
- [X] T045 [US4] Implement annotated request, history and decision endpoints including organization repository disambiguation in routers/api/v1/api.go, routers/api/v1/repo/ruleset_request.go and routers/api/v1/org/ruleset_request.go.
- [X] T046 [US4] Wire reviewer team selection, eligible reason forms, masked request histories and current-reviewer decision controls in routers/web/web.go, routers/web/repo/ruleset_request.go, templates/repo/ruleset_block.tmpl, templates/repo/ruleset_request.tmpl and both settings templates from T024. Explain repeated pushes, new findings and UTC expiry.

## Phase 7: User Story 5 - Require a partner policy check (P2)

**Goal** Deliver trusted asynchronous checks. **Independent test** Test an allowed service, change a green PR head and return malformed JSON. Verify failure in checks and Insights until trusted success on the new head.

### Tests

- [ ] T047 [P] [US5] Test contracts/external-checks.md exact bytes, headers, redirects, egress, retry schedule, timeout, decoding, byte limits and redaction with an HTTP fixture in services/ruleset/delivery_test.go.
- [ ] T048 [P] [US5] Test management contract registration, test and removal permissions, inherited replacement, fork heads, ordering, deduplication, preview visibility and pending merge retries in tests/integration/ruleset_check_test.go.

### Implementation

- [X] T049 [US5] Implement encrypted registration lifecycle, queued cancellation and manager-only repository pins in models/ruleset/check.go and services/ruleset/registration.go per data-model.md External registration.generation and Required source.external ID and generation. Keep removed requirements unsatisfied.
- [ ] T050 [P] [US5] Implement signed POST, stable delivery IDs, per-hop webhook and proxy policy, bounded redirects, deadlines, strict result decoding, safe links and escaped redacted previews in services/ruleset/delivery.go following contracts/external-checks.md.
- [X] T051 [P] [US5] Enqueue once per registration on accepted new tips including direct and exempt writes, PR open and head synchronization including forks in services/ruleset/events.go, routers/private/hook_post_receive.go and services/pull/ruleset.go. Persist pending sequence before asynchronous delivery.
- [X] T052 [US5] Register bounded queue workers in services/ruleset/worker.go and services/ruleset/events.go. Apply protocol retry delays, ignore superseded replies, recheck live registrations and global enablement, and isolate synthetic tests from publication.
- [ ] T053 [US5] Gate merges on latest authoritative results and coalesce pending rechecks in services/ruleset/check.go and services/pull/merge.go. Publish Active ruleset/<name> revision statuses and safe failure details in templates/repo/issue/view_content/ruleset_checks.tmpl and link preview-only results exclusively to Insights.
- [ ] T054 [US5] Expose annotated check management, safe owner picker and binding edits in routers/api/v1/api.go, routers/api/v1/repo/ruleset_check.go, modules/structs/ruleset.go and services/ruleset/policy.go. Omit secrets from all reads.
- [X] T055 [US5] Wire admin registration, test status and inert preview, removal and scoped binding controls in routers/web/web.go, routers/web/repo/ruleset_check.go, templates/repo/settings/rulesets.tmpl and templates/org/settings/rulesets.tmpl.

## Phase 8: User Story 6 - Explain enforcement decisions (P2)

**Goal** Make retained decisions searchable and attributable. **Independent test** Intersect actor and branch filters across all outcomes, trace a bypass to its reviewer and window and verify restricted members cannot infer private rows from counts.

### Tests

- [ ] T056 [P] [US6] Cover management contract list/detail filters, pagination headers, anonymous reads, private visibility, retention and complete grant traces in tests/integration/api_rule_insights_test.go.
- [ ] T057 [P] [US6] Verify settings, blocked-page remediation, review history, inert diagnostics and Insights filters using semantic locators in tests/e2e/rulesets.test.e2e.ts.

### Implementation

- [X] T058 [US6] Query visible repositories before counts and pagination in models/ruleset/insights.go. Intersect all four filters and request status, preserving decision links and historical snapshots.
- [ ] T059 [US6] Project masked evidence, source results, exemption, review comment, reviewer and window in services/ruleset/insights.go. Redact credentials in shared free text and exclude private fields.
- [X] T060 [P] [US6] Complete annotated repository and organization list/detail APIs and pagination in routers/api/v1/repo/ruleset.go, routers/api/v1/org/ruleset.go and modules/structs/ruleset.go following contracts/management.md.
- [ ] T061 [P] [US6] Wire both reader views, navigation, filters, request history and evidence drill-down in routers/web/web.go, routers/web/repo/rule_insights.go, routers/web/org/rule_insights.go, templates/repo/rule_insights.tmpl and templates/org/rule_insights.tmpl.

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T062 [P] Implement indexed batched privacy cleanup even while disabled in services/cron/ruleset.go and models/ruleset/cleanup.go per data-model.md retention rules, preserving open PR state, live grants and minimal retained decision links.
- [X] T063 [P] Re-resolve scopes and invalidate foreign teams, grants and bindings on transfer in services/repository/transfer.go. Remove scoped records and secrets in services/repository/delete.go.
- [X] T064 [P] Add low-cardinality FR-21 counts, sorted period median, latency and failure ratio in modules/metrics/ruleset.go and opt-in post-commit actor, UTC action and object audit events in services/ruleset/audit.go without payloads.
- [X] T065 [P] Document manual Evaluate rollout, schema-first deployment, global rollback, scanning limits, signature meaning and companion configuration cheat sheet changes in specs/001-rulesets-push-protection/quickstart.md.
- [ ] T066 Verify cleanup, transfer, deletion, disablement, audit and metrics against fixtures in tests/integration/ruleset_operations_test.go. Benchmark empty and overlapping receives against T001 in services/ruleset/evaluate_test.go.
- [ ] T067 Run make fmt, make generate-swagger, make lint-go and make lint-templates per Makefile, plus applicable JS/CSS lint and Vitest for changed frontend logic. Run the build, migration, package, integration and browser suite in specs/001-rulesets-push-protection/quickstart.md.
- [X] T068 Record release trial evidence and outstanding gates in specs/001-rulesets-push-protection/quickstart.md for SC-03–06 including 340 repositories, all channels, catalog parity, grant traces, automation and five beta users. Schedule day-90 adoption and clean-resolution reporting per SC-01–02 with empty cohorts separated.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → US6 → polish. US1 → US5 → US6 is a parallel branch. US3 uses US2 history, independent of catalog delivery. US4 uses US2 rejection links and US3 exemption handling. US5 can develop against US1 with fixture events, then confirm exempt delivery with US3. Serialize changes to shared routers, forms, locale and evaluator files.

Write each phase's tests first, then implement and run its independent test before advancing. T007–T009 follow T006. Finish T010–T012 before stories. T030 needs T027–T028 and can use synthetic fixtures pending T029. Run T066–T068 after cross-cutting changes.

## Parallel examples by story

| Story | Independent work |
|---|---|
| US1 | T013–T015 together, then T021–T023 after T020 |
| US2 | T025 and T026 together, then T027 and T028 |
| US3 | T033 and T034 together, then T035 and T036 |
| US4 | T039 and T040 together, then T042–T044 after T041 |
| US5 | T047 and T048 together, then T050 and T051 after T049 |
| US6 | T056 and T057 together, then T060 and T061 after T059 |

## Implementation strategy

Deliver T001–T024 first for an owner-managed preview and enforcement MVP using Actions and published statuses. Validate each later increment with its own quickstart scenario. Keep unsupported rule types unavailable until their enforcement lands. Complete partner integration and history before release validation. Track the catalog and human trials separately from automated checks.
