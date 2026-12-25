---
description: "Implementation tasks for core moderation appeals"
---

# Tasks: Moderation appeals

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contracts](contracts/interfaces.md) and [acceptance scenarios](quickstart.md).

Paths are relative to the repository root. Proposed filenames identify new implementation units. Field citations use the logical record and field names from the data-model table. Apply the HTTP contract's response codes, cache policy, CSRF and audience restrictions to every corresponding route. Write the listed acceptance and contract checks first and observe the missing behavior before implementing it.

## Phase 1: Setup

- [ ] T001 [P] Add the five admin-only appeal settings to the existing DSA area in `config/site_settings.yml`, with the defaults, reporting prerequisite and minimum window in FR-026. Add the validated Article 21 URL list and descriptions in `config/locales/server.en.yml`. Keep group IDs server-side and retain stored cases on disablement.
- [ ] T002 [P] Extend `spec/fabricators/dsa_statement_of_record_fabricator.rb` with reproducible decision contexts for the six actions, two decisions on one target, distinct deciding and classifying actors, linked notices and missing historical facts.

## Phase 2: Foundation

**Checkpoint** — All story work uses the same site-local statement identity, decision snapshot and access boundary.

- [ ] T003 Add nullable statement metadata, reference uniqueness, subject/deadline index, annual counters and notice joins in `db/migrate/20261223000100_add_dsa_decision_context.rb`. Implement the definitions in data-model.md for Annual decision counter.Decision year primary key, Annual decision counter.last allocated integer, DsaStatementOfRecord.UUID, DsaStatementOfRecord.existing classification and payload, DsaStatementOfRecord.unique reference, DsaStatementOfRecord.decision time and precision, DsaStatementOfRecord.deadline, DsaStatementOfRecord.typed action, DsaStatementOfRecord.origin review/category, DsaStatementOfRecord.actor, DsaStatementOfRecord.subject, DsaStatementOfRecord.recipient email at decision, DsaStatementOfRecord.optional target IDs, DsaStatementOfRecord.restriction generation, DsaStatementOfRecord.decision-time facts, DsaStatementOfRecord.rule and disclosable content snapshot with provenance, Decision notice link.Statement UUID, Decision notice link.notice ID, Decision notice link.reported target locator and Decision notice link.normalized recipient contact.
- [ ] T004 Capture context before destructive actions in `app/models/reviewable.rb` and dual-write it with the successful action in `app/models/dsa_statement_of_record.rb`. Link every relevant notice, store original decision ownership, allocate per site-local year transactionally for every statement, monitor remaining sequence capacity and preserve existing classification behavior.
- [ ] T005 Backfill all years in bounded, idempotent per-site batches in `db/post_migrate/20261223000200_backfill_dsa_decision_context.rb` using the live allocator, original timestamps or documented date-only fallback and verifiable provenance. Check concurrent recording, reruns, year boundaries and missing history in `spec/models/dsa_statement_of_record_spec.rb`. Report coverage of references, deadlines and unavailable fields before enablement.
- [ ] T006 Create appeal-owned tables, foreign keys, uniqueness and queue indexes in `db/migrate/20261223000300_create_dsa_appeal_records.rb` with domain models rooted at `app/models/dsa/appeal_case.rb`. Preserve historical identities independently of live records. Implement data-model.md definitions for Admission.Decision UUID, Admission.email or member identity, Admission.role, Admission.admission time, Admission.optional inviting credential ID, Appeal case.Unique statement UUID, Appeal case.filed_at, Appeal case.state, Appeal case.originating category, Appeal case.routed group IDs and team display label, Appeal case.assignee, Appeal case.reassignment-needed flag, Appeal case.assignment version, Timeline.Decision/case, Timeline.event kind, Timeline.actor and role, Timeline.time, Timeline.case/team label at event, Timeline.typed public details and Timeline.staff context references. Apply the remaining owned-table constraints cited in the corresponding service tasks below.
- [ ] T007 Define feature-gated, object-scoped party/reviewer checks in `lib/guardian/dsa_appeal_guardian.rb` and an allowlisted shared projection in `app/serializers/dsa_appeal_serializer.rb`. Authorize the affected member before filing, preserve ordinary member access after decision, and expose only permitted actions, disclosed facts, unavailable markers and team attribution. Use this boundary for thread, evidence and event reads.

## Phase 3: US1 — Appeal a decision while suspended (P1, MVP)

**Independent test** — Sign in while suspended with two decisions. File against one with a screenshot and topic link, then follow a seeded reviewer reply, resume a draft and quote it. Check the other decision remains unappealed and unrelated reads and writes are denied.

- [ ] T008 [P] [US1] Specify member endpoints, scoped notifications, media isolation, deadline boundaries, simultaneous filings and retry deduplication in `spec/requests/dsa_appeals_spec.rb` against the HTTP contracts.
- [ ] T009 [P] [US1] Exercise all four login methods, session transitions and the independent test in `spec/system/dsa_appeals_spec.rb`. Cover direct non-case requests, file variants, bootstrap and middleware.
- [ ] T010 [P] [US1] Cover composer limits, draft retention, shared cards, case navigation and stopping event polling in `frontend/discourse/tests/acceptance/moderation-appeals-test.js` under the “Moderation appeals” module.
- [ ] T011 [US1] Bind appeal mode to eligible interactive password, social, passkey and email-code sessions at login completion in `app/controllers/session_controller.rb`, the relevant callbacks and `lib/auth/default_current_user_provider.rb`. Keep normal expiry, reevaluate suspension and eligibility per request, revoke at sign-out or eligibility loss and restore ordinary access on suspension end.
- [ ] T012 [US1] Enforce a default-deny route/action allowlist in `app/controllers/application_controller.rb` and middleware including `config/initializers/004-message_bus.rb`. Scope bootstrap, assets, callbacks and sign-out, redirect unrelated HTML and deny unrelated data, API keys, presence, search, writes and subscriptions.
- [ ] T013 [US1] Stage and reclaim private uploads in `app/services/dsa/stage_appeal_upload.rb` and `app/jobs/scheduled/clean_appeal_uploads.rb`. Authorize each original and variant on local and remote storage, including before submission. Implement data-model.md definitions for Media.Opaque attachment ID, Media.private storage key, Media.uploader principal, Media.decision, Media.size/type, Media.status and Media.expiry for unclaimed files.
- [ ] T014 [US1] Resolve ordered evidence in `app/services/dsa/build_appeal_evidence.rb`. Resolve relative and canonical topic/post links, capture the shareable post's full text, author, category and date, use the first post for topic links, and return identical neutral cards for denied and missing targets. Check future parties' visibility, including whispers and PMs, and use existing safe onebox policy for external previews.
- [ ] T015 [US1] Implement filing, replies and private drafts in `app/services/dsa/submit_appeal_entry.rb` and `app/services/dsa/save_appeal_draft.rb`. Lock the statement, admit timely additional filers, allow existing parties to reply past deadline, reject decided threads and persist evidence, entry and event atomically. Validate field boundaries, retain rejected drafts, scope quotes and suppress mention side effects. Implement data-model.md definitions for Entry.case, Entry.author party or reviewer, Entry.submission time, Entry.raw and sanitized cooked text, Entry.optional quoted entry ID, Entry.client submission ID, Draft.case/decision, Draft.principal, Evidence.entry and Evidence.ordered file, external preview, forum snapshot or unavailable marker (the “Entry, draft and evidence” row).
- [ ] T016 [US1] Expose My appeals, entry shell, case detail, entries, draft, uploads and cursor events in `config/routes.rb` and `app/controllers/dsa_appeals_controller.rb`. Paginate chronologically, emit member reply notifications and scope list/acknowledgement to the current party.
- [ ] T017 [US1] Build localized My appeals and case routes, restricted layout and FormKit thread UI around `frontend/discourse/app/components/dsa-appeal-case.gjs` and `frontend/discourse/app/components/dsa-appeal-editor.gjs`. Show each deadline and state, Article 21 links, formatted submissions, staged files, quotes, drafts and shared cards. Poll only while viewing an open case. Supply mobile styles and client strings in `config/locales/client.en.yml`.
- [ ] T018 [US1] Pass the exact committed statement into existing suspension, silence, post-hidden and post-removed in-site and email builders via `lib/dsa/appeal_instructions.rb`. Include reference, fixed deadline and case link, preserving legacy email instructions for disabled, chat and unsupported decisions.

## Phase 4: US2 — Contest a notice outcome without an account (P1)

**Independent test** — Close a notice from its staff message, verify the linked address in a signed-out browser and file. Reopen before expiration, then verify again at expiration.

- [ ] T019 [P] [US2] Specify notice closure, repeat requests, grant expiry, former-member access and cross-case denial in `spec/requests/dsa_appeal_verifications_spec.rb`.
- [ ] T020 [P] [US2] Cover distinct receipt/outcome references, verification mail and rolling-hour digest coalescing in `spec/mailers/dsa_appeal_mailer_spec.rb` and `spec/jobs/dsa_appeal_digest_spec.rb`.
- [ ] T021 [US2] Add the staff notice PM action and guarded close endpoint in `app/controllers/dsa_notices_controller.rb` and `app/services/dsa/close_notice_no_action.rb`. Lock the notice, create its reviewable origin and linked statement once, distinguish the reported target from the PM, and enqueue the referenced decision email after commit via `app/mailers/dsa_notice_mailer.rb`.
- [ ] T022 [US2] Implement case-bound challenge/confirm and grant resolution in `app/services/dsa/verify_appeal_email.rb` and `app/controllers/dsa_appeal_verifications_controller.rb`. Reuse six-digit verification behavior, bind address/purpose/decision, atomically consume challenges with expiry and attempt/IP/address limits, use uniform 202 responses and secure cookie attributes. Match linked submitters or former recipients and deliberately merge verified identities. Follow data-model.md for Invitation and browser grant.Decision UUID and its separate grant fields Invitation and browser grant.party ID, Invitation and browser grant.random token digest and Invitation and browser grant.issued/expires/revoked times.
- [ ] T023 [US2] Implement accountless entry, verification and resumption at the contracted URLs in `frontend/discourse/app/components/dsa-appeal-verification.gjs` and `config/routes.rb`. Serve only the verification shell before admission, negotiate browser locale with site fallback and keep submissions in their original language.
- [ ] T024 [US2] Schedule a case-linked digest of unread replies per accountless party in `app/jobs/regular/dsa_appeal_digest.rb`, coalescing concurrent events over a rolling hour independently of outcome delivery.

## Phase 5: US3 — Decide and apply an independent review (P1)

**Independent test** — Seed a filed Marketplace suspension case. Exclude its original moderator, have a second authorized reviewer shorten the measure and verify its actual end time, party message and application status. Overturn a No action case and inspect the attached appeal in Review.

- [ ] T025 [P] [US3] Specify queue filters, visibility, independent claims, fallback, reassignment, stale versions and competing confirmations in `spec/requests/dsa_appeal_reviews_spec.rb`.
- [ ] T026 [P] [US3] Exercise every supported matrix cell, invalid choices, intervening measures, expired restrictions, ambiguous ownership, retry after interruption and 24-hour failures in `spec/services/dsa/apply_appeal_outcome_spec.rb`. Verify one effect and one reasoned notice per party.
- [ ] T027 [P] [US3] Cover queue, staff timeline, reason and explicit confirmation, earlier-end input and pending/applied/failure UI in `frontend/discourse/tests/acceptance/moderation-appeals-review-test.js`.
- [ ] T028 [US3] Route at filing by origin category, including account measures, in `app/services/dsa/route_appeal.rb`. Check all applicable groups, fallback independence and escalation. Implement locked, versioned claim/reassign in `app/services/dsa/assign_appeal.rb`, recalculate routes and release old claims. Limit reassignment to admins and appeals-group members and keep exhausted routes open and flagged.
- [ ] T029 [US3] Implement locked confirmation in `app/services/dsa/confirm_appeal_outcome.rb`. Recheck assignment, origin provenance, current membership, independence including admins, and target remit. Validate matrix selection, reason, explicit confirmation and shortening date. Atomically decide, append events and create pending effect/delivery rows. Follow data-model.md for Outcome.Unique case ID, Outcome.confirmation timestamp, Outcome.original and confirming actor IDs, Outcome.routed team attribution, Outcome.selected action, Outcome.reason and Outcome.optional new end time.
- [ ] T030 [US3] Track and lock generation across all competing post and account measure writers including `app/services/user_suspender.rb` and `app/services/user_silencer.rb`. Reconcile under the same lock in `app/services/dsa/apply_appeal_outcome.rb` using the full contracts matrix, existing post/account helpers, expiry rescheduling and durable receipts for registration invitations and pending reviews with appeal attached. Implement data-model.md definitions for Effect and delivery.Unique outcome effect, Effect and delivery.status, Effect and delivery.timestamps, Effect and delivery.attempts, Effect and delivery.last error, Effect and delivery.expected target generation, Effect and delivery.resulting disposition and Effect and delivery.outbox rows keyed by event, party and channel.
- [ ] T031 [US3] Dispatch pending work durably in `app/jobs/regular/apply_appeal_outcome.rb` and `app/jobs/regular/deliver_appeal_outcome.rb`. Retry application through the specified cutoff, surface outstanding and ambiguous effects, emit applied status only after commit, and independently deliver the confirmed reason under the recorded team name to each party once by its channel.
- [ ] T032 [US3] Expose paginated queue/detail, staff replies and versioned actions in `app/controllers/dsa_appeal_reviews_controller.rb` and `config/routes.rb`. Scope original flags, scores, notes and actor details to current Reviewable visibility in `app/serializers/dsa_appeal_review_serializer.rb`; write typed decision, reassignment and application logs via `lib/staff_action_logger.rb`.
- [ ] T033 [US3] Add nested Review → Appeals navigation, status/type/age filters, team assignment, staff history, shared evidence and confirmation controls in `frontend/discourse/app/components/dsa-appeal-review.gjs` and its route templates. Show outstanding effects separately from decisions and keep party-facing staff replies team-attributed.

## Phase 6: US4 — Represent a party (P2)

**Independent test** — Forward an invitation and verify a second address. File or reply as the representative and check the member sees it. Repeat with only the public reference and verify that private reads and downloads are denied.

- [ ] T034 [P] [US4] Specify forwarded invitation admission, wrong-case proof, unrelated verified address, multiple roles and denied attachments/file in `spec/requests/dsa_appeal_representatives_spec.rb`.
- [ ] T035 [P] [US4] Specify private invitation delivery through decision correspondence and absence from public projections, telemetry and referrers in `spec/mailers/dsa_appeal_invitation_spec.rb` and `spec/system/dsa_appeal_invitation_spec.rb`.
- [ ] T036 [US4] Issue and exchange private forwardable credentials in `app/services/dsa/admit_appeal_representative.rb` and include proof in decision emails via `lib/dsa/appeal_instructions.rb`. Implement data-model.md definitions for Invitation and browser grant.private token digest and Invitation and browser grant.credential status. Bind exchange to case and verified address, record admission and preserve access for distinct representatives.
- [ ] T037 [US4] Integrate proof with the verification service and `frontend/discourse/app/components/dsa-appeal-verification.gjs`. Support entering a reference and invitation at /appeals, strip private context from navigation and telemetry, and join the same case without requiring a mandate. Confirm shared visibility and deduplicated notifications.

## Phase 7: US5 — Account for decisions (P2)

**Independent test** — Compare a party HTML file with the staff timeline. Filter appealed and unappealed records across years, compare every public page with admin CSV, and verify admin metrics with known outcomes.

- [ ] T038 [P] [US5] Specify party-only file access at each stage, chronology order, attribution and escaping in `spec/requests/dsa_appeal_files_spec.rb`.
- [ ] T039 [P] [US5] Specify both register gates, filters, stable pagination, CSV parity/safety, admin-only access and metric denominators in `spec/requests/dsa_appeal_register_spec.rb`.
- [ ] T040 [US5] Serve localized file.html as a private no-store attachment via `app/controllers/dsa_appeals_controller.rb` and `app/views/dsa_appeals/file.html.erb`. Render the party projection, shared chronology then thread, including the reason and team attribution with escaped text and sanitized formatting.
- [ ] T041 [US5] Build the indexed all-years query and ordered seven-column allowlist in `lib/dsa/appeal_register.rb`. Share selection, empty values and whole-day display across paginated public reads and streamed admin CSV, including quoting and spreadsheet-safe text. Implement routes and both access gates in `config/routes.rb` and `app/controllers/dsa_appeal_register_controller.rb`.
- [ ] T042 [US5] Implement admin-only filtered CSV and per-type filing-cohort reports in `app/controllers/admin/appeal_reports_controller.rb`. Compute filings, overturn percentage among decided, median elapsed days and mature-cohort 14-day completion including unresolved filings. Handle empty denominators and retain reporting when public access is disabled.
- [ ] T043 [US5] Build the localized filtered public register in `frontend/discourse/app/components/dsa-appeal-register.gjs` and admin report/export controls in `frontend/discourse/admin/components/dsa-appeal-report.gjs`. Label year bases, show empty results and link the party file from the private case page.

## Phase 8: Polish and release validation

- [ ] T044 Add an admin enablement prompt in `app/jobs/scheduled/prompt_dsa_appeals_enablement.rb` for GA on eligible reporting-enabled legacy-email sites with appeals off. Expose pending/failed effect counts and oldest queue age to authorized staff in `app/controllers/admin/appeal_reports_controller.rb`.
- [ ] T045 Run the regressions, targeted RSpec/QUnit suites and cross-role trials in `specs/001-moderation-appeals/quickstart.md`, including multisite backfill counts, disabled/chat fallback and every outcome. Run `bin/lint --fix` on changed implementation files. Resolve failures before beta.
- [ ] T046 Complete the partner validation record described in `specs/001-moderation-appeals/quickstart.md` at rollout. Track the February 8 beta, weekly feedback and April 6 GA targets for 2027. Compare median duration, mature-cohort completion and partner-supplied before/after 60-day legacy mailbox counts against SC-001–003; record three party journeys, applied outcomes, attribution and independence for SC-004–005.

## Dependencies and parallel execution

Setup → foundation → US1. US2 and US3 can then proceed with seeded cases in separate suites. US4 uses US2 verification. US5 uses the shared projection and US3 outcomes. Integrate shared route and locale edits sequentially. Validate the complete release after all five stories.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T008 request contracts, T009 browser scenarios and T010 client acceptance |
| US2 | T019 closure/grant contracts and T020 mail/digest checks |
| US3 | T025 reviewer contracts, T026 effect matrix and T027 client scenarios |
| US4 | T034 admission contracts and T035 invitation disclosure checks |
| US5 | T038 private file contracts and T039 public/admin contracts |

## Implementation strategy

Demonstrate US1 first on a gated test site using a seeded reviewer reply. Add US2 for notice submitters and US3 for a complete filing-to-effect workflow. Validate US4 with a separate browser and US5 with a mixed decision-year fixture. Enable partner sites after the release checks and per-site backfill verification pass.
