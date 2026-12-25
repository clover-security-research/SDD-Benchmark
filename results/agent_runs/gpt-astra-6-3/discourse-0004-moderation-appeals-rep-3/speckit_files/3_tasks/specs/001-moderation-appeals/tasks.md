# Tasks: Moderation Appeals

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contract](contracts/appeals.md) and [validation guide](quickstart.md).

Paths start at repository root. [P] marks independent work within a ready group. Use the plural storage names from data-model.md for field citations, with snake_case for prose fields. Use the contract for every response, including errors. Write the specified acceptance and outcome checks before implementation and rerun them at each checkpoint.

## Phase 1: Setup

- [ ] T001 Prepare the disposable site, workers, mail capture and sign-in providers from specs/001-moderation-appeals/quickstart.md and baseline spec/lib/dsa/appeal_instructions_spec.rb with reporting on and off.
- [ ] T002 Map the pre-action capture and deferred delivery points in app/models/reviewable.rb and app/models/dsa_statement_of_record.rb against specs/001-moderation-appeals/research.md, identifying authoritative actor and target IDs for each measure.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Define all admin settings, dependencies, defaults and link validation from plan.md in config/site_settings.yml and config/locales/server.en.yml, including the representative access warning.
- [ ] T004 [P] Create additive per-site tables, keys, indexes and retention constraints in db/migrate/20261223091701_create_dsa_decisions.rb per data-model.md `decision_counters.year`, `decision_counters.last_number`, `decisions.id`, `decisions.reference`, `decisions.year`, `decisions.number`, `decisions.statement_uuid`, `decisions.no_action_notice_id`, `decision_notices.decision_id`, `decision_notices.notice_id`.
- [ ] T005 [P] Create participation and record tables with all uniqueness, ordering and lookup indexes in db/migrate/20261223091702_create_dsa_appeals.rb per data-model.md `parties.decision_id`, `parties.user_id`, `parties.email`, `drafts.decision_id`, `drafts.author`, `appeals.decision_id`, `submissions.client_submission_id`, `evidence.submission_id`, `evidence.position`, `events.decision_id`, `events.occurred_at`, `events.id`. Apply global ID and UTC timestamp conventions throughout.
- [ ] T006 [P] Create indexed access and effect tables in db/migrate/20261223091703_create_dsa_appeal_effects.rb per data-model.md `grants.digest`, `grants.decision_id`, `grants.expires_at`, `applications.appeal_id`, `applications.next_attempt_at`, `deliveries.event_id`, `deliveries.recipient`, `deliveries.channel`.
- [ ] T007 Exercise competing allocations, local New Year, late classification, historical gaps, reactivation and replay in spec/models/dsa/decision_spec.rb using frozen time and separate connections.
- [ ] T008 Implement source locking, transactional counter allocation and stable mapping in app/models/dsa/decision.rb and app/services/dsa/record_decision.rb per data-model.md `decisions.reference`, `decisions.decided_at`, `decisions.local_date`, `decisions.deadline`, `decisions.type`, `decisions.rule_ground`, `decisions.facts`.
- [ ] T009 Capture before action and dual-write on reporting sites in app/models/reviewable.rb and app/models/dsa_statement_of_record.rb, filling missing classification once and linking confirmed notices per data-model.md `decisions.reviewable_id`, `decisions.category_id`, `decisions.actor_id`, `decisions.affected_user_id`, `decisions.target_post_id`, `decisions.captured_content`, `decisions.measure_generation`, `decisions.measure_end`.
- [ ] T010 Track generations on ordinary measure changes in app/models/post.rb, lib/post_destroyer.rb, app/services/user_suspender.rb and app/services/user_silencer.rb so replacements with identical end times remain distinguishable.
- [ ] T011 Batch historical enrollment, reconcile live writes and counts before activation and freeze deadlines in app/jobs/regular/dsa_decision_backfill.rb using data-model.md ordering and unknown provenance rules.
- [ ] T012 Implement both feature gates, enrollment readiness and scoped party/reviewer policy entry points in lib/guardian/dsa_appeal_guardian.rb and app/controllers/dsa_appeals_controller.rb with private no-store responses, CSRF, strong parameters and contract errors.
- [ ] T013 Build append-only chronology and audience filtering in app/models/dsa/event.rb and lib/dsa/case_projection.rb per data-model.md `events.appeal_id`, `events.kind`, `events.actor`, `events.audience`, `events.details`. Default dual-role links to party scope and strip confidential history and staff identifiers across formats.

**Checkpoint** Reconcile historical and live references with surfaces disabled and existing email fallback intact.

## Phase 3: User Story 1 — Challenge a decision while suspended (P1, MVP)

**Goal and independent test** Suspend an owner of two decisions. Use every enabled login, resume a draft, file against one frozen post and answer a seeded team reply. Confirm ordinary access stays blocked until restoration.

- [ ] T014 [P] [US1] Cover list, case, draft, upload, preview, submission, file, HTML and notification contracts including unauthorized access and closed cases in spec/requests/dsa_appeals_controller_spec.rb.
- [ ] T015 [P] [US1] Cover exact deadline, Unicode boundaries, mixed evidence limits, concurrent filing, replay and immutable retained snapshots in spec/services/dsa/submit_appeal_spec.rb.
- [ ] T016 [P] [US1] Exercise the independent test, direct requests, MessageBus, logout, lost eligibility and suspension removal or expiry in spec/system/dsa_appeals_spec.rb.
- [ ] T017 [P] [US1] Cover restricted navigation, draft recovery, validation and anonymous team attribution in frontend/discourse/tests/acceptance/appeals-test.js.
- [ ] T018 [P] [US1] Verify exact decision links across message and mail channels, chat and disabled fallback in spec/lib/dsa/appeal_instructions_spec.rb.
- [ ] T019 [US1] Bind verified ownership and private drafts in app/models/dsa/party.rb and app/models/dsa/draft.rb per data-model.md `parties.role`, `parties.preferred_locale`, `parties.joined_at`, `drafts.text`, `drafts.staged_evidence_ids`.
- [ ] T020 [US1] Implement locked filing, idempotent retries, replies, event writes and successful draft clearing in app/models/dsa/appeal.rb and app/services/dsa/submit_appeal.rb per data-model.md `appeals.filed_at`, `appeals.status`, `submissions.appeal_id`, `submissions.party_id`, `submissions.reviewer_id`, `submissions.raw`, `submissions.sanitized_body`, `submissions.team_label`, `submissions.time`, `submissions.client_submission_id`. Recheck deadline and closure under lock.
- [ ] T021 [US1] Stage private uploads, enforce site limits and ownership, retain committed media and expire abandoned files in lib/dsa/private_evidence.rb and app/jobs/scheduled/dsa_evidence_cleanup.rb per data-model.md `evidence.private_blob_id`, `evidence.availability`. Serve safe staff derivatives without identifying metadata and withhold unsafe originals.
- [ ] T022 [US1] Integrate combined quote/item validation and submission-time snapshots in app/services/dsa/capture_evidence.rb and app/services/dsa/submit_appeal.rb per data-model.md `evidence.position`, `evidence.kind`, `evidence.url`, `evidence.source_ids`, `evidence.author`, `evidence.source_date`, `evidence.category`, `evidence.frozen_formatted_body`. Resolve local openers and retained posts, mark missing sources and use safe oneboxes with FinalDestination checks per hop or plain links.
- [ ] T023 [US1] Implement newest-first My appeals, paginated case reads, drafts, preview, uploads, submissions and authorized byte downloads in config/routes.rb and app/controllers/dsa_appeals_controller.rb with decision context, allowed actions and Article 21 links.
- [ ] T024 [US1] Render sanitized chronological HTML followed by thread and evidence in app/views/dsa_appeals/file.html.erb via lib/dsa/case_projection.rb, preserving authorized downloads after closure.
- [ ] T025 [US1] Dispatch deduplicated team reply notifications after commit, recover missed work and expose only own appeal notices in app/jobs/regular/dsa_appeal_delivery.rb, app/jobs/scheduled/dsa_delivery_sweep.rb and app/controllers/dsa_appeals_controller.rb.
- [ ] T026 [US1] Pass exact decision through app/models/post.rb, lib/post_destroyer.rb, app/services/user_silencer.rb, lib/reviewable_moderation_actions.rb and app/mailers/user_notifications.rb to lib/dsa/appeal_instructions.rb for localized post and account messages and emails after commit.
- [ ] T027 [US1] Share live eligibility including pending application across app/controllers/session_controller.rb, app/controllers/users/omniauth_callbacks_controller.rb, lib/auth/result.rb and lib/auth/default_current_user_provider.rb. Preserve normal session duration and existing non-browser exclusions.
- [ ] T028 [US1] Enforce the plan allowlist before bootstrap on every request in app/controllers/application_controller.rb and config/initializers/004-message_bus.rb, redirect unrelated HTML, deny unrelated APIs and invalidate ineligible restricted sessions.
- [ ] T029 [US1] Wire member and case routes in frontend/discourse/app/routes/app-route-map.js and minimal navigation in frontend/discourse/app/templates/application.gjs, suppressing ordinary preloads, subscriptions and polling in restricted mode.
- [ ] T030 [US1] Build accessible responsive list, case timeline, notifications, download and FormKit composer with quotes, preview, draft resume, evidence limits and read-only closure in frontend/discourse/app/templates/my-appeals.gjs and frontend/discourse/app/templates/appeals-case.gjs with config/locales/client.en.yml and app/assets/stylesheets/common/base/appeals.scss.

## Phase 4: User Story 2 — Contest a notice outcome or represent a party (P1)

**Goal and independent test** Close a notice with No action. Verify reporter and unrelated addresses in separate browsers, contribute concurrently to one case and renew expired access without losing history.

- [ ] T031 [P] [US2] Check staff-only PM disposition, replay, reported target and reporter mail in spec/requests/dsa_notices_controller_spec.rb.
- [ ] T032 [P] [US2] Check entry and verification contracts, throttling, code consumption, isolation, renewal, logout and concurrent joins in spec/requests/dsa_appeal_access_spec.rb.
- [ ] T033 [P] [US2] Exercise both browser roles, localized entry and shared evidence in frontend/discourse/tests/acceptance/guest-appeals-test.js.
- [ ] T034 [P] [US2] Check digest timing, retry and mailbox deduplication in spec/jobs/dsa_appeal_delivery_spec.rb.
- [ ] T035 [US2] Add No action to the staff PM in frontend/discourse/app/components/dsa-no-action.gjs and mount it in frontend/discourse/app/components/post.gjs. Wire config/routes.rb and app/controllers/dsa_notices_controller.rb to app/services/dsa/close_notice.rb for idempotent reported-post disposition, facts, ground, actor and linked outcome mail using appeal instructions.
- [ ] T036 [US2] Reuse notice codes, mail and limits with atomic Redis consumption in app/services/dsa/verify_appeal_access.rb per data-model.md `challenges.purpose`, `challenges.reference`, `challenges.address`, `challenges.token`. Apply research.md lifetime and attempt rules.
- [ ] T037 [US2] Match linked submitters or admit representatives, log joins and renew or revoke browser access in app/models/dsa/grant.rb and lib/guardian/dsa_appeal_guardian.rb per data-model.md `grants.party_id`, `grants.decision_id`, `grants.digest`, `grants.verified_at`, `grants.expires_at` and browser cookie rules.
- [ ] T038 [US2] Wire public shells, challenge, verification and logout in config/routes.rb, app/controllers/dsa_appeal_access_controller.rb and app/controllers/session_controller.rb. Scope all existing case helpers to the verified principal and negotiate supported browser locale with site fallback.
- [ ] T039 [US2] Add reference entry and direct-link verification forms to frontend/discourse/app/templates/appeals.gjs and frontend/discourse/app/templates/appeals-case.gjs with translated sharing warning before contribution in config/locales/client.en.yml. Preserve original submission language.
- [ ] T040 [US2] Batch guest replies by case and mailbox with locked hourly scheduling and localized case links in app/jobs/regular/dsa_appeal_delivery.rb and app/mailers/dsa_appeal_mailer.rb per data-model.md `parties.digest_cursor`, `parties.last_sent_at`.

## Phase 5: User Story 3 — Decide an appeal independently (P1)

**Goal and independent test** Seed each decision type and parties. Compare original actor and independent reviewer access, confirm each remedy and inspect actual measures, staff history and anonymous party communications through retry and closure.

- [ ] T041 [P] [US3] Exercise scoped queue, detail, claim, assignment and decision contracts including original admins, membership changes, empty pools and filters in spec/requests/dsa_appeal_reviews_spec.rb.
- [ ] T042 [P] [US3] Race confirmation against another confirmation and replies, checking every allowed and invalid matrix option in spec/services/dsa/confirm_appeal_spec.rb.
- [ ] T043 [P] [US3] Verify every actual remedy, expired and superseded cases, interrupted recovery, retry cutoff and single effects in spec/jobs/dsa_appeal_application_spec.rb.
- [ ] T044 [P] [US3] Compare staff and party timelines, attachment metadata, HTML, messages and final recipient deliveries in spec/system/dsa_appeal_review_spec.rb.
- [ ] T045 [P] [US3] Check queue filters, disabled options, confirmation and distinct application states in frontend/discourse/tests/acceptance/review-appeals-test.js.
- [ ] T046 [US3] Route at filing and implement locked claim and assignment in app/services/dsa/submit_appeal.rb and app/services/dsa/assign_appeal.rb per data-model.md `appeals.routed_group_ids`, `appeals.assignee_id`, `appeals.status`. Enforce FR-14–15 fallback, reassignment rights, independence and live membership, block unknown actors pending provenance resolution and alert admins when unstaffed.
- [ ] T047 [US3] Import deduplicated review history and statement into lib/dsa/case_projection.rb with full FR-16 staff chronology and authorized team replies through app/services/dsa/submit_appeal.rb.
- [ ] T048 [US3] Implement locked assignee revalidation, explicit confirmation, matrix validation, thread freeze and atomic effect enqueue record in app/services/dsa/confirm_appeal.rb per data-model.md `appeals.reviewer_id`, `appeals.outcome`, `appeals.reason`, `appeals.revised_end_at`, `appeals.confirmed_at`.
- [ ] T049 [US3] Implement system-attributed adapters in lib/dsa/appeal_remedies.rb for uphold, unhide, recover, recover then hide, end or shorten restrictions, re-registration invitation and linked review reopening or creation. Suppress identifying default messages.
- [ ] T050 [US3] Lock target and application, compare generations, checkpoint multi-step effects and record safe no-ops or reconciliation in app/services/dsa/apply_appeal.rb per data-model.md `applications.state`, `applications.disposition`, `applications.applied_at`.
- [ ] T051 [US3] Attempt immediately after commit, sweep missed work and retry with capped backoff through confirmation plus 24 hours in app/jobs/regular/dsa_appeal_application.rb and app/jobs/scheduled/dsa_application_sweep.rb per data-model.md `applications.attempts`, `applications.next_attempt_at`, `applications.last_error`. Flag outstanding failures and finish confirmed effects after disablement.
- [ ] T052 [US3] Log assignments, decisions and applications via lib/staff_action_logger.rb per data-model.md `staff_history.decision`, `staff_history.event_time`, `staff_history.actor`, `staff_history.action`. Send immediate team outcome and reason once to every party by notification or email in app/jobs/regular/dsa_appeal_delivery.rb.
- [ ] T053 [US3] Expose preloaded cursor queue with status, type and minimum age, staff detail, claim, assignment and confirmation with actual application state in config/routes.rb and app/controllers/dsa_appeal_reviews_controller.rb.
- [ ] T054 [US3] Add Review navigation, filters, timeline, evidence, replies, assignment and confirmed reason form with valid choices and application feedback in frontend/discourse/app/routes/app-route-map.js and frontend/discourse/app/templates/review/appeals.gjs. Link related reviews by affected ID from frontend/discourse/admin/templates/admin-user/index.gjs and localize in config/locales/client.en.yml.

## Phase 6: User Story 4 — Account for moderation outcomes (P2)

**Goal and independent test** Seed two local years with unfiled, open and decided rows. Reconcile every filtered register row with CSV and independently calculated dashboard values. Disable publication and verify admin access persists.

- [ ] T055 [P] [US4] Cover all three transparency contracts, field allowlist, ordering, blank values, CSV safety, permissions, filters and aggregate denominators in spec/requests/dsa_appeal_reports_spec.rb.
- [ ] T056 [P] [US4] Check public pagination, admin filters, export and register toggle in frontend/discourse/tests/acceptance/appeals-reporting-test.js.
- [ ] T057 [US4] Implement shared decision left join, local year and outcome filters, stable descending cursor and exact public projection in lib/dsa/appeal_report.rb. Floor elapsed display days and compute PostgreSQL filed counts, overturn percentages and precise medians by original type per contract.
- [ ] T058 [US4] Wire config/routes.rb, app/controllers/dsa_appeal_register_controller.rb and app/controllers/admin/appeals_controller.rb for toggle-gated public rows, admin-only dashboard and formula-safe streamed CSV over all matching rows.
- [ ] T059 [US4] Build translated responsive register and admin dashboard with synchronized filters, CSV and settings access in frontend/discourse/app/templates/appeals-register.gjs and frontend/discourse/admin/templates/appeals.gjs. Register navigation in frontend/discourse/app/routes/app-route-map.js and frontend/discourse/admin/routes/admin-route-map.js with config/locales/client.en.yml.

## Phase 7: Polish and cross-cutting concerns

- [ ] T060 [P] Check changed serializer fields against frontend/discourse/app/data/ and update corresponding Fields interfaces and frontend/discourse/type-tests/ files where affected. Run pnpm lint:types against frontend/discourse/package.json.
- [ ] T061 [P] Inspect multi-year plans and query counts for lib/dsa/appeal_report.rb and app/controllers/dsa_appeal_reviews_controller.rb, checking bounded memory, preload behavior and cursor stability.
- [ ] T062 Add the GA activation suggestion for eligible configured admins in frontend/discourse/admin/templates/appeals.gjs and the admin landing page frontend/discourse/admin/templates/admin/dashboard.gjs with config/locales/client.en.yml. Confirm disablement hides surfaces, restores fallback and retains records.
- [ ] T063 Run all new specs and existing DSA regressions, QUnit and desktop/mobile walkthroughs in specs/001-moderation-appeals/quickstart.md. Run bin/lint --fix on changed implementation files and resolve failures.
- [ ] T064 Record partner privacy review, unaided filing, anonymity, remedy matrix and two-year reconciliation evidence in specs/001-moderation-appeals/quickstart.md for the February beta and April GA targets. Track backlog, failed effects and SC-01–02 mature cohorts and 60-day mailbox comparisons including zero baselines as data becomes available.

## Dependencies and execution order

Setup → foundation → US1 → {US2, US3, US4} → integrated validation. US2 and US3 can use seeded counterparts after US1. US4 can use seeded outcomes until US3 is integrated. Run live end-to-end checks after all three converge. Serialize edits to shared routes, translations, submission and delivery code. Apply migrations in timestamp order even when authored concurrently.

## Parallel examples by story

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T014–T018 split request, service, system, browser and instruction checks |
| US2 | T031–T034 split notice, grant, browser and digest checks |
| US3 | T041–T045 split policy, confirmation, application, privacy and queue checks |
| US4 | T055 and T056 split HTTP and browser checks |

## Implementation strategy

Validate T001–T030 as the member MVP on a disposable site with seeded review activity. Keep rollout off until guest participation and independent remedies work together. Add reporting, reconcile historical data and run the release checks before partner rollout. Monitor service targets without automatically closing overdue cases.
