---
description: "Implementation tasks for Moderation appeals"
---

# Tasks — Moderation appeals

**Design inputs** — [spec](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [validation guide](quickstart.md).

**Paths** — Relative to the repository root. Migration paths use `<timestamp>` for the version assigned at implementation. Field citations use the entity and logical field names in [data-model.md](data-model.md).

## Phase 1 — Setup

- [X] T001 Prepare the existing core development stack using `Gemfile`, `package.json`, and `specs/001-moderation-appeals/quickstart.md`, including PostgreSQL, Redis, jobs and captured mail. Use the repository’s applicable Discourse skills during implementation.
- [X] T002 Add admin-only settings and translations in `config/site_settings.yml`, `config/locales/server.en.yml`, and `app/validators/appeal_settlement_links_validator.rb` for DSA-dependent enablement, appeals group, category routing, filing window, register and safe Article 21 links.

## Phase 2 — Foundational prerequisites

- [X] T003 Stage decision columns, notice links and a row-locked yearly counter in `db/migrate/<timestamp>_add_appeal_fields_to_dsa_statements.rb`, `app/models/dsa_statement_of_record.rb`, and `app/models/dsa_decision_year_counter.rb`. Implement `data-model.md` fields `Recorded decision.Existing DSA statement UUID and payload`, `Recorded decision.UTC decision time`, `Recorded decision.year and sequence`, `Recorded decision.stable reference`, `Recorded decision.typed action and target`, `Recorded decision.original actor`, `Recorded decision.exact effect lineage`, `Recorded decision.original reviewable and optional category`, `Recorded decision.affected user or deleted-account access identity`, `Recorded decision.decision-time facts/content`, `Recorded decision.safe public rule key`, `Recorded decision.recorded eligibility and deadline`, `Recorded decision.Many-to-many notice links`, `Year counter.Decision year` and `Year counter.last allocated sequence`.
- [X] T004 Implement deterministic UTC timestamp/UUID backfill, coordinated catch-up, uniqueness and staged enforcement in `lib/tasks/dsa_appeal_references.rake`, `app/services/dsa_statement_of_record/allocate_reference.rb`, and `db/post_migrate/<timestamp>_enforce_dsa_decision_references.rb`. Preserve historical reference-only eligibility and detect approaching yearly sequence exhaustion.
- [X] T005 Capture decision facts, actor, origin category and exact action identity at issuance in `app/models/reviewable.rb`, `app/services/dsa_statement_of_record/record_decision.rb`, `app/services/user_suspender.rb`, `app/services/user_silencer.rb`, `app/services/user_destroyer.rb`, `lib/post_destroyer.rb`, and `app/models/post.rb`. Coordinate ordinary moderation writers with appeal application through shared target locks and action lineage. Persist enablement and deadline at issuance.
- [X] T006 Create the shared appeal schema and indexes in `db/migrate/<timestamp>_create_moderation_appeal_cases.rb` and state rules in `app/models/moderation_appeal.rb`. Implement `data-model.md` fields `Appeal.Unique statement ID`, `Appeal.filing time`, `Appeal.route source and category or group`, `Appeal.optional assigned reviewer`, `Appeal.review status`, `Appeal.decision time`, `Appeal.outcome`, `Appeal.reason`, `Appeal.optional lighter end time`, and `Appeal.reviewer ID`. Index route, status and age for stable pagination.
- [X] T007 Add typed case principals and current access policies in `lib/guardian/appeal_guardian.rb` and `app/models/appeal_party.rb`. Implement `data-model.md` fields `Party, invitation and grant.Party belongs to decision`, `Party, invitation and grant.role`, and `Party, invitation and grant.user ID or normalized verified address as applicable`, including per-decision identity deduplication. Define party versus staff access and the shared evidence visibility rule.
- [X] T008 Add shared case events and durable delivery intent in `db/migrate/<timestamp>_create_appeal_events_and_deliveries.rb`, `app/models/appeal_case_event.rb`, and `app/models/appeal_delivery.rb`. Implement `data-model.md` fields `Case event and delivery.Case`, `Case event and delivery.event type`, `Case event and delivery.actor`, `Case event and delivery.timestamp`, `Case event and delivery.typed attributes`, `Case event and delivery.unique event, recipient and channel`, and `Case event and delivery.digest schedule`. Index events by case and time.

## Phase 3 — US1 Appeal a moderation decision (P1)

**Goal** — Members can file and follow an appeal from the decision message, including during suspension.

**Independent test** — Suspend a member from a flagged post. Follow the message, sign in normally and verify restricted navigation, exact-decision filing, and case-only drafts, uploads and notifications. Check filing before and at the deadline, after suspension expires, and under concurrent requests.

- [X] T009 [P] [US1] Specify the member list, case, filing, submissions and case utility HTTP contracts in `spec/requests/appeals_controller_spec.rb`, including response codes, deadline boundary, concurrent duplicates, content limits, no-store and object-level access.
- [X] T010 [P] [US1] Cover suspended sign-in completion, eligibility changes, direct HTML/JSON/action restrictions and restricted client navigation in `spec/system/moderation_appeals_spec.rb`, `spec/requests/appeal_sessions_spec.rb`, and `frontend/discourse/tests/acceptance/appeals-test.js`.
- [X] T011 [US1] Implement case-owned submissions, ordered evidence, temporary uploads and drafts in `db/migrate/<timestamp>_create_appeal_submissions.rb` and `app/models/appeal_submission.rb`, `app/models/appeal_draft.rb`, and `app/models/appeal_evidence.rb`. Implement `data-model.md` fields `Submission and draft.Appeal`, `Submission and draft.author or staff actor`, `Submission and draft.raw and cooked body`, `Submission and draft.timestamps`, `Submission and draft.Draft key`, `Evidence.Submission`, `Evidence.kind`, `Evidence.order`, `Evidence.scoped upload or external URL or forum source ID`, `Evidence.captured author/date/category/text`, and `Evidence.Temporary uploads`. Index submissions by case and time.
- [X] T012 [US1] Implement atomic filing and open-case replies in `app/services/appeals/file.rb` and `app/services/appeals/submit.rb`. Enforce `data-model.md` rules for `Recorded decision.recorded eligibility and deadline`, `Appeal.Unique statement ID`, `Appeal.review status`, `Submission and draft.raw and cooked body`, and `Evidence.Submission` using server-side explanation and per-submission evidence validation. Return the existing authorized case on a filing race.
- [X] T013 [US1] Implement shared evidence capture and read-time disclosure in `app/services/appeals/capture_evidence.rb` and `app/serializers/appeal_evidence_serializer.rb`. Enforce `data-model.md` fields `Evidence.scoped upload or external URL or forum source ID` and `Evidence.captured author/date/category/text`. Use safe external previews, persist eligible post snapshots and suppress restricted text and metadata after confidentiality changes or party joins.
- [X] T014 [US1] Add a distinct browser appeal session after successful normal authentication through `app/controllers/session_controller.rb`, `app/controllers/users/omniauth_callbacks_controller.rb`, `lib/discourse_connect_provider.rb`, and `lib/auth/appeal_session.rb`. Cover password, second-factor, passkey, email, OmniAuth and DiscourseConnect completion where configured. Recompute suspension and eligibility and expire access on sign-out, suspension end or loss of eligibility.
- [X] T015 [US1] Gate requests and boot data in `app/controllers/application_controller.rb`, `lib/auth/default_current_user_provider.rb`, and `app/serializers/appeal_bootstrap_serializer.rb`. Allow only case functions in appeal mode, redirect ordinary HTML, reject ordinary APIs/actions and scope live updates. Keep API and user API key authentication subject to the ordinary suspended-user guard.
- [X] T016 [US1] Wire member entry, case read, filing and reply routes in `config/routes.rb` and `app/controllers/appeals_controller.rb`. Build the shared decision panel, conversation, status and Article 21 links using `app/serializers/appeal_case_serializer.rb`. Apply team attribution, scoped lookup, CSRF and no-store as specified. Stop new filing when appeals are disabled and preserve authorized follow-up on open cases while DSA reporting remains enabled.
- [X] T017 [US1] Implement case-only draft, upload, preview and notification actions from the interface contract in `app/controllers/appeal_case_resources_controller.rb` and `app/services/appeals/store_upload.rb`. Enforce `data-model.md` fields `Submission and draft.Draft key` and `Evidence.Temporary uploads`, including pre-filing access, tenant-private storage even with secure uploads off, and authorization on each read. Scope read acknowledgements, previews and quote access to the case.
- [X] T018 [US1] Add My appeals, restricted shell and shared case UI in `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/templates/user/appeals.gjs`, `frontend/discourse/app/templates/appeals/case.gjs`, and `frontend/discourse/app/components/appeals/case-composer.gjs`. Reuse FormKit, standard formatting and authorized quotes. Render translated status, availability and evidence cards.
- [X] T019 [US1] Wire post-commit decision delivery in `app/services/appeals/notify_recorded_decision.rb`, `app/jobs/regular/appeal_decision_notice.rb`, `config/locales/server.en.yml`, and `lib/dsa/appeal_instructions.rb`. Connect suspension and silence PM/email, hidden and removed post PMs, and carry private affected-party access in deletion notices. Preserve configured chat and disabled-feature email instructions.

## Phase 4 — US2 Contest a notice outcome (P1)

**Goal** — Notice submitters can use a verified browser grant to contest No action and participate in the shared case.

**Independent test** — Close a report with several accountless notices, verify a matching email, file and reply. Check address privacy, wrong email and browser denial, hourly digest limits and fresh verification after 30 days.

- [X] T020 [P] [US2] Test No action close-out, matching email grants, challenge request/confirmation, 30-day expiration and accountless submissions in `spec/requests/appeal_verifications_spec.rb` and `spec/system/notice_appeals_spec.rb`.
- [X] T021 [US2] Add the visible No action close-out in `app/models/reviewable_flagged_post.rb`, `app/services/dsa/close_notice_without_action.rb`, `frontend/discourse/app/components/dsa-moderation.gjs`, and `app/mailers/dsa_notice_mailer.rb`. Record against the reported post, link all matching notices and send post-commit outcome messages with eligible appeal details.
- [X] T022 [US2] Implement challenge and grant issuance/redemption in `app/services/appeals/request_verification.rb`, `app/services/appeals/confirm_verification.rb`, `app/models/appeal_browser_grant.rb`, and `db/migrate/<timestamp>_create_appeal_browser_grants.rb`. Enforce `data-model.md` fields `Party, invitation and grant.user ID or normalized verified address as applicable`, `Party, invitation and grant.token digests`, `Party, invitation and grant.expiry where applicable`, `Party, invitation and grant.binding to a decision`, and `Party, invitation and grant.A grant belongs to a verified party`. Reuse DSA verification patterns with separate rate-limited, expiring, single-use browser-bound challenges. Recognize deleted-account affected parties through their private decision access.
- [X] T023 [US2] Wire verification and accountless entry in `config/routes.rb`, `app/controllers/appeal_verifications_controller.rb`, `app/controllers/appeals_controller.rb`, and `frontend/discourse/app/templates/appeals/index.gjs`. Reuse the case UI with generic verification responses, opaque browser grants, browser-preferred supported locale and private email addresses.
- [X] T024 [US2] Deliver accountless new-reply digests from durable events in `app/jobs/regular/appeal_reply_digest.rb` and `app/mailers/appeal_mailer.rb`. Rate-limit across cases per recipient, include authorized case links, and render shared content using the party projection.

## Phase 5 — US4 Review and resolve an appeal independently (P1)

**Goal** — Independent reviewers can act on routed cases and parties receive the reason and actual application status.

**Independent test** — Seed or file cases for each decision type. Exercise category and fallback routing, deny the original decision-maker even as admin, apply every supported outcome, inject retryable failures and compare staff views with party pages and downloads.

- [X] T025 [P] [US4] Test staff list, detail, pickup, reassignment and decision contracts and the shared HTML download in `spec/requests/review/appeals_controller_spec.rb` and `spec/requests/appeal_downloads_spec.rb`, including stale assignments, invalid outcomes and identity protections.
- [X] T026 [P] [US4] Cover all outcome matrix cells, later independent actions, retry and notification deduplication in `spec/services/appeals/apply_outcome_spec.rb` and `spec/jobs/appeal_application_spec.rb`.
- [X] T027 [US4] Route filing and authorize staff operations via `app/services/appeals/route_case.rb`, `app/services/appeals/assign.rb`, `app/services/appeals/file.rb`, and `lib/guardian/appeal_guardian.rb`. Prefer eligible independent category reviewers, fall back to appeals group, and leave pending for admin handling if needed. Lock pickup, release and reassignment, apply current permissions, and log reassignment with actor and case in `app/services/staff_action_logger.rb`.
- [X] T028 [US4] Create outcome application state in `db/migrate/<timestamp>_create_appeal_applications.rb` and `app/models/appeal_application.rb`. Implement `data-model.md` fields `Application.Unique appeal`, `Application.state`, `Application.attempt count and timestamps`, `Application.retry deadline`, `Application.safe result class`, `Application.internal error` and `Application.A linked review item`.
- [X] T029 [US4] Implement locked confirmation and decision in `app/services/appeals/decide.rb`. Enforce the current independent assignment, supported matrix inputs and reason, close submissions and persist the decision, application intent and staff audit. Implement the transition rules for `data-model.md` fields `Appeal.review status`, `Appeal.decision time`, `Appeal.outcome`, `Appeal.reason`, `Appeal.optional lighter end time` and `Appeal.reviewer ID`.
- [X] T030 [US4] Implement the full outcome matrix in `app/services/appeals/apply_outcome.rb` using T005 lineage and locks. Preserve later actions, record valid no-ops, recover-and-hide atomically, queue a deletion registration invitation, and create or reuse a current review item for No action with the appeal linked. Commit effects, audit and delivery intent together and defer broadcasts until commit.
- [X] T031 [US4] Run durable retries and deliver decision reasons and application updates in `app/jobs/regular/appeal_application.rb`, `app/jobs/scheduled/retry_appeal_applications.rb`, `app/jobs/regular/appeal_delivery.rb`, and `app/mailers/appeal_mailer.rb`. Enforce the 24-hour window and pending/retrying/failed/applied projection from `data-model.md` fields `Application.state` and `Application.retry deadline`, with deduplicated member/email deliveries.
- [X] T032 [US4] Add staff list and detail plus pickup, reassignment and decision endpoints in `config/routes.rb`, `app/controllers/review/appeals_controller.rb`, and `app/serializers/review_appeal_serializer.rb`. Wire authorized reviewer replies through the shared submission service with team attribution. Scope queue filters and serialize staff-only history, flags, scores, notes, assignments, joins, submissions, evidence and application events.
- [X] T033 [US4] Add Review → Appeals filters, pickup, reassignment, staff replies and confirmation UI in `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/templates/review.gjs`, `frontend/discourse/app/templates/review/appeals/index.gjs`, and `frontend/discourse/app/templates/review/appeals/show.gjs`. Render outcome/application state and original decision context with translated labels.
- [X] T034 [US4] Add sanitized, no-store HTML attachment in `app/controllers/appeal_downloads_controller.rb`, `app/views/appeal_downloads/show.html.erb`, and `config/routes.rb`. Reuse the shared party projection in `app/serializers/appeal_case_serializer.rb` for parties and reviewers, applying team attribution and suppressing protected identities, evidence metadata and staff-only events across pages, files and messages.

## Phase 6 — US3 File through a representative (P2)

**Goal** — A private invitation gives a verified representative access to the same case as the affected party.

**Independent test** — Forward a decision invitation to a separate browser and verify a different address. File as the representative and confirm both parties see the same conversation. Try the public reference with unrelated email and verify access is denied.

- [X] T035 [P] [US3] Test invitation issuance, forwarded redemption, wrong-case access and public-reference denial in `spec/requests/appeal_invitations_spec.rb` and `spec/system/representative_appeals_spec.rb`.
- [X] T036 [US3] Implement invitations in `db/migrate/<timestamp>_create_appeal_invitations.rb`, `app/models/appeal_invitation.rb`, `app/services/appeals/issue_invitation.rb`, and `app/services/appeals/confirm_verification.rb`. Implement `data-model.md` fields `Party, invitation and grant.Separate revocable invitation and browser grant records`, `Party, invitation and grant.token digests`, `Party, invitation and grant.expiry where applicable` and `Party, invitation and grant.binding to a decision`. Verify the representative’s own email, join as a case party, and recalculate evidence disclosure.
- [X] T037 [US3] Add party invitation issuance and decision-message invitation links in `config/routes.rb`, `app/controllers/appeal_invitations_controller.rb`, `app/services/appeals/notify_recorded_decision.rb`, and `frontend/discourse/app/templates/appeals/case.gjs`. Remove secrets from URLs after redemption and keep them out of logs, analytics and referrers. Enforce the disabled-feature issuance policy.

## Phase 7 — US5 Report appeal activity (P2)

**Goal** — Visitors can filter safe public decision rows and admins can export the same rows and view activity metrics.

**Independent test** — Seed appealed and unappealed decisions across UTC years and multiple pages. Compare public and CSV fields and rows for each filter, check admin-only metrics, and verify that private material cannot enter rule labels.

- [X] T038 [P] [US5] Test register, CSV and dashboard HTTP contracts in `spec/requests/appeals_register_spec.rb` and `spec/requests/admin/appeals_controller_spec.rb`, covering toggles, role checks, filters, projection parity and known metric calculations.
- [X] T039 [US5] Create the common allowlisted query in `app/queries/appeals/register.rb` with stable pagination, UTC year and outcome filters, and translated finite rule mapping in `config/locales/server.en.yml`. Implement `data-model.md` fields `Register entry.Derived from eligible decisions and appeals`, `Register entry.Reference`, `Register entry.decision date and type`, `Register entry.safe rule label`, `Register entry.appealed boolean`, `Register entry.outcome` and `Register entry.optional whole elapsed days`.
- [X] T040 [US5] Expose the public register in `config/routes.rb`, `app/controllers/appeals_register_controller.rb`, `frontend/discourse/app/routes/app-route-map.js`, and `frontend/discourse/app/templates/appeals/register.gjs`.
- [X] T041 [US5] Add admin-only streamed CSV and SQL activity aggregates in `app/controllers/admin/appeals_controller.rb`, `app/queries/appeals/activity.rb`, and `config/routes.rb`. Export the shared filtered projection in bounded batches across all pages. Calculate filed counts, overturn share among decided appeals and median filing-to-decision by decision type.
- [X] T042 [US5] Add admin dashboard navigation, metrics and export controls in `frontend/discourse/admin/routes/admin-route-map.js` and `frontend/discourse/admin/templates/appeals.gjs`. Link the core appeals settings and apply the register toggle to export availability.

## Phase 8 — Polish and cross-cutting validation

- [X] T043 Validate enable/disable transitions across new filing, invitation issuance, fallback instructions, public reporting and authorized open-case follow-up in `spec/system/moderation_appeals_spec.rb` and `specs/001-moderation-appeals/quickstart.md`.
- [X] T044 Validate query plans and representative history in `app/queries/appeals/register.rb`, `app/queries/appeals/activity.rb`, and `app/controllers/review/appeals_controller.rb`. Check stable pagination, bounded export memory and preloads.
- [X] T045 Implement the GA appeal-email enablement notice in `frontend/discourse/admin/components/appeals-enablement-notice.gjs` and `config/locales/client.en.yml`. Wire it into the existing admin notice surface for eligible sites and verify admin-only visibility.
- [X] T046 Run focused suites, `bin/lint --fix` on changed source and the full matrix and privacy acceptance checks in `specs/001-moderation-appeals/quickstart.md`.
- [ ] T047 Use `specs/001-moderation-appeals/quickstart.md` as the hosted release runbook. Coordinate the 8 February 2027 design-partner beta and weekly calls, measure turnaround, appeal email volume and unassisted filing against SC-001–SC-003, and use matrix/privacy acceptance and notice verification for the 6 April 2027 GA. Record release measurements in the runbook as they become available.


The yearly counter is allocated by a PostgreSQL insert trigger so the final backfill and live allocation share the same database lock across application versions. Suspended sessions use a server-rendered appeals shell with the same case projection and access checks as the Ember pages. The local validation passed 66 Rails examples, the focused QUnit run, the frontend build, and lint on changed source. The hosted rollout and partner measurements remain pending in the validation guide.

## Dependencies and execution order

```text
Setup → Foundation
Foundation → US1 → US2 → US3
US1 → US4 (use seeded cases or member filing)
Foundation → US5 (use seeded decisions and appeals)
US1 + US2 + US4 + US3 + US5 → cross-cutting validation and rollout
```

Implement P1 phases in spec order (US1, US2, US4), then P2 (US3, US5). Test-writing tasks marked [P] can start at their phase’s prerequisites and use fixtures. Write the contract expectations before their corresponding implementation. US4 decision/application logic is independent of email verification. Complete US2 before validating accountless outcome delivery and US4 before end-to-end performance and metrics validation with real outcomes. Coordinate shared edits to routes, translations and case projections in task order.

### Parallel examples by story

- **US1** — T009 HTTP contract tests and T010 restricted-session coverage.
- **US2** — T020 verification acceptance tests can be authored while preparing independent UI/mail test data, and alongside US4 test work.
- **US4** — T025 staff/download contracts and T026 outcome and retry coverage.
- **US3** — T035 invitation coverage can be authored alongside US5 reporting coverage after US2.
- **US5** — T038 reporting coverage can be authored with fixtures alongside US1 or US4 test work after Foundation. Keep shared route edits sequential.

## Implementation strategy

1. Complete Setup, Foundation and US1 for the first demo. Validate the member journey and keep public rollout gated while the remaining P1 workflows are incomplete.
2. Add US2 and US4 for the full P1 scope. Verify that both party types can file and receive independently decided, applied outcomes.
3. Add US3 and US5 as separate increments. Run the cross-cutting acceptance checks before release operations.
