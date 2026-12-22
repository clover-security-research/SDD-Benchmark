---
description: "Implementation tasks for Moderation Appeals"
---

# Tasks for Moderation Appeals

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/appeals.md) and [quickstart](quickstart.md)

Paths are relative to the repository root. Use the repository migration generator for timestamped migration paths. In task citations, names after the entity name use the field wording in the data-model table. Load applicable Discourse skills before editing the corresponding implementation or test files.

## Phase 1 — Setup

- [ ] T001 Verify the pinned Ruby and Node toolchains, PostgreSQL, Redis, worker, browser and test inbox using `specs/001-moderation-appeals/quickstart.md`. Use the existing core test and lint runners.

## Phase 2 — Foundational

- [ ] T002 [P] Define the admin-only appeals controls and Article 21 link settings in `config/site_settings.yml` and `config/locales/server.en.yml`. Enforce the reporting dependency, documented defaults and minimum window.
- [ ] T003 [P] Add expandable decision metadata and appeal tables with uniqueness and query indexes in `db/migrate/<timestamp>_add_dsa_appeal_tables.rb`. Implement the storage constraints for `Recorded decision.Existing statement UUID`, `Recorded decision.reference year and sequence`, `Recorded decision.nullable captured snapshot`, `Reference counter.Year`, `Appeal.Unique statement ID`, `Application record.Unique appeal and operation key` and `Register entry.Computed projection of statement and optional appeal` from [data-model.md](data-model.md).
- [ ] T004 Implement per-site locked annual allocation in `app/models/dsa/reference_counter.rb`, `app/models/dsa_statement_of_record.rb` and `app/services/dsa/allocate_decision_reference.rb`. Format DSA references, persist the decision year and handle sequence exhaustion without wrapping. Implement `Reference counter.last allocated sequence` and `Recorded decision.reference year and sequence` from [data-model.md](data-model.md).
- [ ] T005 Capture decision-time context, actor, safe rule mapping and exact action provenance at the moderation boundary in `app/services/dsa/record_appealable_decision.rb`, `app/models/reviewable.rb`, `lib/reviewable_moderation_actions.rb`, `lib/post_destroyer.rb`, `app/services/user_suspender.rb` and `app/services/user_silencer.rb`. Preserve durable identifiers through deletion and later moderation, including bulk writes. Implement `Recorded decision.payload`, `Recorded decision.decision timestamp and deadline`, `Recorded decision.supported decision kind`, `Recorded decision.actor`, `Recorded decision.affected account or retained deleted-party contact`, `Recorded decision.notice and original category links`, `Recorded decision.rule/facts`, `Recorded decision.public rule label`, `Recorded decision.source target and action generation`, `Recorded decision.original end` and `Recorded decision.nullable captured snapshot` from [data-model.md](data-model.md).
- [ ] T006 Stage chronological backfill and locked live cutover in `db/post_migrate/<timestamp>_backfill_dsa_appeal_references.rb` and `app/services/dsa/backfill_decision_references.rb`. Use site-zone years and UUID tie breaks, preserve issued references on restart, recover only unambiguous legacy metadata and withhold activation until catch-up completes.
- [ ] T007 Add shared case persistence and authorization primitives in `app/models/dsa/appeal.rb`, `app/models/dsa/appeal_party.rb`, `app/models/dsa/appeal_event.rb` and `lib/guardian/dsa_appeal_guardian.rb`. Bind membership to a decision and enforce flag, scope and ownership checks. Implement `Case party and invitation.Statement ID`, `Case party and invitation.role`, `Case party and invitation.member ID or protected verified email`, and `Case event.Case and timeline event type`, `Case event.actor`, `Case event.time`, `Case event.payload`, `Case event.public visibility` and `Case event.message/action reference` from [data-model.md](data-model.md).

## Phase 3 — US1 — Appeal a decision affecting my account or content (P1)

**Goal** Give members a decision invitation, case access, filing and follow-up during suspension.

**Independent test** Suspend a member through Review, sign in through the invitation, draft and file with evidence, then reopen the case after the filing deadline while the appeal is pending. Check isolation from ordinary forum surfaces, regular access after suspension ends and separate filing on an eligible expired restriction.

- [ ] T008 [P] [US1] Specify member entry, draft, uploads, submission and shared export contracts in `spec/requests/dsa_appeals_controller_spec.rb`, covering ownership, response statuses, caching, deadlines, filing races and private evidence.
- [ ] T009 [P] [US1] Add the suspended-member acceptance exercise in `spec/system/dsa_member_appeals_spec.rb`, including ordinary sign-in, case-only navigation and direct requests, private draft, notifications, sign-out and restriction expiry.
- [ ] T010 [P] [US1] Cover legacy ordering, interrupted cutover, concurrent allocation, fixed deadlines and email fallback in `spec/services/dsa/backfill_decision_references_spec.rb` and `spec/lib/dsa/appeal_instructions_spec.rb`.
- [ ] T011 [P] [US1] Issue case-bound private invitations in `app/models/dsa/appeal_invitation.rb` and wire post-commit reference, deadline and link delivery in `lib/dsa/appeal_instructions.rb`, `app/mailers/user_notifications.rb`, `lib/reviewable_moderation_actions.rb`, `lib/post_destroyer.rb` and `app/services/user_silencer.rb`. Preserve disabled-mode and chat email instructions. Implement `Case party and invitation.inviter capability digest` from [data-model.md](data-model.md).
- [ ] T012 [P] [US1] Issue and clear the restricted identity in `lib/auth/dsa_appeal_session.rb`, `lib/auth/default_current_user_provider.rb`, `app/controllers/session_controller.rb` and `app/controllers/application_controller.rb`. Integrate password, MFA, OmniAuth, passkey and DiscourseConnect completion; recheck case eligibility and suspension per request and isolate boot data, APIs, plugin actions, MessageBus and ordinary uploads.
- [ ] T013 [P] [US1] Enforce private drafts and evidence in `app/models/dsa/appeal_draft.rb`, `app/models/dsa/appeal_evidence.rb` and `app/services/dsa/capture_appeal_evidence.rb`. Authorize staging and storage delivery on local and S3, use safe external previews and immutable authorized local post or topic-first-post snapshots. Implement `Draft and submission.draft owner and revision`, `Evidence.Submission ID`, `Evidence.type`, `Evidence.private upload reference`, `Evidence.external URL`, `Evidence.immutable local snapshot (author, date, category, text)` and `Evidence.disclosure scope` from [data-model.md](data-model.md).
- [ ] T014 [US1] Implement atomic first filing, idempotent joining and authorized replies in `app/models/dsa/appeal_submission.rb` and `app/services/dsa/submit_appeal.rb`. Enforce deadline, read-only closure and evidence limits and append filing, joining and evidence events. Implement `Appeal.filed/decided timestamps` (filing), `Appeal.Unique statement ID`, `Draft and submission.Case reference or internal statement ID`, `Draft and submission.party or reviewer author`, `Draft and submission.sanitized text`, `Draft and submission.submission timestamp and idempotency key` and the per-submission evidence cap in the `Evidence` invariants from [data-model.md](data-model.md).
- [ ] T015 [US1] Expose My appeals, entry, case, draft, uploads, submission and HTML export in `config/routes.rb`, `app/controllers/dsa_appeals_controller.rb`, `app/serializers/dsa_shared_appeal_serializer.rb` and `app/views/dsa_appeals/case_file.html.erb`. Register My appeals before the wildcard and use the same privacy-filtered projection and protected attachments for the page and file.
- [ ] T016 [P] [US1] Deliver localized case replies and member notifications with team attribution in `app/services/dsa/deliver_appeal_update.rb` and `app/jobs/regular/dsa_appeal_update.rb`.
- [ ] T017 [US1] Build entry, member list, restricted shell and shared case UI in `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/routes/dsa-appeal.js`, `frontend/discourse/app/templates/dsa-appeal.gjs`, `frontend/discourse/app/components/dsa-appeal-composer.gjs` and `config/locales/client.en.yml`. Use UI kit and FormKit for the decision panel, status, evidence, thread, drafts, file link and configured Article 21 links.

## Phase 4 — US2 — Contest a notice outcome without an account (P1)

**Goal** Link a No action closure to a private case and enable case-scoped verified email access.

**Independent test** Close a verified guest notice, follow the outcome email, verify its email and file. Check challenge binding and fresh verification after 30 days.

- [ ] T018 [P] [US2] Cover guest entry, challenge send and verification contracts and expiry in `spec/requests/dsa_appeal_verifications_controller_spec.rb`, including wrong email, wrong case, replay and rate limits.
- [ ] T019 [P] [US2] Exercise notice closure, guest filing, deleted-account entry and email delivery in `spec/system/dsa_guest_appeals_spec.rb` and `spec/jobs/dsa_appeal_reply_digest_spec.rb`.
- [ ] T020 [P] [US2] Add a staff-only No action closure recording the notice and reported target while preserving the staff PM in `app/services/dsa/close_notice_without_action.rb` and `app/controllers/dsa_notices_controller.rb`. Send the reference, deadline and private continuation via `app/mailers/dsa_notice_mailer.rb` after commit.
- [ ] T021 [US2] Implement case-, purpose-, email- and browser-bound one-time codes and scoped grants in `app/services/dsa/verify_appeal_email.rb`, `app/services/dsa/request_appeal_verification.rb` and `app/models/dsa/appeal_access_grant.rb`. Reuse the notice challenge pattern, authorize the recorded notice or deleted-account email, and append successful access events. Implement `Case party and invitation.member ID or protected verified email` and `Case party and invitation.grant issuance/expiration/revocation` from [data-model.md](data-model.md).
- [ ] T022 [US2] Wire secure verification and continuation exchange in `config/routes.rb`, `app/controllers/dsa_appeal_verifications_controller.rb` and `frontend/discourse/app/components/dsa-appeal-verification.gjs`. Reuse the case UI with generic errors, secret-safe redirects and supported browser locale fallback.
- [ ] T023 [P] [US2] Add verified-email delivery and at-most-hourly coalesced reply digests in `app/mailers/dsa_appeal_mailer.rb`, `app/jobs/regular/dsa_appeal_reply_digest.rb` and `app/services/dsa/deliver_appeal_update.rb`. Use a case link and shared-only content.

## Phase 5 — US3 — Decide an appeal independently and apply the outcome (P1)

**Goal** Route and decide appeals independently and apply each authorized remedy once.

**Independent test** Route a filed category suspension to two reviewers, exclude the original decision-maker even as admin, then shorten the suspension and verify application, audit and team-attributed reasons. Compare the reviewer timeline with the shared case and download.

- [ ] T024 [P] [US3] Cover queue/detail, pickup, reassignment and decision contracts in `spec/requests/review_appeals_controller_spec.rb`, including role changes, fallback, original actor exclusion and stale decisions.
- [ ] T025 [P] [US3] Cover all outcome combinations, duplicate jobs, lost enqueue, rollback, original-effect mismatch and retry expiry in `spec/jobs/apply_dsa_appeal_outcome_spec.rb` and `spec/services/dsa/apply_appeal_outcome_spec.rb`.
- [ ] T026 [P] [US3] Exercise staff Review UI, shorter suspension and shared page/export identity exclusion in `spec/system/dsa_review_appeals_spec.rb`.
- [ ] T027 [US3] Implement category, configured group and eligible admin fallback, locked pickup and reassignment in `app/services/dsa/route_appeal.rb`, `app/services/dsa/assign_appeal.rb`, `app/models/dsa/appeal.rb` and `lib/guardian/dsa_appeal_guardian.rb`. Revalidate current access and route on permission changes, record assignment and connect initial routing to `app/services/dsa/submit_appeal.rb`. Implement `Appeal.category/appeals-group/admin routing` and `Appeal.assignee` from [data-model.md](data-model.md).
- [ ] T028 [US3] Persist a locked decision and pending application atomically in `app/services/dsa/decide_appeal.rb` and `app/models/dsa/appeal_application.rb`. Enforce the remedy matrix, reason and future earlier end when applicable. Close submissions and log the decision. Implement `Appeal.filed/decided timestamps` (decision), `Appeal.deciding reviewer`, `Appeal.outcome`, `Appeal.reason`, `Appeal.requested end`, `Appeal.stable team attribution`, `Application record.Unique appeal and operation key`, `Application record.status` and `Application record.retry deadline` from [data-model.md](data-model.md).
- [ ] T029 [US3] Implement compare-and-apply under the case and effect locks in `app/services/dsa/apply_appeal_outcome.rb`, `app/services/user_suspender.rb`, `app/services/user_silencer.rb` and `lib/reviewable_moderation_actions.rb`. Cover the entire remedy matrix including atomic recover-and-hide, renewed expiry scheduling, verified re-registration invitation and unique notice requeue linkage. Commit effect, result and audit together, preserve later sanctions and use durable deduplication for post-commit delivery. Implement `Application record.result`, `Application record.completion time` and `Application record.private error details` from [data-model.md](data-model.md).
- [ ] T030 [US3] Add retry and lost-enqueue recovery in `app/jobs/regular/apply_dsa_appeal_outcome.rb` and `app/jobs/scheduled/recover_dsa_appeal_applications.rb`. Enforce the 24-hour cutoff, show terminal status to staff and send team-attributed outcome and reason to all parties through `app/services/dsa/deliver_appeal_update.rb`. Implement `Application record.attempts`, `Application record.status` and `Application record.retry deadline` from [data-model.md](data-model.md).
- [ ] T031 [US3] Expose paginated, filtered staff queue, detail and review mutations in `config/routes.rb`, `app/controllers/review_appeals_controller.rb` and `app/serializers/dsa_review_appeal_serializer.rb`. Preload the case, evidence and staff history. Integrate safe shared outcome and application fields in `app/serializers/dsa_shared_appeal_serializer.rb`.
- [ ] T032 [US3] Build the Review tab, filters, case timeline, assignment and decision form in `frontend/discourse/app/components/reviewable/nav.gjs`, `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/templates/review/appeals.gjs` and `frontend/discourse/app/components/dsa-appeal-decision-form.gjs`, with translated controls and staff application diagnostics.

## Phase 6 — US4 — Represent a party in the shared case (P2)

**Goal** Enroll representatives with a forwarded private invitation and their own verified email.

**Independent test** Forward the invitation to a separate browser, verify the representative and file or reply in the same case. Check that a public reference alone confers no access.

- [ ] T033 [P] [US4] Cover representative challenge and enrollment contracts in `spec/requests/dsa_appeal_representatives_spec.rb`, including public reference denial and whole-case evidence disclosure on joining.
- [ ] T034 [P] [US4] Cover forwarding and concurrent party submissions in `spec/system/dsa_representative_appeals_spec.rb`.
- [ ] T035 [US4] Extend invitation redemption with represented-party binding in `app/models/dsa/appeal_invitation.rb` and `app/services/dsa/enroll_appeal_representative.rb`. Verify the representative's email, recheck existing evidence disclosure before joining, and record enrollment and grant separately. Implement `Case party and invitation.represented party`, `Case party and invitation.inviter capability digest` and the incoming-party check for `Evidence.disclosure scope` from [data-model.md](data-model.md).
- [ ] T036 [US4] Connect forwarded invitation enrollment to the shared entry and verification flow in `lib/dsa/appeal_instructions.rb`, `app/controllers/dsa_appeal_verifications_controller.rb` and `frontend/discourse/app/components/dsa-appeal-verification.gjs`. Reuse case filing, reply, export and email delivery for enrolled representatives.

## Phase 7 — US5 — Report appeals activity (P2)

**Goal** Publish anonymized rows and offer admin CSV and decision-type metrics.

**Independent test** Seed several years with unappealed, pending and decided cases. Compare public rows and CSV for the same filters and verify admin metrics and export with publication disabled.

- [ ] T037 [P] [US5] Cover public register contract, filters, pagination and field allowlist in `spec/requests/dsa_appeals_register_controller_spec.rb`.
- [ ] T038 [P] [US5] Cover admin authorization, public/CSV parity, formula escaping and metric denominators in `spec/requests/admin/appeals_reports_controller_spec.rb`.
- [ ] T039 [US5] Create indexed public projection, shared filter builder and SQL admin metrics in `app/queries/dsa/appeals_register.rb` and `app/queries/dsa/appeal_metrics.rb`. Include supported unappealed history, vetted labels, deterministic ordering and contract-defined duration calculations. Implement `Register entry.Computed projection of statement and optional appeal` and `Recorded decision.public rule label` from [data-model.md](data-model.md).
- [ ] T040 [US5] Implement gated public listing and admin metrics and streamed CSV in `config/routes.rb`, `app/controllers/dsa_appeals_register_controller.rb` and `app/controllers/admin/appeals_reports_controller.rb`. Match public filter semantics and protect CSV cells from formula interpretation.
- [ ] T041 [US5] Build public register filters, stable pagination and results in `frontend/discourse/app/routes/app-route-map.js` and `frontend/discourse/app/templates/appeals-register.gjs`. Add shared translations for the register and admin report in `config/locales/client.en.yml`.
- [ ] T042 [US5] Build admin navigation, metrics and filtered export in `frontend/discourse/admin/routes/admin-route-map.js`, `frontend/discourse/admin/templates/appeals-reports.gjs` and `frontend/discourse/admin/services/admin-sidebar-state-manager.js`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T043 Add the GA eligible-site admin notice in `app/models/admin_notice.rb` and `config/locales/server.en.yml` using the existing admin notice mechanism and the rollout criteria in `specs/001-moderation-appeals/quickstart.md`.
- [ ] T044 Run the acceptance exercises and regression commands in `specs/001-moderation-appeals/quickstart.md`, including disabled mode, multisite isolation, attachment delivery, the complete remedy matrix and cross-surface privacy checks. Run `bin/lint --fix` on implementation files at handoff.
- [ ] T045 Use the partner and GA checks in `specs/001-moderation-appeals/quickstart.md` to capture assisted versus unassisted completion, remedy/privacy acceptance, median decision time, mature 14-day filing cohort and appeal-email baseline and follow-up for the planned rollout.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish is the integration order. US2 and US3 reuse US1 case services. US3 can validate with a seeded member filing; its notice remedy integrates after US2 records notice closure. US4 depends on US2 verification and US1 case participation. US5 consumes foundation decisions and US3 outcome state and can validate from seeded data without US4. Integrate shared routes and locale files in checklist order.

- **US1** Author T008, T009 and T010 independently. After those test definitions, T011, T012 and T013 work on distinct surfaces.
- **US2** Author T018 and T019 independently. Integrate verification in T022 after T021. Digest work in T023 can proceed independently of the UI once the guest access contract is established.
- **US3** Author T024, T025 and T026 independently. Complete the locked review and application service chain before integrating the Review interface.
- **US4** Author T033 and T034 independently, then implement enrollment before wiring it into the entry flow.
- **US5** Author T037 and T038 independently. After T040, prepare public and admin templates in parallel. Land T041 before using its translations in T042.

Use the story's contract and acceptance tests before implementing its behavior and verify each story at its independent checkpoint. Use the existing environment and seed dependencies when exercising one story in isolation.

## Implementation strategy

Start with US1 and the shared foundation as the first demonstrable increment. Keep production activation disabled until all three P1 stories are complete and the full remedy and privacy acceptance checks pass. Add representative enrollment and reporting as separate increments, then run the full quickstart and rollout checks.
