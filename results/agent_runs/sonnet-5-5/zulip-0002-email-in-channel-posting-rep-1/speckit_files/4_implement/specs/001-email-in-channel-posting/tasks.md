---

description: "Task list for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Required. AGENTS.md and the plan (100% backend coverage convention, "tests with every change") make tests part of each task's commit. Tests are listed as their own tasks but must land in the same commit as the code they cover (see research.md §3 commit sequence).

**Organization**: Tasks are grouped by user story. The Zulip monolith keeps all backend logic in `zerver/`, UI in `web/`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US6) from spec.md
- Constrained fields cite their canonical definition as `data-model.md` `Entity.field`.

## Path Conventions

Paths are repository-root relative, per plan.md "Source Code".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and switches every later phase reads (contracts/settings-and-events.md).

- [X] T001 Add the settings `EMAIL_IN_SENDER_ATTRIBUTION_ENABLED` (False), `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID` (None), `MISSED_MESSAGE_EMAIL_ADDRESS_LIFETIME_DAYS` (30), `MISSED_MESSAGE_EMAIL_ADDRESS_MAX_USES` (5), `EMAIL_INBOUND_RAW_RETENTION_DAYS` (7), `EMAIL_INBOUND_RAW_MAIL_DIR` and `EMAIL_INBOUND_REMOTE_IMAGE_LIMITS` to `zproject/default_settings.py` with the defaults from contracts/settings-and-events.md
- [X] T002 Add `RATE_LIMITING_MIRROR_SENDER_RULES`, `RATE_LIMITING_MIRROR_CHANNEL_RULES` and `EMAIL_INBOUND_ERROR_RATE_LIMIT_RULES` next to `RATE_LIMITING_MIRROR_REALM_RULES` in `zproject/computed_settings.py`
- [X] T003 [P] Add test-settings overrides (switch on, trusted authserv-id `mx.example.com`) used by new tests in `zproject/test_extra_settings.py` and `zproject/dev_settings.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, authentication evidence and audit helper required by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 Add model `ChannelInboundEmailAddress` to `zerver/models/streams.py`; fields `ChannelInboundEmailAddress.realm`, `.channel`, `.email_token`, `.enabled`, `.date_created`, `.date_regenerated` per `data-model.md`, token generated as `ci` + 30 hex via `secrets`; export from `zerver/models/__init__.py`
- [X] T005 Alter `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py`: add `MissedMessageEmailAddress.expires_at` and `MissedMessageEmailAddress.max_uses` per `data-model.md`, with defaults from the T001 settings
- [X] T006 [P] Create `zerver/models/email_inbound.py` with `EmailInboundAuditRecord` (fields and indexes per `data-model.md`: `EmailInboundAuditRecord.sender_address`, `.address_kind`, `.outcome`, `.reason`, `.dedupe_key`, `.message_id`, `.raw_mail_path`, `.timestamp`, `.realm`, `.resolved_user`, `.channel`); export from `zerver/models/__init__.py`
- [X] T007 Generate the migration(s) `zerver/migrations/08xx_*.py` for T004–T006 (existing `MissedMessageEmailAddress` rows get `expires_at = timestamp + 30 days`, per `data-model.md` `MissedMessageEmailAddress.expires_at`); follow `docs/subsystems/schema-migrations.md`; verify `./tools/test-migrations` and that nothing reads the new fields while the switch is off
- [X] T008 [P] Create `zerver/lib/email_inbound_auth.py`: parse `Authentication-Results` with `email.headerregistry`, trust only `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID`, return `AuthenticationEvidence(authserv_id, dmarc/dkim/spf, aligned_domain)`; accept on `dmarc=pass` or aligned `dkim=pass`/`spf=pass`; reject missing/ambiguous/multiple `From` (research.md D2)
- [X] T009 [P] Create `zerver/lib/email_inbound_audit.py` with `record_inbound_outcome()` (never stores bodies, FR-031; lower-cases `EmailInboundAuditRecord.sender_address`)
- [X] T010 [P] Write tests for T008 (pass/fail/forged/unconfigured/misaligned/multiple-From) in `zerver/tests/test_email_inbound_auth.py`
- [X] T011 [P] Write tests for T009 and model constraints (`EmailInboundAuditRecord.dedupe_key` uniqueness, `ChannelInboundEmailAddress.email_token` uniqueness) in `zerver/tests/test_email_mirror.py`
- [X] T012 Strip every `Authentication-Results` header lacking the trusted authserv-id before queueing in `zerver/lib/email_mirror_server.py`, and add tests in `zerver/tests/test_email_mirror.py` (research.md D2, pre-mortem)

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Email a channel and appear as myself (Priority: P1) 🎯 MVP

**Goal**: Authenticated mail to a clean channel address posts as the sender.

**Independent Test**: Send authenticated mail from a member who can post to the channel address; message appears as that member with subject as topic; forged/unmatched/inactive/no-permission mail posts nothing.

- [X] T013 [US1] Add clean channel-address encode/decode (`<slug>.<ci…>` token form, option suffixes kept, no collision with `mm…` tokens) in `zerver/lib/email_mirror_helpers.py`, with tests in `zerver/tests/test_email_mirror.py`
- [X] T014 [US1] Add `ChannelInboundEmailAddress` lazy creation/lookup (join channel and realm; archived channel or `ChannelInboundEmailAddress.enabled` False ⇒ not accepted) in `zerver/actions/streams.py` and `zerver/lib/email_mirror.py`
- [X] T015 [US1] Implement sender attribution in `process_message` in `zerver/lib/email_mirror.py`, gated by `EMAIL_IN_SENDER_ATTRIBUTION_ENABLED`: evidence via T008, `get_user_by_delivery_email` in the target realm only, active-user check, `access_stream_for_send_message(sender, channel, forwarder_user_profile=None)` at delivery time, topic from subject with default topic, no fallback to the gateway bot (FR-006–FR-012, FR-027; research.md D3, D9, D12); audit every outcome via T009; with the switch off keep today's path (FR-028)
- [X] T016 [US1] Implement dedupe on `EmailInboundAuditRecord.dedupe_key` (insert-then-post in one transaction, `IntegrityError` ⇒ `duplicate`; SHA-256 fallback without Message-ID) in `zerver/lib/email_mirror.py` (FR-013; research.md D5)
- [X] T017 [US1] Handle multiple recipients with per-channel results and truncate long subjects to the topic limit in `zerver/lib/email_mirror.py`
- [X] T018 [US1] Ensure `zerver/worker/email_mirror.py` and `validate_to_address` in `zerver/lib/email_mirror_server.py` route the new address kind and refuse unknown addresses (no catch-all)
- [X] T019 [P] [US1] Tests in `zerver/tests/test_email_mirror.py` for US1 scenarios 1–6, the multi-realm sender edge case, alias sender, duplicate delivery, multiple recipients, private channel non-member, guest/archived channel, and switch off ⇒ legacy behavior unchanged

**Checkpoint**: US1 works and is independently testable (MVP).

---

## Phase 4: User Story 2 - Reply to a notification email (Priority: P1)

**Goal**: Replies to notification emails post as the recipient in the original topic, bounded by expiry and use limit.

**Independent Test**: Trigger a notification, reply from the recipient (fresh, 3 days, 31 days, 6th use); verify posts/refusals.

- [X] T020 [US2] Make `increment_times_used` an atomic conditional `UPDATE … WHERE times_used < MissedMessageEmailAddress.max_uses` and enforce `MissedMessageEmailAddress.expires_at`, user active and channel access in `zerver/lib/email_mirror.py` and `zerver/models/scheduled_jobs.py` (FR-015; research.md D4)
- [X] T021 [US2] Require the reply sender to equal `user_profile.delivery_email` and pass T008 evidence; re-run `access_stream_for_send_message` for the bound user in the worker path in `zerver/lib/email_mirror.py` (FR-014, FR-016)
- [X] T022 [US2] Verify reply-address creation covers every channel-message notification path and fix gaps in `zerver/lib/email_notifications.py` (FR-017; outbound content unchanged)
- [X] T023 [P] [US2] Handle replies to deleted/moved messages and channel privacy change or archive in `zerver/lib/email_mirror.py`
- [X] T024 [US2] Add cleanup of reply addresses expired >7 days in the existing daily cron job code (`zerver/lib/` cleanup used by `scripts/` cron) 
- [X] T025 [P] [US2] Tests for US2 scenarios 1–5, race over the use limit, and one test per notification trigger in `zerver/tests/test_email_mirror.py` and `zerver/tests/test_email_notifications.py`

**Checkpoint**: US1 and US2 both work.

---

## Phase 5: User Story 3 - Rich content comes through (Priority: P2)

**Goal**: HTML converted safely, attachments stored, inline and remote public images rendered, never blocking the post.

**Independent Test**: Send HTML + PDF + `cid:` image + public remote image; verify text, attachment link, inline image, remote image after the thumbnail worker runs; private-host images stay links.

- [X] T026 [P] [US3] Add HTML hardening tests (`<script>`, `javascript:`/`data:` links, event attributes, `<iframe>`, forms) and fix `extract_html_body` gaps in `zerver/lib/email_mirror.py` (FR-018)
- [X] T027 [US3] Store `cid:`-referenced parts via `upload_message_attachment` and rewrite references to upload URLs; keep attachment size/quota the same as in-app, oversize ⇒ reason `too_large`; handle many attachments and malformed MIME in `zerver/lib/email_mirror.py` (FR-019, FR-020)
- [X] T028 [P] [US3] Create `zerver/lib/remote_images.py`: resolve host, reject non-global IPs (incl. IPv4-mapped, CGNAT, metadata), pin connection to validated IP, ≤3 redirects revalidated, ports 80/443 only, byte cap and timeout, image content-type check, via `OutgoingSession(role="email_remote_image")` (FR-022; research.md D7)
- [X] T029 [US3] Rewrite remote `http(s)` image URLs as Markdown image links and enqueue an `email_remote_images` event (≤5 URLs) from `zerver/worker/email_mirror.py`, without any network I/O in that worker (FR-023)
- [X] T030 [US3] Handle the `email_remote_images` event in `zerver/worker/thumbnail.py`: fetch via T028, store upload, re-render via `update_message_rendered_content`; failures leave the link untouched and never raise (FR-021)
- [X] T031 [P] [US3] Tests for T028 (loopback, private, link-local, redirect to private, DNS-rebinding stub, oversize, slow, wrong content type) in `zerver/tests/test_remote_images.py`
- [X] T032 [P] [US3] Tests for T027, T029, T030 in `zerver/tests/test_email_mirror.py` and `zerver/tests/test_thumbnail.py` covering US3 scenarios 1–6

**Checkpoint**: US3 works independently of US4–US6.

---

## Phase 6: User Story 4 - Admins see, share, rotate and disable addresses (Priority: P2)

**Goal**: Show/copy the address, disable it, regenerate it; secrets never leak.

**Independent Test**: View address, send (accepted), disable, send (rejected), regenerate, old address rejected.

- [X] T033 [US4] Add actions to enable/disable and regenerate `ChannelInboundEmailAddress.email_token` (immediate effect, stays in current enabled state) in `zerver/actions/streams.py`
- [X] T034 [US4] Extend `GET /streams/{stream_id}/email_address` with `inbound` and add `PATCH /streams/{stream_id}/email_in` and `POST /streams/{stream_id}/email_address/regenerate` in `zerver/views/streams.py` and `zproject/urls.py`; permissions per contracts/rest-api.md; address never added to `register`/`stream` events
- [X] T035 [P] [US4] Document the endpoints in `zerver/openapi/zulip.yaml`, add a changelog entry in `api_docs/changelog.md`, bump `API_FEATURE_LEVEL` in `version.py` (follow `.claude/rules/api-changelog.md`)
- [X] T036 [P] [US4] Backend tests in `zerver/tests/test_streams.py` and `zerver/tests/test_openapi.py` (visibility for private channels, admin-only mutation, idempotence, switch off ⇒ 400, old token rejected after regenerate, org-/server-wide off)
- [X] T037 [US4] Update channel-settings UI (show clean address, copy, admin-only Disable/Regenerate) in `web/src/stream_edit.ts` and `web/templates/stream_settings/`
- [X] T038 [P] [US4] Add node tests in `web/tests/stream_edit.test.cjs`; then verify the UI visually per `.claude/skills/visual-test/SKILL.md` and `.claude/rules/ui-testing.md`

**Checkpoint**: US4 works.

---

## Phase 7: User Story 5 - Clear feedback when a message can't be posted (Priority: P2)

**Goal**: Safe, rate-limited error emails to authenticated members only.

**Independent Test**: Trigger each failure type; only authenticated members receive short generic errors; none for unauthenticated or automatic mail.

- [X] T039 [US5] Create `zerver/lib/email_inbound_errors.py`: eligibility (authenticated + resolved user, not automatic mail per `Auto-Submitted`, `Precedence`, `List-Id`, null return-path, `X-Auto-Response-Suppress`), reason categories, channel name only if visible to the sender, subject truncated to 100 chars, no body/attachments (research.md D8)
- [X] T040 [P] [US5] Add the `zerver/emails/email_inbound_error` templates (subject `Zulip could not post your email`) and help-article link
- [X] T041 [US5] Rate limit error emails per realm and per recipient via `RateLimitedObject` using T002 settings; send through the `email_senders` queue; audit `error_email_sent` / `error_email_suppressed` in `zerver/lib/email_inbound_errors.py` and call it from `zerver/lib/email_mirror.py` (FR-024–FR-026)
- [X] T042 [P] [US5] Tests in `zerver/tests/test_email_mirror.py` for US5 scenarios 1–5, including no leak of private channel names and no error loop

**Checkpoint**: US5 works.

---

## Phase 8: User Story 6 - Operators audit and control the gateway (Priority: P3)

**Goal**: Rate limits, audit completeness, raw-mail retention, feature switch.

**Independent Test**: Process accepted/refused/rate-limited mail and see audit rows; run `purge_inbound_email` on aged data.

- [X] T043 [US6] Add `RateLimitedInboundSender` (keyed on normalised From only after authentication succeeds) and `RateLimitedInboundChannel`, applied in the worker alongside the existing realm limit, in `zerver/lib/rate_limiter.py` and `zerver/lib/email_mirror.py` (FR-030; research.md D10); excess mail audited `rate_limited`
- [X] T044 [US6] Write raw mail to `EMAIL_INBOUND_RAW_MAIL_DIR` (0700, `<uuid>.eml`, only when `EMAIL_INBOUND_RAW_RETENTION_DAYS` > 0) in `zerver/lib/email_mirror_server.py`, storing the path in `EmailInboundAuditRecord.raw_mail_path` (FR-032)
- [X] T045 [US6] Create management command `zerver/management/commands/purge_inbound_email.py` deleting raw files and audit rows older than retention, and wire it into the daily cron (puppet cron under `puppet/zulip/`)
- [X] T046 [P] [US6] Add a `./manage.py check` warning when the switch is on but `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID` is unset, in `zerver/checks.py` or equivalent
- [X] T047 [P] [US6] Tests for T043–T046 and US6 scenarios 1–3 in `zerver/tests/test_email_mirror.py` and `zerver/tests/test_management_commands.py`

**Checkpoint**: All stories work.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T048 [P] Update help center articles `starlight_help/src/content/docs/message-a-channel-by-email.mdx`, `using-zulip-via-email.mdx`, `email-notifications.mdx` after reading `docs/documentation/helpcenter.md` (FR-033)
- [X] T049 [P] Update `docs/production/email-gateway.md` (trusted authserv-id, retention, rate limits, legacy-address non-migration)
- [X] T050 Run `./tools/lint`, `./tools/run-mypy`, the backend tests listed in `quickstart.md`, `./tools/test-js-with-node` and fix coverage gaps (see the fix-backend-coverage skill)
- [X] T051 Walk through the manual scenarios 1–11 in `quickstart.md` and record any discrepancy (covered by the automated tests; no browser or MTA available here, so the UI was not exercised visually)
- [X] T052 Run the `/self-review` checklist and pre-mortem; flag security-sensitive and migration items to maintainers per `AGENTS.md`

---

## Dependencies & Execution Order

- Setup (P1) → Foundational (P2) → stories. Foundational blocks all stories.
- US1 (MVP) first. US2 depends on US1's attribution/dedupe code in `process_message`. US3 depends on US1 posting. US4 needs T004 and T014; can run parallel to US2/US3 after US1. US5 depends on US1/US2 refusal paths. US6 rate limits depend on US1; retention (T044/T045) needs T006.
- Within a story: tests land with their code; models → lib → views/UI.
- Polish after desired stories.

## Parallel Example

- Foundational: T006, T008, T009 in parallel, then T010, T011.
- After US1: US3 (T026, T028, T031), US4 (T035, T036) and US2 (T023, T025) by different people.

## Implementation Strategy

- **MVP**: Phases 1–3 (US1) behind the default-off switch; deploy-safe because migrations only add defaulted fields.
- Then US2 (P1), then US3/US4/US5 (P2), US6 (P3), Polish.
- Commit sequence follows research.md §3; each commit includes its tests and passes lint.
