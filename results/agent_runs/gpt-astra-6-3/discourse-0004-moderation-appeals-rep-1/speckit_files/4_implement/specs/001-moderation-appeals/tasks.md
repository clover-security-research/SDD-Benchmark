# Tasks: Moderation appeals

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [HTTP contract](contracts/http.md) and [validation guide](quickstart.md).

Paths start at repository root. Each [P] task can run alongside its indicated peers after prerequisites. Story labels follow spec.md. Apply the HTTP contract's response codes, CSRF, input filtering, localization and no-store rules throughout. Use Service::Base for business operations, Guardian for access, FormKit and UI kit for localized controls. Each checkpoint exercises the mandatory acceptance scenarios.

## Phase 1: Setup

Prepare the existing core application for site-local development.

- [ ] T001 Prepare disposable development and test databases, workers, mail capture and secure sign-in providers per specs/001-moderation-appeals/quickstart.md
- [X] T002 [P] Trace successful action, classification and notification timing in app/models/reviewable.rb and app/models/dsa_statement_of_record.rb against research.md
- [X] T003 [P] Map session and mounted request boundaries in lib/auth/default_current_user_provider.rb and config/application.rb before installing restricted access

## Phase 2: Foundational prerequisites

Block all stories until capture, reconciliation, access policy and durable event storage are available.

- [X] T004 [P] Define admin-only activation, DSA dependency, window, routing, group, publication and validated Article 21 settings in config/site_settings.yml with descriptions in config/locales/server.en.yml per FR-01/05/14/20
- [X] T005 [P] Create additive site-local tables, owned foreign keys, indexes and uniqueness guards for all durable entities in data-model.md in db/migrate/20261223090000_create_dsa_appeals.rb
- [X] T006 Implement transactional allocation, exhaustion warning and capacity handling in app/models/appeal_year_counter.rb per data-model.md Year counter.year and Year counter.last allocated number
- [X] T007 Implement identity, provenance, eligibility and historical retention in app/models/appeal_decision.rb per data-model.md Decision.statement UUID, Decision.reference, Decision.decided_at, Decision.year, Decision.kind, Decision.rule label, Decision.facts, Decision.reviewable, Decision.category, Decision.original actor, Decision.affected user, Decision.retained encrypted contact, Decision.target type/id, Decision.action history id or version, Decision.original restriction end, Decision.sanitized content snapshot, Decision.gap reason and Decision.deadline
- [X] T008 Capture pre-action context in app/models/reviewable.rb and persist with successful record! in app/models/dsa_statement_of_record.rb via app/services/dsa/appeals/record_decision.rb, updating controlled rules on classify! and retaining exact actor provenance
- [X] T009 Reserve annual historical ranges at a fixed cutoff before concurrent live allocation in app/services/dsa/appeals/reserve_references.rb and backfill resumably by creation time and UUID in app/jobs/regular/backfill_appeal_decisions.rb, reconciling counts, gaps and exact versions before enabling access
- [X] T010 [P] Implement identity deduplication and encrypted contact lookup in app/models/appeal_party.rb per data-model.md Party.decision, Party.role, Party.user id, Party.encrypted verified email, Party.normalized lookup digest, Party.source notice, Party.inviting party and Party.admitted_at
- [X] T011 [P] Implement state and receiving group associations in app/models/appeal.rb per data-model.md Appeal.decision_id, Appeal.filed_at, Appeal.status, Appeal.assignee, Appeal.team display label, Appeal.outcome, Appeal.final reason, Appeal.reviewer, Appeal.resolved_at, Appeal.proposed_end_at and Appeal.receiving groups
- [X] T012 Implement ordered immutable audit writes in app/models/appeal_event.rb per data-model.md Event.decision, Event.appeal, Event.timestamp, Event.kind, Event.actor, Event.staff details and Event.safe team event data
- [X] T013 Persist transactional outbox rows in app/models/appeal_delivery.rb per data-model.md Delivery.event, Delivery.recipient, Delivery.channel, Delivery.due_at, Delivery.sent_at, Delivery.retry state and Delivery.stable delivery key
- [X] T014 Centralize activation, supported decision, inclusive window, unresolved access, party and reviewer scopes in lib/guardian/appeal_guardian.rb and register in lib/guardian.rb, denying unestablished identities by default
- [X] T015 Wire activation readiness and dated mailbox prompt in app/controllers/admin/dashboard_controller.rb and config/locales/server.en.yml, retaining history and disabling participation on rollback

## Phase 3: User Story 1 - Contest a decision while suspended (P1, MVP)

Goal and independent check — Use quickstart.md steps 1–2 with two decisions. File on one, resume a draft after a seeded reviewer question and simulate removal of the sole suspension. Verify normal access returns and the second decision remains untouched.

- [X] T016 [P] [US1] Allow eligible restricted login across password, code, passkey and social paths in app/controllers/session_controller.rb, lib/auth/result.rb and app/controllers/users/omniauth_callbacks_controller.rb while preserving ordinary denial and lifetimes
- [X] T017 [P] [US1] Implement immutable authorship, Unicode validation and retry deduplication in app/models/appeal_submission.rb per data-model.md Submission.appeal, Submission.party or reviewer, Submission.created_at, Submission.raw, Submission.safe cooked text, Submission.evidence and Submission.request id
- [X] T018 [P] [US1] Implement private upserts and successful-send cleanup in app/models/appeal_draft.rb per data-model.md Draft.decision and Draft.principal
- [X] T019 [P] [US1] Implement frozen card storage in app/models/appeal_evidence.rb per data-model.md Evidence.submission, Evidence.position, Evidence.kind, Evidence.URL, Evidence.private blob key and Evidence.frozen sanitized preview or unavailable state
- [X] T020 [US1] Enforce restricted marker before general dispatch in lib/middleware/appeal_access.rb and config/application.rb with lib/auth/default_current_user_provider.rb, allowing only authorized case operations, assets and session lifecycle, redirecting HTML and denying other API, mounted and realtime traffic, rechecking eligibility and clearing stale access on logout or suspension changes
- [X] T021 [P] [US1] Stage private uploads with site limits and scoped ownership in app/services/dsa/appeals/stage_upload.rb and purge abandoned blobs in app/jobs/scheduled/purge_appeal_uploads.rb
- [X] T022 [P] [US1] Freeze local post or topic opener cards with source metadata, sharing checks, explicit releases, private media copies and opaque unavailable fallback in app/services/dsa/appeals/capture_evidence.rb
- [X] T023 [P] [US1] Fetch external previews via FinalDestination::HTTP with validation per redirect, bounded time and size, no credentials, sanitized output and link fallback in app/services/dsa/appeals/external_preview.rb
- [X] T024 [US1] Lock decision then case in app/services/dsa/appeals/submit.rb, admit affected account, validate first filing or unlimited replies, restrict PrettyText cooking, bind staged items once, deduplicate retries, persist events and enqueue reply deliveries atomically, rejecting terminal writes
- [X] T025 [US1] Build independent team-only projection with sanitized quotes, media, filenames, history, original or gap, actions, settlement links and paginated thread in app/serializers/appeal_case_serializer.rb
- [X] T026 [US1] Expose newest-first My appeals, verification shell, case, draft, upload, submission and guarded evidence streams in config/routes.rb and app/controllers/appeals_controller.rb per contracts/http.md
- [X] T027 [P] [US1] Render chronological script-free HTML attachment from full party projection including final reason in app/views/appeals/file.html.erb and authorize download in app/controllers/appeals_controller.rb
- [X] T028 [P] [US1] Deliver linked case-only member notifications with locked outbox claims and stable keys in app/jobs/regular/deliver_appeal.rb and expose scoped reads in app/controllers/appeal_notifications_controller.rb
- [X] T029 [P] [US1] Pass exact committed reference and deadline through lib/dsa/appeal_instructions.rb and app/mailers/user_notifications.rb for suspension, silence, hiding and removal messages and emails, preserving disabled and chat fallback
- [X] T030 [US1] Register restricted shell, notifications, My appeals list and case navigation in frontend/discourse/app/mapping-router.js, frontend/discourse/app/routes/my-appeals.js and frontend/discourse/app/routes/appeal-case.js without general bootstrap data
- [X] T031 [US1] Build localized case details, cards, status, download and draft composer with quotes, formatting, uploads, combined limits and rejected-edit retention in frontend/discourse/app/components/appeal-case.gjs and config/locales/client.en.yml

## Phase 4: User Story 2 - Challenge a notice outcome or act for a party (P1)

Goal and independent check — Follow quickstart.md step 3 with a reporter, delegate and stranger. Verify shared filing, isolation, expiry, digest timing and redacted downloads using seeded staff replies.

- [X] T032 [P] [US2] Bind confirmed local targets separately from intake PMs in app/models/appeal_decision_notice.rb and app/models/reviewable_dsa_notice.rb per data-model.md Decision notice.decision and Decision notice.Dsa::Notice
- [X] T033 [P] [US2] Implement reusable issuance and atomic redemption in app/models/appeal_invitation.rb per data-model.md Invitation.opaque token digest, Invitation.decision, Invitation.sponsor, Invitation.expiry and Invitation.consumed_at
- [X] T034 [P] [US2] Implement revocable case cookies in app/models/appeal_grant.rb per data-model.md Grant.random browser token digest, Grant.decision, Grant.party and Grant.expiry
- [X] T035 [US2] Lock authorized intake notice, confirm target and reasons, prevent repeat closure, record No action separately from external reporting and bind reporters explicitly for all outcomes in app/services/dsa/appeals/close_notice.rb and app/models/dsa/notice.rb
- [X] T036 [US2] Implement throttled Redis issue and confirmation in app/services/dsa/appeals/verify_address.rb per data-model.md Challenge.decision, Challenge.normalized address, Challenge.invitation, Challenge.browser nonce, Challenge.code digest, Challenge.expiry and Challenge.attempts, matching linked reporters, retained contacts or invited delegates and supporting re-verification
- [X] T037 [US2] Send codes, dated notice results and recipient-private delegation links in app/mailers/appeal_mailer.rb and config/locales/server.en.yml, keeping secrets out of shared messages, logs and referrers
- [X] T038 [US2] Expose staff closure, uniform verification requests, confirmation and party invitations in config/routes.rb and app/controllers/appeal_admissions_controller.rb, checking secure case cookies on every operation in lib/guardian/appeal_guardian.rb and revoking on logout
- [X] T039 [P] [US2] Add staff PM No action confirmation and target selection in frontend/discourse/app/components/dsa-notice-actions.gjs and integrate in frontend/discourse/app/components/admin-post-menu.gjs
- [X] T040 [P] [US2] Add reference entry, fragment exchange via POST, code form and sharing controls in frontend/discourse/app/routes/appeals.js and frontend/discourse/app/components/appeal-verification.gjs, wiring frontend/discourse/app/components/appeal-case.gjs and config/locales/client.en.yml with supported browser locale then site fallback and unchanged authored text
- [X] T041 [P] [US2] Coalesce linked guest reply digests under recipient last-send lock in app/jobs/regular/deliver_appeal.rb with hourly spacing and separate final delivery

## Phase 5: User Story 3 - Decide independently and apply relief (P1)

Goal and independent check — Use quickstart.md step 4 with seeded category cases. Compare the originating admin with a colleague. Race rulings, exercise every remedy and failure path and confirm one effect, complete staff attribution and anonymous party results.

- [X] T042 [P] [US3] Implement durable relief state in app/models/appeal_application.rb per data-model.md Application.appeal, Application.action, Application.target version, Application.pending/applied/failed, Application.attempts, Application.next_attempt_at, Application.last error code and Application.applied_at
- [X] T043 [P] [US3] Snapshot originating moderation groups including flag sanctions at filing in app/services/dsa/appeals/route.rb and app/services/dsa/appeals/submit.rb, falling back per FR-14, alerting admins when no independent recipient exists and reconciling stale assignments in app/jobs/scheduled/reconcile_appeals.rb
- [X] T044 [US3] Enforce current membership, original actor exclusion even for admins, audit-based admin reconciliation for unknown provenance and separate reassignment authority in lib/guardian/appeal_guardian.rb
- [X] T045 [US3] Lock and revalidate pickup and reassignment, eligible target, state changes, team events and staff history in app/services/dsa/appeals/assign.rb
- [X] T046 [US3] Commit one confirmed reasoned ruling by current independent assignee under lock in app/services/dsa/appeals/decide.rb, validating matrix and shorter active end, freezing discussion and recording reviewer history, application and every party's final delivery
- [X] T047 [P] [US3] Implement uphold and guarded post unhide, recover and recover-then-hide in app/services/dsa/appeals/apply_post.rb, deferring publication until final state
- [X] T048 [P] [US3] Implement end or shorten for silence and suspension in app/services/dsa/appeals/apply_restriction.rb, preserving expiry jobs, invalidating sessions and explaining record-only expired or replaced sanctions
- [X] T049 [P] [US3] Queue registration invitation without restoring deleted accounts and reopen No action review with private appeal link in app/services/dsa/appeals/apply_reversal.rb
- [X] T050 [US3] Dispatch immediately after commit in app/jobs/regular/apply_appeal.rb via app/services/dsa/appeals/apply.rb, locking application and target, verifying exact action on each attempt, blocking uncertain provenance, committing system effects, history, event and success together and deferring external work
- [X] T051 [US3] Schedule increasing retries and missed-job recovery for application and delivery in app/jobs/scheduled/reconcile_appeals.rb, continuing confirmed relief through disablement and escalating exhaustion at 24 hours
- [X] T052 [P] [US3] Send separate team-signed outcome, reason and accurate application status to each member or guest in app/jobs/regular/deliver_appeal.rb and app/mailers/appeal_mailer.rb
- [X] T053 [P] [US3] Merge ordered flags, flaggers, scores, actors, notes, statement and all case events with shared cards in app/serializers/appeal_review_serializer.rb
- [X] T054 [US3] Expose scoped queue before pagination, status/type/filing-age filters, detail, pickup, assignment and decision in config/routes.rb and app/controllers/review_appeals_controller.rb and authorize reviewer questions through app/controllers/appeals_controller.rb
- [X] T055 [US3] Add Review → Appeals queue, timeline, shared thread, assignment, reasoned confirmation, allowed dates and separate application status in frontend/discourse/app/mapping-router.js, frontend/discourse/app/templates/review.gjs and frontend/discourse/app/components/appeal-review.gjs with config/locales/client.en.yml
- [X] T056 [US3] Link authorized member cases from frontend/discourse/admin/templates/admin-user.gjs through the scoped review query

## Phase 6: User Story 4 - Publish and reconcile appeal statistics (P2)

Goal and independent check — Seed quickstart.md step 5 across decision years. Reconcile all filtered rows, three filings, 50% overturned and three-day median. Turn off publication and confirm only admins retain reporting.

- [X] T057 [US4] Build one allowlisted all-statement projection including chat and historical rows in app/services/dsa/appeals/register.rb with validated UTC year and outcome filters, stable pagination, blank missing values and exact elapsed days
- [X] T058 [P] [US4] Aggregate by year and type in app/services/dsa/appeals/report.rb using filed counts, decided denominator and continuous unrounded median with empty metrics blank
- [X] T059 [P] [US4] Stream identical ordered fields in batches with formula escaping in app/services/dsa/appeals/export_register.rb
- [X] T060 [US4] Wire publication-gated public register and independent admin CSV and report gates in config/routes.rb, app/controllers/appeals_controller.rb and app/controllers/admin/appeals_controller.rb per contracts/http.md
- [X] T061 [P] [US4] Build localized public filters and paginated register in frontend/discourse/app/mapping-router.js and frontend/discourse/app/templates/appeals-register.gjs with config/locales/client.en.yml
- [X] T062 [US4] Build admin dashboard with matching filters, display rounding and filtered CSV action in frontend/discourse/admin/routes/admin-route-map.js and frontend/discourse/admin/templates/admin-appeals.gjs with config/locales/client.en.yml

## Phase 7: Polish & cross-cutting concerns

Complete before hosted beta. Keep rollout conditional on independent review and reconciled projections.

- [ ] T063 [P] Check keyboard operation, responsive layout and theme contrast across shell, review and reporting in app/assets/stylesheets/common/base/appeals.scss
- [X] T064 [P] Audit party output across all channels against specs/001-moderation-appeals/contracts/http.md, including metadata, quotes, staff-only notes, cache behavior, private files and discovery isolation
- [X] T065 [P] Check EXPLAIN and growing query counts for app/services/dsa/appeals/register.rb and app/controllers/review_appeals_controller.rb, preloading associations and bounding thread, export and historical batches
- [X] T066 Verify changed model payloads against matching Fields interfaces and type tests under frontend/discourse/app/data/ and run bin/lint --fix on changed implementation files
- [ ] T067 Document site-level backlog, relief failures, delivery lag, content-free monitoring, rollback and beta/GA readiness in specs/001-moderation-appeals/quickstart.md and record SC-01–05 cohort measures per step 6 after follow-up

## Dependencies & execution order

Setup → foundation → US1 → {US2, US3} → US4 → polish.

Deploy capture and reserve historical ranges before processing history. Keep activation gated until reconciliation. Within foundation, complete T005 before models, T006–T008 before T009 and T011 before T012–T013. Finish Guardian checks before exposing routes. Within stories, complete models before services, then endpoints and UI. US2 and US3 can use seeded cases independently after US1. Serialize edits to shared routes, Guardian, mail, delivery and locales. Integrate guest delivery and No action reversal before accepting the combined P1 release. Reporting can be developed against seeded outcomes after foundation and reconciled after P1.

## Parallel examples

- **US1** — T016–T019 cover login and separate models. T021–T023 handle independent evidence paths.
- **US2** — T032–T034 cover notice, invitation and grant records. After T038, T039–T041 cover separate UI and delivery files.
- **US3** — T042 and T043 can start together. After T046, split T047–T049 by remedy.
- **US4** — After T057, split T058 and T059. After T060, sequence T061 and T062 because they share a locale file.

## Implementation strategy

Use US1 as the internal MVP with simulated reviewer events. Validate each story against its independent check before integration. Complete all P1 flows before enabling real filings. Reconcile US4 before publishing, then follow the hosted beta on 8 February 2027 and GA prompt on 6 April 2027. Keep confirmed workers running during rollback.

The acceptance scenarios serve as checkpoints. No separate automated test authoring tasks are assumed.

## Validation still outstanding

T001 uses local test substitutes pending live provider setup. T063 has automated browser coverage pending the complete keyboard, viewport and theme matrix. T067 has an operational guide and measurement log in quickstart.md pending the actual partner observation windows.
