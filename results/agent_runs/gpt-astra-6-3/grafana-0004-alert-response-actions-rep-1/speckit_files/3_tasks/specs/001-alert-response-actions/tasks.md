# Tasks: Alert Response Actions

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths start at repository root. [P] marks independent files within a ready batch. Write acceptance coverage before implementation. Use synctest for time and TestIntegration for SQL matrix cases. Use translated Grafana UI, useStyles2, RTL and MSW throughout the frontend.

## Phase 1: Setup

- [ ] T001 [P] Prepare the two-tenant role matrix, programmable recording destination and synthetic secret fixture from quickstart.md in `pkg/services/ngalert/responseactions/testutil/fixture.go`.
- [ ] T002 [P] Check pinned channel capabilities in `go.mod` against research.md and capture required grouped message and callback examples in `pkg/services/ngalert/responseactions/testdata/channels.json` for the coordinated upstream release.
- [ ] T003 [P] Capture 13.3 provider CRUD/import, write-only secret rotation versions and nested rule block refresh expectations in `pkg/services/ngalert/responseactions/testdata/terraform.json` per contracts/interfaces.md.

## Phase 2: Foundational (blocking prerequisites)

- [ ] T004 [P] Register alertingResponseActions off for preview in `pkg/services/featuremgmt/registry.go`, run make gen-feature-toggles and expose instance enablement, retention and attempt limit defaults from FR-21/20 in `conf/defaults.ini` and `pkg/setting/response_actions.go`.
- [ ] T005 [P] Register grantable reader, writer and approver roles with FR-11 defaults in `pkg/services/ngalert/accesscontrol/response_actions.go` and centralize tenant, folder, instance and operation checks in `pkg/services/ngalert/responseactions/policy.go`.
- [ ] T006 [P] Register additive SQLite/MySQL/PostgreSQL migrations in `pkg/services/sqlstore/migrations/response_actions.go` and the migration registry for all data-model.md tables, rule/version columns, scoped uniqueness, lookup and cleanup indexes. Preserve snapshots independently of source deletion.
- [ ] T007 Implement tenant-scoped transactions, UTC database clock and stable IDs in `pkg/services/ngalert/store/response_actions.go`. Map data-model.md `Organization settings.Links enabled`, `Organization settings.dedicated service account ID` and `Organization settings.admission lock row` with serialized initialization.
- [ ] T008 Implement immutable submission snapshots, lifecycle transitions, protected pending gate and actor nonce/digest replay handling in `pkg/services/ngalert/responseactions/runs.go` per data-model.md `Run.UID`, `Run.action UID/revision/type/name`, `Run.rule incarnation/UID/title`, `Run.original folder UID`, `Run.instance snapshot`, `Run.attachment digest`, `Run.rendering context`, `Run.inputs`, `Run.trigger`, `Run.phase`, `Run.requester`, `Run.quorum`, `Run.state`, `Run.created/deadline/approved/started/finished times`, `Run.duration`, `Run.error category` and `Run.sent flag`.
- [ ] T009 Implement atomic worker claims, rolling organization admission including retries, lock release before I/O and restart recovery including unknown outcomes in `pkg/services/ngalert/store/response_attempts.go` per data-model.md `Attempt.Run UID`, `Attempt.ordinal`, `Attempt.claim`, `Attempt.admission time`, `Attempt.next retry`, `Attempt.sent flag`, `Attempt.sanitized effective request and response`, `Attempt.elapsed time` and `Attempt.error`.
- [ ] T010 Build shared evidence sanitization in `pkg/services/ngalert/responseactions/evidence.go` per interfaces.md, covering raw and encoded echoes before truncation, opaque bodies, protected fields, structured errors and log/export boundaries.
- [ ] T011 Establish gated authenticated route groups, scoped lookups and contract error mapping in `pkg/services/ngalert/api/response_actions.go` and register the service in `pkg/services/ngalert/ngalert.go`. Regenerate Wire with make gen-go if needed.

**Checkpoint** Verify migrations on all three engines and ensure pending work cannot be claimed.

## Phase 3: User Story 1 - Automate a routine recovery (P1, MVP)

**Goal** Author, test and attach reusable recovery jobs.
**Independent test** Follow quickstart steps 1–2. Check the 201 job ID, both drain destinations and exactly 100 firing plus 100 opted-in resolution launches across three replicas.

### Tests

- [ ] T012 [P] [US1] Cover library and test API contracts, role isolation, stale writes, secret preservation and selected-instance access in `pkg/services/ngalert/api/response_actions_test.go`.
- [ ] T013 [P] [US1] Exercise rule round trips including omission, clearing, rollback and provider fixtures in `pkg/services/ngalert/store/rules/response_actions_test.go`.
- [ ] T014 [P] [US1] Simulate SC-01 across evaluation modes, muted routes, duplicate/out-of-order ticks, recovery, deletion and restart in `pkg/services/ngalert/state/response_actions_test.go`.
- [ ] T015 [P] [US1] Cover rendering, timeout, redirects, accepted codes, retry timing, built-in identity isolation and redaction in `pkg/services/ngalert/responseactions/execution_test.go`.
- [ ] T016 [P] [US1] Exercise CRUD, real test results and attachment editing under the “Response actions” suite in `public/app/features/alerting/unified/response-actions/Library.test.tsx`.

### Implementation

- [ ] T017 [US1] Implement revisioned CRUD, validation, protected-policy route checks and contact-point encryption with preserve/remove semantics in `pkg/services/ngalert/responseactions/library.go` per data-model.md `Action.UID`, `Action.revision`, `Action.name`, `Action.description`, `Action.type`, `Action.settings`, `Action.input schema`, `Action.quorum`, `Action.approval route`, `Action.creator/updater and times` and `Action.secure header templates`.
- [ ] T018 [P] [US1] Implement restricted notification rendering for all FR-03 variables and fields, typed defaults, required validation and empty optional labels in `pkg/services/ngalert/responseactions/render.go`.
- [ ] T019 [P] [US1] Add managed rule presence tracking and reference validation in `pkg/services/ngalert/models/alert_rule.go` and version writes/restores in `pkg/services/ngalert/store/rules/alert_rule.go` per data-model.md `Attachment.action UID`, `Attachment.typed values`, `Attachment.mode` and `Attachment.resolve boolean`.
- [ ] T020 [US1] Propagate responseActions through ruler and provisioning DTOs and converters under `pkg/services/ngalert/api/`, `pkg/services/ngalert/provisioning/` and `pkg/services/provisioning/alerting/` including file import/export. Preserve omitted lists and clear explicit empty lists.
- [ ] T021 [US1] Update `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, map both app conversions and run make gen-apps.
- [ ] T022 [P] [US1] Implement FR-02/07 HTTP delivery in `pkg/services/ngalert/responseactions/http.go` with notification proxy/TLS, rendered destination validation on each hop, cross-origin secret stripping, final status evaluation and sanitized evidence.
- [ ] T023 [P] [US1] Implement all four FR-05 adapters in `pkg/services/ngalert/responseactions/grafana.go` using lazy per-org Admin identity without exposed tokens. Restrict internal requests to normalized allowlisted local methods and paths with fixed tenant, no identity overrides, credential management or redirects.
- [ ] T024 [US1] Start bounded workers from `pkg/services/ngalert/ngalert.go` and implement dispatch in `pkg/services/ngalert/responseactions/worker.go`. Revalidate gates, live target, requester, attachment and consent before each attempt, fail stale work unsent, propagate idempotency keys and schedule only automatic network/unaccepted 5xx retries at 1s then 2s.
- [ ] T025 [US1] Implement transactional cursor transitions and unique firing/Normal submissions for eligible modes in `pkg/services/ngalert/responseactions/episodes.go` per data-model.md `Episode.Rule incarnation`, `Episode.canonical instance labels`, `Episode.fingerprint`, `Episode.last evaluation tick`, `Episode.active flag` and `Episode.generation`. Apply collision and reset rules.
- [ ] T026 [US1] Observe relevant results before notification filtering in `pkg/services/ngalert/state/manager.go` and alternate paths under `pkg/services/ngalert/schedule/`. Batch persistence, monitor failures and retry original ticks without affecting evaluation or sending inline.
- [ ] T027 [US1] Expose library If-Match CRUD, real sample/instance tests and authorized sanitized run detail in `pkg/services/ngalert/api/response_actions.go` with shared submission and sample visibility rules.
- [ ] T028 [US1] Add gated navigation, RTK Query endpoints, invalidation and active polling in `public/app/features/alerting/unified/api/responseActions.ts` and `public/app/features/alerting/unified/response-actions/Library.tsx`. Implement list, inspect, edit, delete, secure fields, inputs, test confirmation and full test results.
- [ ] T029 [US1] Integrate attachment picker, inputs, mode and independent resolve option in `public/app/features/alerting/unified/components/rule-editor/ResponseActions.tsx` and rule form serialization. Keep managed-only visibility and preserve untouched values.

## Phase 4: User Story 2 - Request and approve a rollback (P1)

**Goal** Confirm manual work and enforce independent consent across triggers.
**Independent test** Run quickstart step 3 with Slack and two leads. Verify one launch at quorum, repeat acknowledgement and no launch on denial or timeout.

### Tests

- [ ] T030 [P] [US2] Cover manual, signed Run and decision contracts, nonce conflicts, login return and delegated review scope in `pkg/services/ngalert/api/response_decisions_test.go`.
- [ ] T031 [P] [US2] Race SC-02 votes for all thresholds and triggers including exact deadline, changed targets and repeated approvals after quorum in `pkg/services/ngalert/store/response_decisions_test.go`.
- [ ] T032 [P] [US2] Cover confirmation, requester exclusion, progress and terminal results in `public/app/features/alerting/unified/response-actions/Review.test.tsx`.

### Implementation

- [ ] T033 [US2] Serialize voter checks, repeat-before-terminal handling, rejection, quorum transition and deadline sweeps in `pkg/services/ngalert/store/response_decisions.go` per data-model.md `Decision.Run UID`, `Decision.stable Grafana user UID`, `Decision.approve/reject`, `Decision.source` and `Decision.time`. Exclude requester and nonhumans.
- [ ] T034 [US2] Build signed opaque references with existing signing support in `pkg/services/ngalert/responseactions/links.go` per data-model.md `Link.Random reference`, `Link.rule incarnation`, `Link.instance labels`, `Link.operation`, `Link.canonical parameters`, `Link.optional action revision/run UID`, `Link.channel/thread reference` and `Link.key version`. Support episode reuse and permanent invalidation on deletion.
- [ ] T035 [US2] Persist confirmation replay outcomes in `pkg/services/ngalert/store/response_confirmations.go` per data-model.md `Response.Confirmation ID`, `Response.link reference`, `Response.actor`, `Response.timestamp`, `Response.operation`, `Response.outcome` and `Response.optional silence ID or run UID`.
- [ ] T036 [US2] Implement manual POST, decision and scoped review endpoints in `pkg/services/ngalert/api/response_decisions.go` plus read-only lookup and confirm POST in `pkg/services/ngalert/api/response_links.go`. Recheck login, origin, CSRF, signature, live settings, immutable instructions, target association and current grants. Permit only declared manual inputs.
- [ ] T037 [US2] Integrate compatible upstream release in `go.mod` and inject org-bound builders in `pkg/services/ngalert/notifier/alertmanager.go` and `pkg/services/ngalert/remote/`. Deliver grouped manual Slack Run links and minimal Review/Approve/Reject notices to configured eligible audiences for every pending trigger.
- [ ] T038 [US2] Add approval policy and destination controls to `public/app/features/alerting/unified/response-actions/Library.tsx` and confirmed manual menus to `public/app/features/alerting/unified/RuleList.tsx` and instance actions under `public/app/features/alerting/unified/components/` with permission-aware target and input review.
- [ ] T039 [US2] Wire fragment-only confirmation, local login return and no-cache/no-referrer page in `public/app/features/alerting/unified/response-actions/Confirm.tsx` and `pkg/services/ngalert/api/response_links.go`. Build `public/app/features/alerting/unified/response-actions/Review.tsx` with requester, target, inputs, vote progress, friendly repeats and polled outcome.

## Phase 5: User Story 3 - Respond from a notification (P1)

**Goal** Let signed-out responders control noise safely.
**Independent test** Follow quickstart step 4. Verify inert previews, exact 4h instance and 8h region silences and an acknowledgement without silence.

### Tests

- [ ] T040 [P] [US3] Check grouped channel and template contracts against fixtures, including inert previews and remote delivery in `pkg/services/ngalert/notifier/response_links_test.go`.
- [ ] T041 [P] [US3] Verify anonymous operation boundaries, scopes, altered instructions, missing targets, replay, refiring and timeline effects in `pkg/services/ngalert/api/response_links_test.go`.
- [ ] T042 [P] [US3] Exercise mobile signed-out confirmation and read-only opening in `public/app/features/alerting/unified/response-actions/Confirm.test.tsx`.

### Implementation

- [ ] T043 [US3] Register responseLink across every live and preview template context in `pkg/services/ngalert/notifier/response_links.go` and remote equivalents. Resolve label arguments, validate operation, duration, scope, matchers and comment, and return inert preview URLs.
- [ ] T044 [P] [US3] Complete FR-14 grouped choices for enabled attached rules in `pkg/services/ngalert/notifier/alertmanager.go`, remote factory and `public/emails/ng_alert_notification.html`. Verify both Slack variants, Teams open links, default email and exact per-alert webhook keys including every manual action.
- [ ] T045 [P] [US3] Extend `pkg/services/ngalert/api/response_links.go` and `pkg/services/ngalert/responseactions/responses.go` for confirmed anonymous acknowledgement and Alertmanager silence only. Implement FR-17 defaults and scopes, dedicated identity, verified or anonymous attribution, timeline persistence and supported Slack thread updates.
- [ ] T046 [US3] Extend `public/app/features/alerting/unified/response-actions/Confirm.tsx` for accessible phone review of target, duration, scope and outcome without login. Surface acknowledgement actor and time in `public/app/features/alerting/unified/response-actions/Timeline.tsx` on the instance timeline.

## Phase 6: User Story 4 - Investigate a failed job (P2)

**Goal** Diagnose and reproduce a request from consistent safe evidence.
**Independent test** Use quickstart step 5. Compare a Viewer’s 400 record across three views and replay as author after substituting the credential.

### Tests

- [ ] T047 [P] [US4] Cover filtered pagination, deleted-folder fallback denial, retained original scope, sample isolation and SC-05 sentinel checks across storage, logs, exports and curl in `pkg/services/ngalert/api/response_history_test.go`.
- [ ] T048 [P] [US4] Cover equivalent evidence, empty host, text escaping, unsent reasons, filters and Viewer restrictions in `public/app/features/alerting/unified/response-actions/Runs.test.tsx`.

### Implementation

- [ ] T049 [US4] Implement authorized pre-pagination filtering and stable cursors in `pkg/services/ngalert/store/response_history.go` and list/detail handlers in `pkg/services/ngalert/api/response_history.go` using contract scope rules and all four filters.
- [ ] T050 [US4] Extend `pkg/services/ngalert/responseactions/evidence.go` with shared lifecycle, votes, attempts, explicit unsent detail and shell-quoted placeholder curl preserving effective request semantics.
- [ ] T051 [US4] Build paged filters and shared text-only detail with copy and polling in `public/app/features/alerting/unified/response-actions/Runs.tsx`. Integrate library Runs, `public/app/features/alerting/unified/response-actions/Timeline.tsx` and `public/app/features/alerting/unified/RuleViewer.tsx` Runs tab with last status only on rule detail.

## Phase 7: User Story 5 - Govern adoption (P2)

**Goal** Control rollout, capacity and link access independently.
**Independent test** Follow quickstart step 6 and disable links in one tenant. Verify old and new link behavior, at most 60 of 61 starts and unaffected second tenant.

### Tests

- [ ] T052 [P] [US5] Cover Admin settings contract, independent gates, old-link refusal, issuance suppression and tenant isolation in `pkg/services/ngalert/api/response_settings_test.go`.
- [ ] T053 [P] [US5] Verify concurrent rolling admission across replicas, retries, cleanup, rollback and FR-22 telemetry in `pkg/services/ngalert/responseactions/operations_test.go`.
- [ ] T054 [P] [US5] Exercise Admin-only link settings and cache refresh in `public/app/features/alerting/unified/response-actions/Settings.test.tsx`.

### Implementation

- [ ] T055 [US5] Implement scoped GET/PUT settings in `pkg/services/ngalert/api/response_settings.go` and connect live switches to issuance, confirmation and dispatch. Fail queued work on rollback and continue pending expiry without relaunch on re-enable in `pkg/services/ngalert/responseactions/worker.go`.
- [ ] T056 [P] [US5] Integrate translated Admin controls into Alerting Settings via `public/app/features/alerting/unified/response-actions/Settings.tsx` and invalidate settings queries on save.
- [ ] T057 [P] [US5] Schedule batched retention in `pkg/services/ngalert/store/response_cleanup.go` for completed history and timeline children while preserving episode cursors and valid references.
- [ ] T058 [P] [US5] Apply `contribute/backend/instrumentation.md` in `pkg/services/ngalert/metrics/response_actions.go`. Register FR-22 bounded counters and histogram once, instrument winning transitions and emit one sanitized terminal summary. Add aggregate type/mode counts and link share with zero-safe denominator in `pkg/services/ngalert/responseactions/usage.go`.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T059 [P] Document operation, permissions, approval and link behavior, retry ambiguity, limits and all five FR-23 recipes in `docs/sources/alerting/response-actions/_index.md` following docs/AGENTS.md.
- [ ] T060 [P] Validate coordinated 13.3 grafana_alert_response_action and grafana_rule_group response_action support against `pkg/services/ngalert/responseactions/testdata/terraform.json` including import, rotation and unchanged refresh. Record upstream provider and channel versions and outstanding blockers in `specs/001-alert-response-actions/quickstart.md`.
- [ ] T061 Regenerate API and translations with make swagger-gen and make i18n-extract for `pkg/services/ngalert/api/response_actions.go` and `public/app/features/alerting/unified/response-actions/Library.tsx`. Check generated diffs, lint and typecheck in separate backend and frontend review sets.
- [ ] T062 Execute focused Go/Jest, SQLite and PostgreSQL/MySQL matrix commands and browser scenarios in `specs/001-alert-response-actions/quickstart.md`. Record SC-01–05 results including ten-person phone and diagnosis thresholds and any unverified external gates.
- [ ] T063 Rehearse additive readers-before-writers deployment and rollback per `specs/001-alert-response-actions/plan.md`. Keep preview off, stage Cloud separately and schedule the 13.5 default-on change in `pkg/services/featuremgmt/registry.go` only after acceptance and dependency gates.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3. US4 needs US1 evidence and US2 decisions, then integrates the US3 timeline. US5 can start after foundation for operational work and needs US3 for end-to-end link controls. All five converge before polish. Upstream channel availability gates T037 and provider compatibility gates preview.

Within each phase follow ID order except independent batches below. Run each independent test before advancing. Keep backend and frontend changes separately reviewable.

## Parallel examples by story

- US1 runs T012–T016 together, then T018 alongside T019 after T017 and T022 alongside T023 after rendering.
- US2 runs T030–T032 together against the confirmation and vote contracts.
- US3 runs T040–T042 together, then T044 alongside T045 after T043.
- US4 runs T047 alongside T048 using the same synthetic failure.
- US5 runs T052–T054 together and T056–T058 independently after T055.

## Implementation Strategy

Deliver phases 1–3 first as an internal MVP with unprotected recovery and fail-closed protected submissions. Complete approvals before exposing protected workflows. Add anonymous responses, history and governance incrementally behind the toggle. Use the full acceptance matrix before preview.
