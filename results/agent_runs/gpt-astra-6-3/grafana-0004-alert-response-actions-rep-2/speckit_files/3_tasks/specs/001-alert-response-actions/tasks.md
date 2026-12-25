# Tasks: Alert Response Actions

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [API](contracts/api.md), [notifications](contracts/notifications.md) and [validation](quickstart.md).

Paths are repository-relative. New files follow their owning package. [P] marks work that can proceed concurrently within the indicated wave. Use separate backend and frontend reviews. Follow the scoped Alerting and documentation guides.

## Phase 1: Setup

- [ ] T001 [P] Map the pinned receiver interfaces in `go.mod` to the builder and rendering requirements in `specs/001-alert-response-actions/contracts/notifications.md` and record compatible receiver and Terraform provider release requirements in `specs/001-alert-response-actions/quickstart.md`.
- [ ] T002 [P] Prepare reusable three-replica SQL fixtures, controlled evaluation times, two organizations and a recording delay/status/echo destination in `pkg/services/ngalert/responseactions/fixtures_test.go`.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Add unified_alerting enablement, retention and start limit defaults from plan step 6 in `conf/defaults.ini` and parse and validate them in `pkg/setting/setting_unified_alerting.go`.
- [ ] T004 [P] Register the disabled preview toggle in `pkg/services/featuremgmt/registry.go` and run make gen-feature-toggles.
- [ ] T005 [P] Define organization-scoped domain types and injectable rule, operation and delivery interfaces in `pkg/services/ngalert/responseactions/models.go`. Map the following canonical fields from [data-model.md](data-model.md).
  - `Action.org`, `Action.UID`, `Action.revision`, `Action.name`, `Action.description`, `Action.kind`, `Action.input schema`, `Action.operation`, `Action.approval count`, `Action.channels`
  - `Attachment.rule incarnation`, `Attachment.action UID`, `Attachment.revision`, `Attachment.typed bindings`, `Attachment.automatic/manual`, `Attachment.onResolve`
  - `Instance episode.org`, `Instance episode.immutable rule incarnation`, `Instance episode.canonical sorted instance labels`, `Instance episode.last evaluation`, `Instance episode.active flag`, `Instance episode.sequence`
  - `Run.org`, `Run.UID`, `Run.deduplication key`, `Run.action and attachment versions`, `Run.rule UID/incarnation`, `Run.folder UID`, `Run.instance labels`, `Run.episode`, `Run.event`, `Run.origin`, `Run.requester`, `Run.inputs`, `Run.rendered proposal`, `Run.quorum`, `Run.state`, `Run.error`, `Run.created/started/finished`, `Run.duration`, `Run.next attempt`
  - `Decision.org`, `Decision.run`, `Decision.immutable user ID`, `Decision.approve/reject`, `Decision.source`, `Decision.timestamp`
  - `Attempt.org`, `Attempt.run`, `Attempt.ordinal`, `Attempt.timestamps`, `Attempt.sanitized request and response`, `Attempt.error`, `Attempt.truncation`
  - `Organization settings.org`, `Organization settings.buttonsEnabled`, `Organization settings.service account ID`
  - `Offer.random token digest`, `Offer.org`, `Offer.rule incarnation`, `Offer.exact labels`, `Offer.operation`, `Offer.action binding`, `Offer.scope`, `Offer.duration`, `Offer.matchers`, `Offer.comment`, `Offer.channel/thread`
  - `Acknowledgement.org`, `Acknowledgement.rule`, `Acknowledgement.instance`, `Acknowledgement.confirmation ID`, `Acknowledgement.actor and verification`, `Acknowledgement.time`
- [ ] T006 [P] Register independent reader, writer and approver fixed roles with API contract defaults and user/team grants in `pkg/services/ngalert/accesscontrol/response_actions.go`.
- [ ] T007 Implement and register additive cross-database migrations for all model records, current and historical rule columns, uniqueness, lookup and due indexes, replay guards and start ledger in `pkg/services/sqlstore/migrations/ualert/response_actions.go`. Verify upgrades preserve existing rules in `pkg/services/sqlstore/migrations/ualert/response_actions_test.go`.
- [ ] T008 Implement scoped transactions, database UTC clock, conditional writes, conflict retries and organization locks in `pkg/services/ngalert/responseactions/store.go`. Combine operator and toggle checks in `pkg/services/ngalert/responseactions/policy.go` for API, issuance, confirmation, admission and every attempt.
- [ ] T009 Wire service lifecycle and interfaces in `pkg/services/ngalert/ngalert.go` and shared authenticated route guards, organization context, write protections and safe contract errors in `pkg/services/ngalert/api/response_actions.go`. Regenerate Wire with make gen-go.

**Checkpoint** Require compatible storage and default-denied disabled routes before story work.

## Phase 3: User Story 1 - Restart the affected worker once (P1, MVP)

**Goal** Configure, attach and execute reusable actions independently of notifications.

**Independent test** Follow quickstart scenarios 1–2 with approvals off. Verify the recent test returns the job ID safely and 100 episodes produce 100 firing and 100 opted-in recovery jobs across three replicas.

### Tests

- [ ] T010 [P] [US1] Cover API and provisioning CRUD, revision conflicts, org isolation, role grants, secret updates, sample/recent tests and manual authorization in `pkg/services/ngalert/api/response_actions_test.go`.
- [ ] T011 [P] [US1] Add TestIntegration cases for the restart scenario, suppressed notifications, stale evaluations, missing series, restarts and independent actions across all evaluation modes in `pkg/services/ngalert/responseactions/episodes_test.go`.
- [ ] T012 [P] [US1] Exercise malformed inputs, origin changes, redirects, reflected credentials, all built-ins after author removal, retry eligibility, abandoned work and deadlines with synctest in `pkg/services/ngalert/responseactions/execution_test.go`.
- [ ] T013 [P] [US1] Cover legacy, file, provisioning and both resource round trips, invalid references, clone, historical restore and omitted versus empty updates in `pkg/services/ngalert/rules/response_actions_test.go`.
- [ ] T014 [P] [US1] Add RTL/MSW coverage for library permissions, secure edits, test warning, wizard defaults and manual launch denial in `public/app/features/alerting/unified/response-actions/Library.test.tsx`.

### Implementation

- [ ] T015 [US1] Implement revisioned action CRUD, reference checks and encrypted write-only header preservation, clearing, reclassification and origin replacement rules in `pkg/services/ngalert/responseactions/library.go`. Reject protected configurations until US2 admission is wired.
- [ ] T016 [US1] Compile notification templates on save and validate input schemas, defaults, typed bindings and rendered operations against contracts/api.md in `pkg/services/ngalert/responseactions/render.go`. Record safe pre-dispatch failures.
- [ ] T017 [US1] Expose sanitized library and provenance-aware provisioning CRUD through the same service in `pkg/services/ngalert/api/response_actions.go` and `pkg/services/ngalert/provisioning/response_actions.go`.
- [ ] T018 [US1] Carry attachments through equality, cloning, group replacement, current and historical persistence and scheduler updates in `pkg/services/ngalert/models/alert_rule.go` and `pkg/services/ngalert/store/rules/response_actions.go`. Preserve incarnation and binding revisions per model and distinguish omission from clearing.
- [ ] T019 [P] [US1] Extend `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, run make gen-apps and update conversion, mutation and admission via `apps/alerting/rules/pkg/app/convert/response_actions.go` using shared binding validation.
- [ ] T020 [P] [US1] Propagate bindings through Ruler, provisioning DTOs, import/export and file loading from `pkg/services/provisioning/alerting/rules_types.go` and `pkg/services/provisioning/alerting/response_actions.go`. Apply the same organization and schema checks and add Terraform CRUD and nested group fixtures in `specs/001-alert-response-actions/contracts/terraform.tf`.
- [ ] T021 [US1] Implement immutable run proposals, encrypted worker payloads, deliberate request replay checks and terminal secret removal in `pkg/services/ngalert/responseactions/runs.go`. Persist sanitized attempt evidence with masking before truncation, unsafe echo suppression and uncertainty reporting in `pkg/services/ngalert/responseactions/evidence.go`.
- [ ] T022 [US1] Atomically persist episode watermarks and firing/resolve intents using the model transaction rules in `pkg/services/ngalert/responseactions/episodes.go`. Observe allChanges before notification filtering in `pkg/services/ngalert/state/manager.go` across evaluation owners and surface persistence failures.
- [ ] T023 [P] [US1] Implement policy-checked HTTP dispatch, late credential injection, redirect origin checks, final status evaluation, timeout and destination idempotency in `pkg/services/ngalert/responseactions/http.go`.
- [ ] T024 [P] [US1] Lazily provision the dedicated org Admin under lock and execute silence, annotation, pause and allowlisted internal API operations with normal authorization in `pkg/services/ngalert/responseactions/grafana.go`. Refuse redirects, external routes, org overrides and identity/admin management.
- [ ] T025 [US1] Implement bounded workers, revision rechecks, atomic rolling quota and claims, dispatch journaling, abandoned attempt handling and durable automatic-only backoff per model in `pkg/services/ngalert/responseactions/worker.go`. Fail disabled queued work without replay.
- [ ] T026 [US1] Add confirmed sample/recent tests, live manual binding and rule authority checks and authorized single-run results in `pkg/services/ngalert/api/response_actions.go` and `pkg/services/ngalert/responseactions/visibility.go`. Restrict sample evidence to author or org Admin.
- [ ] T027 [US1] Register gated navigation and localized RTK Query CRUD, invalidation, test and run endpoints in `public/app/features/alerting/unified/response-actions/routes.tsx` and `public/app/features/alerting/unified/api/responseActions.ts`. Build library editor, secure indicators and real-test confirmation with sanitized exchange results in `public/app/features/alerting/unified/response-actions/Library.tsx`.
- [ ] T028 [US1] Integrate `public/app/features/alerting/unified/response-actions/RuleActionsStep.tsx` into the managed rule wizard and `public/app/features/alerting/unified/response-actions/RunAction.tsx` into alert list and instance menus. Support edit-authorized selection, typed inputs, mode, independent resolve and explicit, replay-safe confirmation.

## Phase 4: User Story 2 - Approve a rollback (P1)

**Goal** Require independent decisions for protected requests from every origin.

**Independent test** Run quickstart rollback with Slack, Teams and in-app decisions. Verify one start at each valid quorum and none after rejection, expiry or changed instructions.

### Tests

- [ ] T029 [P] [US2] Exercise proposal and decision API contracts, requester exclusion, duplicate responses after quorum, revoked grants and restricted detail in `pkg/services/ngalert/api/response_decisions_test.go`.
- [ ] T030 [P] [US2] Race votes, edits, rejection, expiry and claims across replicas for every origin and quorum in `pkg/services/ngalert/responseactions/decisions_test.go` using TestIntegration and synctest as applicable.
- [ ] T031 [P] [US2] Verify grouped manual Run and post-commit approval delivery, choice binding, disabled buttons and login return without mutation in `pkg/services/ngalert/notifier/response_decisions_test.go`.
- [ ] T032 [P] [US2] Cover proposal review, explicit confirmation, repeated approval and authorized outcome navigation in `public/app/features/alerting/unified/response-actions/Approval.test.tsx`.

### Implementation

- [ ] T033 [US2] Validate approval count and destinations and intercept every protected submission before queueing in `pkg/services/ngalert/responseactions/library.go` and `pkg/services/ngalert/responseactions/runs.go`. Reconcile edits and deletions on change and before dispatch.
- [ ] T034 [US2] Implement locked distinct-person decisions, repeat handling before terminal checks, atomic quorum scheduling, rejection and deadline sweeper in `pkg/services/ngalert/responseactions/decisions.go`. Expose minimal proposal and decision endpoints in `pkg/services/ngalert/api/response_decisions.go`.
- [ ] T035 [US2] Implement Admin settings GET/PUT and shared button checks in `pkg/services/ngalert/api/response_settings.go`. Persist opaque, digest-backed offers and invalidate deleted rules in `pkg/services/ngalert/responseactions/offers.go`.
- [ ] T036 [US2] Implement read-only landing, safe local login return, token log suppression, no-store/no-referrer and same-origin confirmation proof in `pkg/services/ngalert/api/response_links.go`. Bind Run and decision POSTs to exact offers, rechecking policy, actor, org and live target with contract errors.
- [ ] T037 [US2] Pin coordinated receiver support in `go.mod`, inject organization-bound builders in `pkg/services/ngalert/notifier/alertmanager.go` and deliver per-instance manual links plus post-commit Slack/Teams decision links in `pkg/services/ngalert/notifier/response_decisions.go`.
- [ ] T038 [US2] Add approval configuration to `public/app/features/alerting/unified/response-actions/Library.tsx`, authenticated Run return to `public/app/features/alerting/unified/response-actions/RunAction.tsx` and linked and in-app proposal review, counts, repeat feedback and authorized result links to `public/app/features/alerting/unified/response-actions/Approval.tsx`. Keep in-app decisions available with buttons off.

## Phase 5: User Story 3 - Respond without a Grafana account (P1)

**Goal** Let signed-out responders confirm exactly the offered acknowledgement or silence.

**Independent test** Follow quickstart Phone. Verify inert previews, four-hour instance and eight-hour region scope, tamper refusal, reuse after refiring and immediate disablement.

### Tests

- [ ] T039 [P] [US3] Assert grouped output in both Slack modes, Teams, HTML email and webhook, exact keys, ambiguous omissions and inert template previews in `pkg/services/ngalert/notifier/response_links_test.go`.
- [ ] T040 [P] [US3] Cover GET/HEAD safety, proof, tampering, replay, rule recreation, settings changes, matcher boundaries and Slack reply failure in `pkg/services/ngalert/api/response_links_test.go`.
- [ ] T041 [P] [US3] Add mobile Playwright coverage for signed-out preview, confirmation, actor labels, stale links and privileged login in `e2e-playwright/alerting/response-actions.spec.ts`.

### Implementation

- [ ] T042 [US3] Register responseLink in every template context including inert preview in `pkg/services/ngalert/notifier/templates.go`. Implement positional options, duration and Alertmanager matcher validation and exact instance, rule and labels scopes in `pkg/services/ngalert/responseactions/links.go`.
- [ ] T043 [US3] Render all contract buttons and absolute webhook responseLinks per distinguishable alert in `pkg/services/ngalert/notifier/response_links.go` and `emails/templates/ng_alert_notification.mjml`. Regenerate HTML and suppress unavailable offers.
- [ ] T044 [US3] Extend `pkg/services/ngalert/api/response_links.go` for anonymous confirmation. Deduplicate deliberate submissions, append attributed acknowledgement events or create scoped org silences and retain silence IDs in `pkg/services/ngalert/responseactions/confirm.go`. Report duration and actor in supported Slack threads without repeating a silence on reply failure.
- [ ] T045 [US3] Register a standalone mobile page in `public/app/features/alerting/unified/response-actions/Confirmation.tsx` showing exact scope, matchers, comment, duration, actor verification and result. Integrate Admin button controls in Alerting settings via `public/app/features/alerting/unified/response-actions/Settings.tsx` and acknowledgements into the instance timeline via `public/app/features/alerting/unified/response-actions/Acknowledgement.tsx`.

## Phase 6: User Story 4 - Diagnose a failed run (P2)

**Goal** Give authorized readers consistent evidence across history surfaces.

**Independent test** Use quickstart Evidence with a restricted Viewer. Compare missing-input and echoed-response details across views, export and curl. Check hidden records and launch denial.

### Tests

- [ ] T046 [P] [US4] Test list, filters, cursor, detail and export against folder moves, deletion, team revocation, cross-org and sample visibility including hidden totals in `pkg/services/ngalert/api/response_history_test.go`.
- [ ] T047 [P] [US4] Verify consistent evidence, escaped output, truncation, shell quoting, placeholders and Viewer controls across views in `public/app/features/alerting/unified/response-actions/RunDetail.test.tsx`.

### Implementation

- [ ] T048 [US4] Apply current rule or retained folder access and sample restrictions before pagination, detail and export in `pkg/services/ngalert/responseactions/visibility.go` and `pkg/services/ngalert/responseactions/history.go`. Fail closed and support all contract filters and stable cursors.
- [ ] T049 [US4] Expose sanitized pages, full detail and export in `pkg/services/ngalert/api/response_history.go`. Share a projection of proposal, requester, origin, instance, decisions, state, timings, errors and ordered attempts.
- [ ] T050 [US4] Build shared escaped evidence, uncertainty, truncation, export and shell-safe Copy as curl with protected placeholders in `public/app/features/alerting/unified/response-actions/RunDetail.tsx`. Reuse for test and approval outcomes.
- [ ] T051 [US4] Add paged queries in `public/app/features/alerting/unified/api/responseActions.ts` and integrate `public/app/features/alerting/unified/response-actions/Runs.tsx` into instance timeline, rule Runs and filtered organization Runs. Limit last-run status to rule detail.

## Phase 7: Polish and cross-cutting concerns

- [ ] T052 [P] Implement batched retention cleanup independent of live guards and quota in `pkg/services/ngalert/responseactions/retention.go`. Verify 61 concurrent starts, org isolation, retention, independent control changes, expiry and no replay in `pkg/services/ngalert/responseactions/operations_test.go`.
- [ ] T053 [P] Follow `contribute/backend/instrumentation.md` and register bounded plan step 7 metrics once in `pkg/services/ngalert/metrics/response_actions.go`. Emit one safe winning terminal summary and implement usage totals and zero-safe link share in `pkg/services/ngalert/responseactions/reporting.go`. Compare against recorded outcomes.
- [ ] T054 [P] Document setup, permissions, approvals, secrets, uncertain outcomes and troubleshooting recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes in `docs/sources/alerting/response-actions/_index.md`.
- [ ] T055 Audit keyboard access, localization, loading, empty, denied, stale and error states across `public/app/features/alerting/unified/response-actions/routes.tsx` and its screens. Run make i18n-extract, swagger-gen, gen-apps, gen-go and gen-feature-toggles as applicable and inspect generated diffs.
- [ ] T056 Execute `specs/001-alert-response-actions/quickstart.md` across SQLite, PostgreSQL and MySQL, all evaluation modes and coordinated provider/receiver builds. Record Go, Jest, Playwright, SC-001–005 including timed cohorts, and Operations results and unresolved release blockers there.
- [ ] T057 Document writer-first upgrade, in-flight drain and rollback in `docs/sources/alerting/response-actions/_index.md`. Check `pkg/services/featuremgmt/registry.go` against plan step 8 and record preview, Cloud and validation-gated 13.5 default-on release steps without enabling preview by default.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → final validation. US1 → US4 → final validation. US4 can use seeded decision evidence while US2 proceeds. Merge shared API client and timeline edits serially. T037 requires the receiver release, and provider acceptance gates T056. Finish tests for each phase before its implementation and run them again at the checkpoint.

## Parallel examples by story

- US1 runs T010–T014 together, then T019 with T020 after T018 and T023 with T024 after T022.
- US2 runs T029–T032 together against the two contracts.
- US3 runs T039–T041 together using grouped alert fixtures.
- US4 runs T046 and T047 together with the same seeded failures.

## Implementation strategy

Deliver phases 1–3 as the flag-off MVP with unprotected actions only. Validate restart and compatibility before adding protected operations. Deliver authenticated links before anonymous confirmation so both use the same settings and offer checks. Review history separately and run the full acceptance matrix before rollout. Coordinate external releases separately from repository changes.
