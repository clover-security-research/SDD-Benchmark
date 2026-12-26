# Tasks: Alert Response Actions

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths start at repository root. [P] marks independent work within the indicated batch. Model citations use the record and field wording in the model table, including grouped fields. Use the contract for payloads and errors throughout.

## Phase 1: Setup

- [X] T001 [P] Register the preview toggle off in `pkg/services/featuremgmt/registry.go`, run make gen-feature-toggles and verify generated clients.
- [X] T002 [P] Add and validate the three unified alerting settings and defaults from quickstart.md in `conf/defaults.ini` and `pkg/setting/setting_unified_alerting.go`.
- [X] T003 [P] Prepare synthetic recording, redirect, echo and replica fixtures in `pkg/services/ngalert/tests/response_actions_fixture_test.go` following quickstart.md.

## Phase 2: Foundational (blocking prerequisites)

- [X] T004 Register additive migrations in `pkg/services/sqlstore/migrations/response_actions.go` and the migration registry for all data-model.md records, rule versions, receipts, admission locks, outbox and due/history indexes. Enforce organization keys, uniqueness, UTC and independent retention per transaction boundaries 1–5.
- [X] T005 [P] Define fixed roles, defaults, team/user grants and separate binding, launch, test, review, history and admin checks in `pkg/services/ngalert/accesscontrol/response_actions.go` per contracts/interfaces.md.
- [X] T006 [P] Implement scoped revision checks, consistent locking, database clock and conflict retries in `pkg/services/ngalert/store/response_actions.go`. Implement policy storage per data-model.md `Organization policy.Links enabled by default`, `Organization policy.managed account ID`, `Organization policy.admin grants with operation, canonical target and constraints`, `Organization policy.approval destinations`, `Organization policy.revision`.
- [ ] T007 Compose the combined gate and service dependencies in `pkg/services/ngalert/ngalert.go` and register gated routes and contract errors in `pkg/services/ngalert/api/response_actions.go`. Derive tenant from trusted context, enforce service checks and expose effective capabilities to clients. Regenerate Wire if DI changes.

**Checkpoint** Verify migrations on all three databases and deny disabled or foreign access before enabling any producer.

## Phase 3: User Story 1 - Automate a routine repair (P1) 🎯 MVP

**Goal** Test and bind reusable repairs. **Independent test** Run quickstart.md trials 1–2 with zero quorum. Check ingest-07, a sanitized 201 and job ID, two hosts, recovery and refiring across three replicas.

### Tests

- [ ] T008 [P] [US1] Cover library, settings, test and detail API contracts, revisions, roles, tenant isolation, secure header updates and rule exchange fixtures in `pkg/services/ngalert/api/response_actions_test.go`.
- [X] T009 [P] [US1] Exercise transport, template, redaction, delegated authority and retry boundaries with recording servers and synctest in `pkg/services/ngalert/actions/executor_test.go`.
- [ ] T010 [P] [US1] Add TestIntegrationResponseAction cases for concurrent episodes, restart, stale ticks, account races, admission and disablement in `pkg/services/ngalert/tests/response_actions_test.go`.
- [ ] T011 [P] [US1] Cover editor validation, permissions, secret preservation, legacy round trips and test polling with RTL/MSW in `public/app/features/alerting/unified/response-actions/Library.test.tsx`.

### Implementation

- [X] T012 [US1] Define and validate definitions in `pkg/services/ngalert/models/response_action.go` per data-model.md `Action.UID`, `Action.revision`, `Action.name`, `Action.description`, `Action.kind`, `Action.typed settings`, `Action.named input definitions` (including data-model.md `Action.input names`, `Action.types`, `Action.defaults` and `Action.required flags`), `Action.quorum`, `Action.creator/updater and times`. Reject protected execution until US2.
- [X] T013 [US1] Implement scoped CRUD, attached-delete guard, notifier encryption, collision checks, preserve/replace/clear and destination reauthorization in `pkg/services/ngalert/actions/library.go` and `pkg/services/ngalert/store/action_library.go` per data-model.md `Action.Secure header ciphertext`.
- [X] T014 [US1] Implement binding validation and defaults in `pkg/services/ngalert/models/alert_rule.go` per data-model.md `Attachment.Ordered rule-version responseActions array`, `Attachment.action UID`, `Attachment.typed values`, `Attachment.mode`, `Attachment.runOnResolve`. Persist, diff and preserve omitted versus cleared fields in `pkg/services/ngalert/store/rules/{models,persist,deltas,compat}.go`.
- [X] T015 [P] [US1] Map both legacy DTOs in `pkg/services/ngalert/api/tooling/definitions/{cortex-ruler,provisioning_alert_rules}.go` and `pkg/services/ngalert/api/api_convert_prometheus.go`. Require rule edit on changes and preserve omitted bindings.
- [X] T016 [P] [US1] Extend `apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue` and `apps/alerting/rules/pkg/app/convert/convert.go`, regenerate via module Makefile and verify version conversions.
- [X] T017 [US1] Resolve definitions before groups, validate before apply and export sanitized files in `pkg/services/provisioning/alerting/rules_types.go` and `pkg/services/ngalert/provisioning/response_actions.go`. Prepare 13.3 Terraform resource, rule block and UID import fixtures in `pkg/services/ngalert/tests/testdata/response_actions.json` for provider coordination.
- [X] T018 [US1] Build immutable encrypted snapshots, confirmation deduplication and lifecycle persistence in `pkg/services/ngalert/store/action_runs.go` per data-model.md `Run.UID`, `Run.action UID/revision/type`, `Run.attachment digest`, `Run.rule incarnation/UID`, `Run.original folder UID`, `Run.instance labels`, `Run.trigger`, `Run.phase`, `Run.requester or system`, `Run.immutable inputs and context`, `Run.quorum`, `Run.policy version`, `Run.state`, `Run.created/deadline/start/finish`, `Run.duration`, `Run.error`, `Run.attempt count`, `Run.next due`, `Run.claim version`.
- [X] T019 [US1] Implement shared pre-storage and log sanitization in `pkg/services/ngalert/actions/evidence.go` per data-model.md `Attempt.Run UID and ordinal`, `Attempt.start/end`, `Attempt.sanitized sent request`, `Attempt.final response excerpt`, `Attempt.truncation`, `Attempt.failure`. Apply contract echo, transformation, boundary and withholding rules to all outputs.
- [X] T020 [P] [US1] Implement notification template context, header validation, final status handling, total timeout and notification transport checks on every hop in `pkg/services/ngalert/actions/http.go`. Support cluster hosts and strip secure headers across origins.
- [ ] T021 [P] [US1] Implement serialized managed identity creation and all four Grafana executors in `pkg/services/ngalert/actions/grafana.go`. Validate resolved operation, target and body against admin grants, reject escape paths and reuse silence service.
- [X] T022 [US1] Implement shared submission, revalidation, atomic rolling admission and fenced bounded workers in `pkg/services/ngalert/actions/worker.go` and `pkg/services/ngalert/store/action_claims.go` per model boundaries 3–4. Retry only eligible automatic failures after 1s then 2s. Recover queued work and fail ambiguous sends.
- [X] T023 [US1] Add ordered live observation in `pkg/services/ngalert/schedule/alert_rule.go` and transactional onset/recovery receipts plus enqueue in `pkg/services/ngalert/store/action_episodes.go` per data-model.md boundary 1 and `Instance cursor.Rule incarnation`, `Instance cursor.canonical sorted identity labels and fingerprint with equality check`, `Instance cursor.latest evaluation time`, `Instance cursor.active flag`, `Instance cursor.generation`. Exclude backtests and remote I/O.
- [X] T024 [US1] Start workers in `pkg/services/ngalert/ngalert.go`, recheck gates before every send, cancel active contexts, fail queued work, retain maintenance and resync without replay on re-enable.
- [ ] T025 [US1] Expose sanitized CRUD, admin settings, real sample/readable-instance tests and authorized run detail polling in `pkg/services/ngalert/api/response_actions.go`. Enforce sample isolation and original-folder fallback in `pkg/services/ngalert/actions/history.go`. Generate API schemas and clients.
- [X] T026 [US1] Add gated navigation, translated RTK Query library forms for every kind, secure inputs, admin grants and test results in `public/app/features/alerting/unified/api/responseActions.ts` and `public/app/features/alerting/unified/response-actions/Library.tsx`. Register routes in `public/app/routes/routes.tsx` and invalidate changed data.
- [X] T027 [US1] Integrate typed binding selection, mode and independent recovery into `public/app/features/alerting/unified/rule-editor/RuleEditor.tsx` and `public/app/features/alerting/unified/response-actions/Bindings.tsx`. Preserve bindings through load and save for Grafana-managed rules only.

## Phase 4: User Story 2 - Control a production rollback (P1)

**Goal** Authorize and review privileged launches. **Independent test** Run quickstart.md trial 3 from signed-out Slack with quorum two. Verify one execution after concurrent valid votes and none after veto or expiry.

### Tests

- [ ] T028 [P] [US2] Test manual, login-return, decision and minimal review contracts including duplicate success, forbidden launches and protected tests in `pkg/services/ngalert/api/action_reviews_test.go`.
- [ ] T029 [P] [US2] Race cross-channel votes, veto, stale changes and quorum across replicas in `pkg/services/ngalert/tests/action_reviews_test.go`. Cover deadline and disabled transitions with synctest in `pkg/services/ngalert/actions/review_test.go`.
- [ ] T030 [P] [US2] Exercise manual forms, review-only rights, pending notifications and outcomes with MSW in `public/app/features/alerting/unified/response-actions/Review.test.tsx`.

### Implementation

- [ ] T031 [US2] Implement serialized voting, repeats before closed checks, current eligibility, veto, expiry on access and sweep, stale rejection and single promotion in `pkg/services/ngalert/store/action_reviews.go` per data-model.md boundary 2 and `Decision.Run UID`, `Decision.stable user ID`, `Decision.channel`, `Decision.decision`, `Decision.time`, `Decision.rejection reason`.
- [X] T032 [US2] Route every protected submission through pending creation and transactional review outbox in `pkg/services/ngalert/actions/worker.go`. Reject pending work on disable. Resolve manual targets and inputs server-side in `pkg/services/ngalert/actions/launch.go`.
- [ ] T033 [US2] Implement reusable issuance, lookup and deletion invalidation in `pkg/services/ngalert/store/action_invitations.go` per data-model.md `Invitation.Random token digest`, `Invitation.rule incarnation`, `Invitation.instance`, `Invitation.operation`, `Invitation.immutable normalized parameters`, `Invitation.optional action or run reference`, `Invitation.delivery channel and thread receipt`.
- [ ] T034 [US2] Implement POST runs, decisions, minimal review and authenticated GET review/POST confirmation routes in `pkg/services/ngalert/api/action_reviews.go` and `pkg/api/api.go`. Apply contract nonce, origin, privacy, login return, trusted attribution and full revalidation on both requests.
- [ ] T035 [US2] Pin compatible grafana/alerting in `go.mod`, inject scoped providers in `pkg/services/ngalert/notifier/alertmanager.go` and deliver per-instance manual Run links plus durable eligible in-app and configured Slack/Teams approval notices in `pkg/services/ngalert/notifier/action_reviews.go`. Keep previews inert.
- [ ] T036 [US2] Add quorum and review destination controls in `public/app/features/alerting/unified/response-actions/Library.tsx`, wire Run action into list and instance surfaces via `public/app/features/alerting/unified/response-actions/RunAction.tsx`, and implement login-return confirmation, inbox, decisions and live outcome in `public/app/features/alerting/unified/response-actions/Review.tsx` with RTK Query.

## Phase 5: User Story 3 - Respond without a Grafana account (P1)

**Goal** Confirm narrowly scoped responses on mobile. **Independent test** Follow quickstart.md trial 4. Verify inert fetches, exact four-hour silence, custom region, thread reply and acknowledgement.

### Tests

- [ ] T037 [P] [US3] Assert grouped channel outputs, webhook keys, custom template parameters and inert previews in `pkg/services/ngalert/notifier/response_links_test.go`.
- [ ] T038 [P] [US3] Cover anonymous contract, tampering, replay versus reuse, invalid scopes, missing targets, UID reuse and switch isolation in `pkg/services/ngalert/api/response_links_test.go`.
- [ ] T039 [P] [US3] Add signed-out mobile Playwright flows for review, confirmation, feedback and disabled links in `e2e-playwright/alerting/response-links.spec.ts`.

### Implementation

- [X] T040 [US3] Implement acknowledgement persistence and timeline events in `pkg/services/ngalert/store/action_acknowledgements.go` per data-model.md `Acknowledgement.Rule and instance key`, `Acknowledgement.confirmation ID`, `Acknowledgement.time`, `Acknowledgement.verified actor or anonymous responder`.
- [ ] T041 [US3] Validate exact instance, rule-only and custom label scopes, durations and comments in `pkg/services/ngalert/actions/response_links.go`. Permit only confirmed acknowledgement and bounded delegated silence anonymously in `pkg/services/ngalert/api/action_reviews.go`. Return silence ID and enforce linksEnabled at issuance and consumption independently of direct actions.
- [ ] T042 [US3] Add responseLink to all template contexts and inert receiver tests in `pkg/services/ngalert/notifier/templates.go`. Wire contract buttons and webhook keys for every identified attached instance in `pkg/services/ngalert/notifier/alertmanager.go`, post successful attributed silence durations to originating Slack threads and regenerate HTML from `emails/templates/ng_alert_notification.mjml`.
- [ ] T043 [US3] Register accessible mobile target/effect review and submit feedback in `public/app/features/alerting/unified/response-actions/Respond.tsx`, integrate acknowledgement timeline and add admin-only link switch to Alerting Settings via `public/app/features/alerting/unified/response-actions/Settings.tsx`.

## Phase 6: User Story 4 - Investigate a failed run (P2)

**Goal** Diagnose failures with consistent authorized evidence. **Independent test** Follow quickstart.md trial 5. Compare the same empty-host 400 across all views, denied access, sanitized copy and retention.

### Tests

- [ ] T044 [P] [US4] Test list, detail and curl contracts for access before paging, deletion, sample privacy, truncation, literal quoting and denied direct URLs in `pkg/services/ngalert/api/action_history_test.go`.
- [X] T045 [P] [US4] Verify terminal cleanup and surviving cursors, admissions and reusable invitations in `pkg/services/ngalert/store/action_retention_test.go`.
- [ ] T046 [P] [US4] Verify three entry points, filters, Viewer controls and safe text rendering with RTL/MSW in `public/app/features/alerting/unified/response-actions/Runs.test.tsx`.

### Implementation

- [X] T047 [US4] Add authorized filtered keyset queries and batched retention per model boundary 5 in `pkg/services/ngalert/store/action_history.go`. Schedule cleanup even while disabled in `pkg/services/ngalert/ngalert.go`.
- [X] T048 [US4] Expose lists, complete decision and attempt detail and option-safe literal curl with protected placeholders in `pkg/services/ngalert/actions/history.go` and `pkg/services/ngalert/api/response_actions.go`. Apply identical visibility before counts, paging and copy.
- [X] T049 [US4] Implement shared filtered Runs and detail with status, timing, review, evidence, missing response, truncation and copy in `public/app/features/alerting/unified/response-actions/Runs.tsx`. Connect global library, instance timeline and `public/app/features/alerting/unified/RuleViewer.tsx` Runs tab. Restrict last-run status to rule detail.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T050 [P] Read `contribute/backend/instrumentation.md` and implement plan step 4 bounded metrics, winning terminal summaries and usage aggregates in `pkg/services/ngalert/metrics/response_actions.go` and `pkg/services/ngalert/actions/worker.go`. Instrument decisions and confirmed links at commit and verify registration and zero-launch behavior in `pkg/services/ngalert/metrics/response_actions_test.go`.
- [X] T051 [P] Write setup, grants, rollout, rollback, retry/idempotency guidance and all five FR-25 recipes with sample inputs and secure headers in `docs/sources/alerting/response-actions/index.md` following docs/AGENTS.md.
- [ ] T052 Refresh schemas, clients and translations from `pkg/services/ngalert/api/response_actions.go` and `public/app/features/alerting/unified/response-actions/Library.tsx` using repository generators including make i18n-extract. Verify backend compatibility before separate frontend delivery.
- [ ] T053 Execute automated checks and all six trials in `specs/001-alert-response-actions/quickstart.md`, verify matching tests ran and record SC-01–05 results, isolation, telemetry, disablement and provider compatibility before expansion.
- [ ] T054 At the 13.5 GA gate only, after preview and Cloud validation per plan.md, switch the default in `pkg/services/featuremgmt/registry.go` and regenerate toggles. Keep preview off.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → final validation. US4 can start after US1 using seeded decision records. Integrate US2 review links before final validation. Serialize edits to shared routes, API clients and timeline. T054 belongs to the later release. Deploy compatible readers to every writer before enabling mutations. Receiver support requires the pinned upstream release at T035. Track external provider fixture acceptance before preview.

## Parallel Examples

- **US1** Run T008–T011 together, then split T015/T016 after T014 and T020/T021 after T019.
- **US2** Split T028–T030 across API, concurrency and UI before implementation.
- **US3** Run T037–T039 together against the shared invitation contract.
- **US4** Run T044–T046 together using synthetic evidence and distinct files.

## Implementation Strategy

Deliver US1 first behind the preview gate with protected work blocked. Validate each story independently before expanding exposure. Within each increment establish failing tests, implement backend contracts, then integrate the frontend separately. Follow the scoped Alerting guide, frontend-testing-strategy, Grafana UI, translated labels and useStyles2. Keep dispatch off until replica and restart checks pass.

## Implementation and validation record

The preview remains off. The implementation uses a shared revisioned record table and keeps transaction handling in the ngalert API package. The actions package holds validation, execution and evidence handling. Recording servers and concurrent callers are local to the tests. The existing service composition supplies dependencies without new Wire providers.

Focused Go tests passed on SQLite, PostgreSQL and MySQL. The selected ngalert and provisioning suites, rule conversions, role tests, metrics tests, TypeScript check and focused Jest suites passed. The rule schemas, feature toggles and default email were regenerated. The REST client is handwritten. Full production builds and browser trials are unverified.

| Criterion | Evidence and remaining trial |
| --- | --- |
| SC-01 | Concurrent observations, stale ticks and disabled evaluations covered in TestIntegrationResponseActionEpisodes. The 100-episode three-replica trial remains open. |
| SC-02 | Unit and SQL review tests cover voting and promotion. Cross-channel delivery and the complete concurrent trial remain open. |
| SC-03 | HTTP acknowledgement and bounded silence checks passed. No timed mobile participant results. |
| SC-04 | Sample visibility, redaction, curl and Runs rendering have automated coverage. No timed reader results. |
| SC-05 | Admission and retry have SQL coverage. The two-tenant simultaneous 122-launch trial remains open. |

The pinned notification module lacks the response-link provider interface. Alert annotations and default email links provide partial coverage. Native chat buttons, thread receipts, review outbox delivery, webhook fields and custom template functions remain open. Anonymous silences are restricted to the instance. Delegated generic API execution only permits the annotation operation. Pending work includes expanded authorization and browser tests, decision metadata, generated REST contracts and usage reporting. Cloud validation and the 13.5 release decision remain external gates.
