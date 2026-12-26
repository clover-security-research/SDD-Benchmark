---

description: "Task list for Email-In Channel Posting (Inbound Mail Gateway)"
---

# Tasks: Email-In Channel Posting (Inbound Mail Gateway)

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md ("Test strategy", "Security invariants (each has a dedicated test)") and the repository's `AGENTS.md` require tests for every server change. Following Zulip's commit discipline, each test task lands in the same commit as the code it covers; tests are not written as a separate failing-first commit.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Zulip monorepo; all paths are relative to the repository root.
- Server: `zerver/`, `zproject/`, `templates/`, `puppet/`. Web app: `web/src/`, `web/templates/`, `web/tests/`. Documentation: `docs/`, `starlight_help/`, `api_docs/`.
- Design documents are referred to by file name (`data-model.md`, `research.md`, `contracts/…`, `quickstart.md`) and live in `specs/001-email-in-channel-posting/`.
- Field constraints are defined only in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` and do not repeat them.
- "Plan commit N" refers to the numbered list under "Commit sequence" in plan.md.

## Decisions made while generating tasks

Nobody was available to answer questions; these choices were made here and should be read with research.md §14.

1. **Test tasks are included** and travel with their implementation (see "Tests" above).
2. **Plan commit 3 (channel fields, address model, enable/view/regenerate API) is placed in Phase 2**, not in the User Story 4 phase, because every posting story needs an enabled channel with an address and the API is one coherent commit. User Story 4's phase therefore holds the web UI and the story's end-to-end tests.
3. **Phases follow spec priority (US1 → US7)**, which differs from the plan's commit order (notices, content, replies, accounts-less, catch-all, retention, web app, docs). Both orders work: each story phase after US1 touches the pipeline at a separate, named extension point. If the plan's commit order is preferred, run Phase 8 (US6) directly after Phase 3.
4. **Plan commit 12 (web app) is split by surface** across US4 (channel settings), US2 (reply-address invalidation), and US7 (catch-all setting), giving three smaller frontend commits.
5. **Plan commit 11 (retention, cleanup, log command) is in the final phase**, since it serves FR-045 – FR-047 across all stories. The `EmailInLog` table itself is created in US1, where the duplicate guard needs it.
6. **`EmailInLog.dedup_key`** is described in the constraint paragraph of data-model.md rather than in the field table; it is treated as a field of that model.
7. **`SenderVerification` attributes**: data-model.md lists `result`, `from_address`, `method`, `aligned_domain`; contracts/inbound-mail.md shows the queue event with `verification`, `from_address`, `aligned_domain`, `mail_from`, `peer`. The queue event contract is authoritative for the serialized form; the dataclass carries all of those values.
8. research.md §14 item 9 says "three new tables"; data-model.md defines four. data-model.md is followed.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prep refactor and server configuration that everything else builds on. Corresponds to plan commits 1 and 2.

- [X] T001 Move the upload size and quota checks out of `zerver/views/upload.py` into a shared helper in `zerver/lib/upload/__init__.py` and call it from the view, with no behavior change (research.md §6; pure refactor, verified by the unchanged `zerver/tests/test_upload.py`)
- [X] T002 Declare every setting listed in contracts/server-settings.md with its default in `zproject/default_settings.py`, document the administrator-facing ones in `zproject/prod_settings_template.py`, and add any derived values to `zproject/computed_settings.py`
- [X] T003 [P] Add a Django system check in `zerver/checks.py` that fails startup for the invalid `EMAIL_IN_SENDER_VERIFICATION_MODE` combinations described in contracts/server-settings.md, with tests in `zerver/tests/test_settings.py`
- [X] T004 Expose `server_email_in_enabled` in `zerver/lib/events.py` (`fetch_initial_state_data`) as defined in contracts/rest-api.md, document it under `POST /register` in `zerver/openapi/zulip.yaml`, start the feature's API changelog file with `tools/create-api-changelog` (`api_docs/unmerged.d/ZF-XXXXXX.md`, per `.claude/rules/api-changelog.md`), and cover it in `zerver/tests/test_events.py` and `zerver/tests/test_home.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Channel state, the inbound address and its API, the address grammar, and sender verification. Corresponds to plan commits 3 and 4.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Channel state and inbound address (plan commit 3)

- [X] T005 Add `data-model.md` `Stream.email_in_enabled` and `data-model.md` `Stream.email_in_allow_senders_without_accounts` to `zerver/models/streams.py` with a migration in `zerver/migrations/` (follow `docs/subsystems/schema-migrations.md`)
- [X] T006 Create `zerver/models/email_in.py` with the `ChannelEmailInAddress` model — `data-model.md` `ChannelEmailInAddress.realm`, `ChannelEmailInAddress.channel`, `ChannelEmailInAddress.token`, `ChannelEmailInAddress.issued_by`, `ChannelEmailInAddress.date_issued` — re-export it from `zerver/models/__init__.py`, and add its migration in `zerver/migrations/`
- [X] T007 Add the `CHANNEL_EMAIL_IN_ADDRESS_REGENERATED` event type to `zerver/models/realm_audit_logs.py` as defined in data-model.md ("`RealmAuditLog` event types")
- [X] T008 Add `encode_channel_email_in_address` and `encode_email_in_reply_address` helpers to `zerver/lib/email_mirror_helpers.py`, substituting into `EMAIL_GATEWAY_PATTERN` per the address grammar in contracts/inbound-mail.md and research.md §4
- [X] T009 Include the two channel properties from T005 in stream and subscription objects and `stream` `update` events: `zerver/lib/types.py`, `zerver/lib/streams.py`, `zerver/lib/subscription_info.py`, `zerver/lib/event_types.py`, `zerver/lib/event_schema.py`, `zerver/lib/events.py` (contracts/rest-api.md "Channel objects"; the token is never part of these)
- [X] T010 Implement the property-change actions in `zerver/actions/streams.py` (event, `RealmAuditLog.CHANNEL_PROPERTY_CHANGED`; enabling for the first time creates the `ChannelEmailInAddress` row, disabling keeps it) and `do_regenerate_channel_email_in_address` in new `zerver/actions/email_in.py` (single update of token, issuer, date; audit log entry without the token), per data-model.md `ChannelEmailInAddress` lifecycle notes
- [X] T011 Add the `email_in_enabled` and `email_in_allow_senders_without_accounts` parameters to `PATCH /json/streams/{stream_id}`, and add `GET /json/streams/{stream_id}/email_in_address` and `POST /json/streams/{stream_id}/email_in_address/regenerate`, in `zerver/views/streams.py` and `zproject/urls.py`, with exactly the permission checks, responses, and errors in contracts/rest-api.md
- [X] T012 Document T009 – T011 in `zerver/openapi/zulip.yaml` (new fields, parameters, two endpoints, with `**Changes**` notes), add curl/Python examples where the OpenAPI tests require them (`zerver/openapi/python_examples.py`), and extend the changelog file from T004 in `api_docs/unmerged.d/`
- [X] T013 Add the non-exported table entry for `zerver_channelemailinaddress` (with a comment, like `zerver_channelemailaddress`) in `zerver/lib/export.py`, and make the two `Stream` flags round-trip in `zerver/lib/import_realm.py` if needed, per data-model.md "Export, import, and deletion"; cover in `zerver/tests/test_import_export.py`
- [X] T014 Tests for T005 – T012 in `zerver/tests/test_subs.py` (property changes, permissions, server switch off error, address creation on first enable, same address after disable/re-enable, regenerate invalidates and audit-logs, `GET` returns the identical "Invalid channel ID" error for no access / nonexistent / archived, regenerate omits `email` for metadata-only administrators) and `zerver/tests/test_events.py` (event schema for both properties)

### Sender verification and queue event (plan commit 4)

- [X] T015 Add `dkimpy`, `pyspf`, and an explicit `tldextract` dependency to `pyproject.toml` and regenerate `uv.lock`; confirm maintenance status and exact APIs of each before adding, as research.md §2 requires
- [X] T016 Create `zerver/lib/email_in_verification.py` implementing the rules in research.md §2: single-`From` requirement, aligned DKIM and aligned SPF with relaxed alignment from the bundled public-suffix snapshot (no network), the DKIM-only replay hardening (signed header set, no `l=`, envelope recipient in signed `To`/`Cc`, key and algorithm minimums), DNS temporary failure as a distinct result, a 10-second bound, and the `"authentication_results"` mode restricted to `EMAIL_IN_TRUSTED_AUTHSERV_ID` and `EMAIL_IN_TRUSTED_RELAY_NETWORKS`; define the `SenderVerification` dataclass from data-model.md "Non-persistent types" here or in `zerver/lib/email_in.py`
- [X] T017 Call the verifier at `DATA` time in `zerver/lib/email_mirror_server.py` when `EMAIL_IN_ENABLED`, answer `451 4.7.5` on temporary failure, and add the `email_in` key to each queue event exactly as in contracts/inbound-mail.md "Queue event"; with the switch off the event and all responses are unchanged
- [X] T018 Pass the `email_in` key from the queue event through `zerver/worker/email_mirror.py` into `process_message` in `zerver/lib/email_mirror.py`, treating a missing key as `not_evaluated`; legacy processing ignores it
- [X] T019 [P] Add `--verified-as-from` to `zerver/management/commands/send_to_email_mirror.py`, raising `CommandError` unless `settings.DEVELOPMENT`, per contracts/server-settings.md; test in `zerver/tests/test_email_mirror.py` or `zerver/tests/test_management_commands.py`
- [X] T020 Create `zerver/tests/test_email_in.py` with verification tests using locally generated DKIM keys and a stubbed DNS resolver (never the network): aligned/unaligned DKIM and SPF, multiple `From`, differing `Sender`, the replay cases from plan.md "Test strategy" (signed message re-sent to another recipient, `l=` tag, unsigned `To`), weak key / `rsa-sha1`, DNS timeout → `451`, in-message `Authentication-Results` ignored in `"local"` mode, trusted-relay mode from inside and outside the trusted networks, and the queue event shape

**Checkpoint**: Channels can be enabled and have an address retrievable through the API; the SMTP server produces an out-of-band verdict. Nothing is posted through the new forms yet.

---

## Phase 3: User Story 1 - Email a channel and have it appear as me (Priority: P1) 🎯 MVP

**Goal**: A verified email from an organization member to a channel's inbound address is posted as that member, in the topic named by the subject, with every in-app check applied. Corresponds to plan commit 5.

**Independent Test**: With email-in enabled for one channel, send a verified email from a member to the channel's address (`./manage.py send_to_email_mirror --verified-as-from`, or the SMTP handler in tests) and confirm a message appears under that member's name in the topic matching the subject; unverified, unpermitted, and deactivated senders post nothing (quickstart.md scenario 2).

### Implementation for User Story 1

- [X] T021 [US1] Add the `EmailInLog` model to `zerver/models/email_in.py` with its migration in `zerver/migrations/` — `data-model.md` `EmailInLog.received_at`, `EmailInLog.realm`, `EmailInLog.recipient_redacted`, `EmailInLog.target_kind`, `EmailInLog.channel`, `EmailInLog.claimed_sender`, `EmailInLog.verification_result`, `EmailInLog.resolved_user`, `EmailInLog.outcome`, `EmailInLog.reason`, `EmailInLog.message`, `EmailInLog.failure_notice_sent`, `EmailInLog.fingerprint`, `EmailInLog.size_bytes`, and `EmailInLog.dedup_key` (the unique nullable column described under that table's "Constraint" paragraph) — re-export from `zerver/models/__init__.py` and add `zerver_emailinlog` to the non-exported tables in `zerver/lib/export.py`
- [X] T022 [US1] Create `zerver/lib/email_in.py` with the non-persistent types from data-model.md (`SenderResolution`, `EmailInTarget`, `EmailInRefusal`) and strict parsing of the channel and reply forms per the grammar in contracts/inbound-mail.md; channel resolution looks the row up by channel id, compares the token in constant time, and raises one indistinguishable refusal for every failure listed in research.md §4
- [X] T023 [US1] Extend `redact_email_address` in `zerver/lib/email_mirror.py` to redact the new address forms, and add an audit helper in `zerver/lib/email_in.py` that writes one `EmailInLog` row per (inbound email, recipient) and a matching log line on the existing `zerver.lib.email_mirror` logger, never including bodies or tokens (FR-045, FR-046; research.md §12)
- [X] T024 [US1] Add per-sender, per-channel, and per-realm `RateLimitedObject` subclasses in `zerver/lib/email_in.py` next to the pattern of `RateLimitedRealmMirror`, using `RATE_LIMITING_EMAIL_IN_SENDER_RULES`, `RATE_LIMITING_EMAIL_IN_CHANNEL_RULES`, and the existing `RATE_LIMITING_MIRROR_REALM_RULES` (research.md §11)
- [X] T025 [US1] Implement sender resolution in `zerver/lib/email_in.py`: realm only from the resolved address; the event's `from_address` must equal the parsed `From`; match case-insensitively on `delivery_email` against active, non-bot, non-mirror-dummy users of that realm; unverified mail matching a member is dropped (research.md §6; contracts/inbound-mail.md "Processing outcomes")
- [X] T026 [US1] Implement posting for channel targets in `zerver/lib/email_in.py`: duplicate guard by inserting the `EmailInLog` row with its `dedup_key` before posting (research.md §11), topic derivation per contracts/inbound-mail.md, body extraction with the existing `extract_body` helpers, and `check_send_message` as the resolved user with client "Email gateway" and no bypass flags; a `JsonableError` becomes a logged refusal (the notice hook is filled in by US6); no-account senders are refused here until US5
- [X] T027 [US1] Dispatch the new address forms ahead of the legacy decoder in `process_message` in `zerver/lib/email_mirror.py` only when `EMAIL_IN_ENABLED`, leaving the legacy path and its texts unchanged; refuse and log new-form addresses arriving without an envelope (IMAP polling, research.md §3)
- [X] T028 [US1] Add the `RCPT`-time and `DATA`-time early refusals for channel addresses to `zerver/lib/email_mirror_server.py` with the exact codes and texts in contracts/inbound-mail.md "SMTP responses" (fixed `550 5.1.1`, `451 4.7.1` for realm/channel/sender limits, `550 5.7.26` for unverified mail no accepted recipient can take), writing an `EmailInLog` row with outcome `REFUSED_AT_SMTP` for each
- [X] T029 [US1] Tests in `zerver/tests/test_email_in.py` (class for User Story 1) driving `handle_RCPT`/`handle_DATA` and the worker: all five acceptance scenarios; security invariants 1, 2, 3, and 9 from plan.md; organization taken only from the recipient with the same address in two realms; `From` matching a bot; envelope recipient differing from `To`; several channel recipients processed independently; duplicate delivery posts once; long subject and `Re:`/`Fwd:` prefixes; each rate limit; `EmailInLog` rows contain no token or body; and a run of the existing `zerver/tests/test_email_mirror.py` cases with `EMAIL_IN_ENABLED` both off and on without modifying them (SC-010)

**Checkpoint**: User Story 1 is functional and testable on its own; this is the MVP.

---

## Phase 4: User Story 2 - Reply by email to a channel message (Priority: P2)

**Goal**: Replying to a channel-message notification email posts the reply as the notified user in the referenced message's current channel and topic, through expiring, revocable, opaque reply tokens. Corresponds to plan commit 8 and part of plan commit 12.

**Independent Test**: Trigger a notification email for a message in an enabled channel, confirm `Reply-To` is `reply+<40 hex>@…`, reply to it and confirm the post lands in the message's current topic as that user; after a password change the reply address is refused; a direct-message notification still carries the legacy `mm…` address (quickstart.md scenario 3).

### Implementation for User Story 2

- [X] T030 [US2] Add the `EmailInReplyToken` model to `zerver/models/email_in.py` with its migration in `zerver/migrations/` — `data-model.md` `EmailInReplyToken.realm`, `EmailInReplyToken.user_profile`, `EmailInReplyToken.message`, `EmailInReplyToken.token_hash`, `EmailInReplyToken.date_issued`, `EmailInReplyToken.expires_at`, `EmailInReplyToken.times_used`, `EmailInReplyToken.revoked_at`, and the (`user_profile`, `revoked_at`) index — plus the `USER_EMAIL_IN_REPLY_TOKENS_REVOKED` event type in `zerver/models/realm_audit_logs.py` (data-model.md "`RealmAuditLog` event types"), re-export from `zerver/models/__init__.py`, and add `zerver_emailinreplytoken` to the non-exported tables in `zerver/lib/export.py`
- [X] T031 [US2] Add token issue and lookup to `zerver/lib/email_in.py`: generate the token, store only its hash, and resolve a reply address to a row following the state diagram under `EmailInReplyToken` in data-model.md (expired, exhausted, revoked, inactive user, deleted message)
- [X] T032 [US2] Select the `Reply-To` in `zerver/lib/email_notifications.py`: issue an `EmailInReplyToken` instead of an `mm` address only when `EMAIL_IN_ENABLED`, the notification is for a channel message, and that channel has `email_in_enabled`; every other case, including direct messages, is unchanged (research.md §7; FR-024)
- [X] T033 [US2] Implement reply processing in `zerver/lib/email_in.py`: increment `times_used` atomically under a row lock, re-read the referenced message for its current channel and topic, strip quoted text, post with `check_send_message` as the token's user with no bypass flags, drop automated mail, and refuse with the `message_deleted` reason when the message is gone (contracts/inbound-mail.md "Processing outcomes")
- [X] T034 [US2] Add the `RCPT`-time reply-address responses to `zerver/lib/email_mirror_server.py` — the "no longer valid" text for expired, exhausted, revoked, or inactive-user tokens and the generic text for unknown tokens — per contracts/inbound-mail.md "SMTP responses"
- [X] T035 [US2] Implement `do_revoke_email_in_reply_tokens` in `zerver/actions/email_in.py` (bulk revoke plus audit log entry with the reason) and call it from `do_change_password` and `do_change_user_delivery_email` in `zerver/actions/user_settings.py` and `do_deactivate_user` in `zerver/actions/users.py`
- [X] T036 [US2] Add `DELETE /json/users/me/email_in_reply_addresses` in `zerver/views/user_settings.py` and `DELETE /json/users/{user_id}/email_in_reply_addresses` in `zerver/views/users.py`, with routes in `zproject/urls.py`, OpenAPI documentation in `zerver/openapi/zulip.yaml`, and a changelog entry in `api_docs/unmerged.d/`, per contracts/rest-api.md
- [X] T037 [US2] Tests: `zerver/tests/test_email_in.py` (class for User Story 2: all five acceptance scenarios; security invariant 4 — a token cannot post elsewhere or read anything; permission re-check at use; expiry, use cap, each revocation trigger; forwarded address still posts as the original recipient only in that conversation; vacation auto-reply is dropped; reply to a deleted message; resolved-topic rules), `zerver/tests/test_email_notifications.py` (`Reply-To` selection for enabled channel, disabled channel, switch off, direct message), and `zerver/tests/test_users.py` / `zerver/tests/test_settings.py` (both `DELETE` endpoints, permissions, idempotence, audit log)
- [X] T038 [P] [US2] Add the "Invalidate reply-by-email addresses" control with a confirmation dialog to `web/templates/settings/account_settings.hbs` and `web/src/settings_account.ts`, and the same action to the manage-user modal in `web/src/user_profile.ts`, shown only when `server_email_in_enabled` (add the field to `web/src/state_data.ts` if T042 has not yet); node tests in `web/tests/`; visual check in light and dark themes per `.claude/skills/visual-test/SKILL.md`

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Attachments and images come through (Priority: P3)

**Goal**: HTML bodies become Zulip-formatted text; attachments and inline images are stored through the normal upload path with its limits; remote images render through the existing Camo path; the server makes no request to any URL from an email. Corresponds to plan commit 7.

**Independent Test**: Send a verified HTML email with one attachment, one `cid:` inline image, and one remote image; confirm formatted text, a working attachment link, the inline image previewed in position, and the remote image rendered through Camo; an email referencing `http://169.254.169.254/…` or `http://localhost:…` is posted with those URLs as plain text and causes no outbound connection (quickstart.md scenario 4).

### Implementation for User Story 3

- [X] T039 [P] [US3] Add a converter subclass in `zerver/lib/markdown/from_html.py` implementing research.md §8: `cid:` sources replaced by a caller-supplied mapping, the lexical remote-image filter (scheme, IP ranges including alternate IPv4 spellings, local and single-label names, credentials, ports), the `EMAIL_IN_MAX_REMOTE_IMAGES` cap, code-span output for filtered or over-limit references and for all remote references when `CAMO_URI` is unset, and removal of 1×1, zero-sized, or hidden images; unit tests beside the existing `convert_html_to_markdown` tests in `zerver/tests/test_markdown.py`
- [X] T040 [US3] Build email-in content in `zerver/lib/email_in.py`: prefer the HTML part, apply the existing quote and footer stripping, upload inline images and attachments as the posting identity through the shared helper from T001 (same size, quota, and file-type handling as in-app uploads), substitute inline image URLs before conversion, link remaining attachments after the body, enforce `EMAIL_IN_MAX_ATTACHMENTS`, list skipped items in the post and record outcome `POSTED_WITH_OMISSIONS` or reason `attachment_rejected`, handle attachment-only and empty (`no_content`) emails, and truncate over-long bodies the way the app does; keep shared helpers in `zerver/lib/email_mirror.py`
- [X] T041 [US3] Add multipart fixtures (attachment, inline image, remote image, non-public image URLs, tracking pixel) under `zerver/tests/fixtures/email/` and tests in `zerver/tests/test_email_in.py` (class for User Story 3): all six acceptance scenarios; uploads owned by the posting identity and governed by channel access; quota and size refusals matching the upload endpoint; security invariant 5 as a test that fails on any outbound connection during processing (`responses` with no registered URLs plus a socket guard, SC-006); HTML with scripts, styles, forms, and frames yields text only

**Checkpoint**: User Stories 1 – 3 work independently.

---

## Phase 6: User Story 4 - See, share, and control a channel's inbound address (Priority: P4)

**Goal**: Channel settings show the inbound address with a copy control to users who can read and post, and let channel administrators enable, disable, opt in to senders without accounts, and regenerate. The backend API was built in Phase 2 (T005 – T014); this phase adds the web UI and the story's end-to-end tests. Part of plan commit 12.

**Independent Test**: In channel settings, view and copy the address; disable email-in and confirm mail to the address is refused; re-enable and confirm the same address works; regenerate and confirm the old address is unknown; with the server switch off no email-in UI appears (quickstart.md scenarios 1 and 8).

### Implementation for User Story 4

- [X] T042 [P] [US4] Add `server_email_in_enabled` to `web/src/state_data.ts` and the two channel properties to `web/src/stream_types.ts` and `web/src/sub_store.ts`, and handle their `stream` `update` events in the existing stream event dispatch code under `web/src/`, updating `web/tests/lib/events.cjs` and `web/tests/dispatch_subs.test.cjs`
- [X] T043 [US4] Add the "Email-in" section to `web/templates/stream_settings/stream_settings.hbs` and `web/src/stream_edit.ts` per the "Web app surfaces" table in contracts/rest-api.md: hidden unless `server_email_in_enabled`; enable toggle and "Accept mail from senders without accounts" checkbox usable only by channel administrators; address fetched on demand from the `GET` endpoint with a copy button, showing nothing address-related when the request is refused; "Generate new address" with a confirmation dialog; the legacy "Generate email address" control unchanged; all strings translatable
- [X] T044 [US4] Node tests for T043 in `web/tests/stream_edit.test.cjs` (and `web/tests/stream_settings_ui.test.cjs` if rendering is covered there), and a visual check of the section as administrator, member, and non-member guest, in light and dark themes and at narrow widths, per `.claude/skills/visual-test/SKILL.md` and `.claude/rules/ui-testing.md`
- [X] T045 [P] [US4] End-to-end tests in `zerver/tests/test_email_in.py` (class for User Story 4): mail to a disabled channel's address gets the generic refusal; re-enabling restores the same address; mail to a regenerated address is unknown; a non-member cannot retrieve a private channel's address through any API payload or event (FR-003); with `EMAIL_IN_ENABLED` off, legacy `GET /json/streams/{stream_id}/email_address` behavior is unchanged

**Checkpoint**: User Stories 1 – 4 work independently.

---

## Phase 7: User Story 5 - Senders without an account post through an explicitly opened channel (Priority: P5)

**Goal**: A channel that opted in accepts mail from addresses with no account, posted as the email gateway bot with the address shown and mentions neutralized. Corresponds to plan commit 9.

**Independent Test**: Email an enabled channel from an address with no account and confirm it is refused; turn on "Accept mail from senders without accounts" and resend; the message appears from the Email Gateway bot with the address shown, and an `@**all**` in the body notifies no one (quickstart.md scenario 5).

### Implementation for User Story 5

- [X] T046 [US5] Add a mention-neutralizing helper to `zerver/lib/email_in.py` that rewrites user, wildcard, topic-wildcard, and group mention syntax to silent mentions using the patterns in `zerver/lib/mention.py` (research.md §6)
- [X] T047 [US5] Implement gateway-identity posting in `zerver/lib/email_in.py` for the `SenderWithoutAccount` resolution, gated on `data-model.md` `Stream.email_in_allow_senders_without_accounts`: post as `EMAIL_GATEWAY_BOT` with the `**From:** <address>` preamble and `(unverified)` suffix defined in contracts/inbound-mail.md, attachments owned by the bot, mentions neutralized; without the opt-in, refuse with the generic reason
- [X] T048 [US5] Apply the `DATA`-time rule in `zerver/lib/email_mirror_server.py` that unverified mail is accepted when an accepted recipient is a channel accepting senders without accounts, and is then silently dropped in the worker if its `From` matches a member, so the SMTP response does not reveal membership (research.md §9 step 2)
- [X] T049 [US5] Tests in `zerver/tests/test_email_in.py` (class for User Story 5): all three acceptance scenarios; `From` matching a bot or system account treated as no account; unverified mail claiming a member's address is never posted under any identity on an opted-in channel (FR-009); user, wildcard, topic-wildcard, and group mentions produce no mention flags or notifications

**Checkpoint**: User Stories 1 – 5 work independently.

---

## Phase 8: User Story 6 - Know when an email did not post (Priority: P6)

**Goal**: A verified sender, or the owner of a valid reply token, receives one plain-language failure notice when their email is not posted; nobody else receives anything, and no notice or SMTP response discloses a channel's existence. Corresponds to plan commit 6.

**Independent Test**: As a verified member, send an email that will be refused (no permission, oversize attachment) and confirm exactly one notice arrives in `/emails`; send the same from an unverified sender and confirm none; send verified mail to a wrong token, nonexistent id, disabled channel, and inaccessible private channel and confirm identical generic outcomes (quickstart.md scenarios 2.4 and 6).

### Implementation for User Story 6

- [X] T050 [P] [US6] Create `templates/zerver/emails/email_in_failure_notice.html`, `templates/zerver/emails/email_in_failure_notice.txt`, and `templates/zerver/emails/email_in_failure_notice.subject.txt` with the elements and reason texts in contracts/inbound-mail.md "Failure notice (outbound)"
- [X] T051 [US6] Implement notice sending in `zerver/lib/email_in.py` through `send_email`: eligibility (verified `From`, or the reply token's owner at their own address), the headers in the contract, the excerpt bounded by `EMAIL_IN_FAILURE_NOTICE_EXCERPT_LENGTH` with URLs removed, the channel name and specific reason only when the verified sender has content access, suppression for automated mail as listed in the contract, a per-recipient limiter using `RATE_LIMITING_EMAIL_IN_NOTICE_RULES`, at most one notice per (inbound email, recipient), and setting `data-model.md` `EmailInLog.failure_notice_sent`
- [X] T052 [US6] Call the notice sender from every worker-side refusal in `zerver/lib/email_in.py` that exists at this point (channel posting, reply processing, attachment rejection, sender without account on a channel that has not opted in), mapping each `EmailInRefusal` reason to its text; rate-limit refusals never produce a notice per message
- [X] T053 [US6] Enforce `EMAIL_IN_MAX_MESSAGE_SIZE_MIB` through `aiosmtpd`'s `data_size_limit` in `zerver/lib/email_mirror_server.py` (advertised via `SIZE`, `552 5.3.4`), only while `EMAIL_IN_ENABLED` (FR-044)
- [X] T054 [US6] Tests in `zerver/tests/test_email_in.py` (class for User Story 6): all four acceptance scenarios; security invariant 6 as a table-driven test comparing SMTP responses and notices byte-for-byte across unknown, wrong-token, disabled, regenerated, archived, nonexistent, and no-access-private-channel variants; security invariant 7 (no notice to unverified addresses or for bounces, auto-replies, list mail, null return path); notice content has no attachments, HTML, or links; notice rate limit; reply-token owner receives the notice at their own address regardless of `From`; oversize message refusal

**Checkpoint**: User Stories 1 – 6 work independently.

---

## Phase 9: User Story 7 - Misaddressed mail is not silently lost (Priority: P7)

**Goal**: An organization administrator can designate a catch-all channel; mail to an address on that organization's host that is not shaped like any channel or reply address is posted there as the gateway bot. Corresponds to plan commit 10 and part of plan commit 12.

**Independent Test**: Set the catch-all channel to a new private channel "email", send mail to `northstar@<realm host>`, and confirm it appears there from the Email Gateway bot with sender and recipient labeled unverified; mail to `channel+<id>+<wrong token>@…` is refused, not routed (quickstart.md scenario 7).

### Implementation for User Story 7

- [X] T055 [US7] Add `data-model.md` `Realm.email_in_catch_all_channel` to `zerver/models/realms.py` with its migration in `zerver/migrations/`, following `moderation_request_channel` throughout: `realm_email_in_catch_all_channel_id` in `zerver/lib/events.py`, `zerver/lib/event_types.py`, and `zerver/lib/event_schema.py`; clearing on channel archive in `zerver/actions/streams.py`; id remapping in `zerver/lib/import_realm.py`
- [X] T056 [US7] Add the `email_in_catch_all_channel_id` parameter to `PATCH /json/realm` in `zerver/views/realm.py` and `zerver/actions/realm_settings.py` with the validation, permission, and event in contracts/rest-api.md; document the parameter and the register field in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`
- [X] T057 [US7] Implement catch-all resolution and posting in `zerver/lib/email_in.py` and the corresponding `RCPT` handling in `zerver/lib/email_mirror_server.py`: step 5 of "Resolution order" in contracts/inbound-mail.md (realm only when the recipient domain equals exactly one active realm's host; never for local parts shaped like new or legacy channel or reply addresses), posting as the gateway bot with claimed sender and recipient labeled unverified, mentions neutralized with the helper from T046, the same content handling and rate limits, and outcome `ROUTED_TO_CATCH_ALL`
- [X] T058 [US7] Tests in `zerver/tests/test_email_in.py` (class for User Story 7: all three acceptance scenarios; shared gateway host that is not a realm host is refused; legacy-shaped and new-shaped local parts with bad tokens are never routed; never attributed to a member even when verified; no mentions) and in `zerver/tests/test_realm.py`, `zerver/tests/test_events.py`, `zerver/tests/test_subs.py` (archiving clears the setting), and `zerver/tests/test_import_export.py`
- [X] T059 [P] [US7] Add the catch-all channel dropdown to `web/templates/settings/organization_settings_admin.hbs` and `web/src/settings_org.ts` (with `web/src/state_data.ts`, `web/src/settings_components.ts`, and `web/src/server_events_dispatch.js` as `moderation_request_channel` does), default "Disabled", shown to administrators only when `server_email_in_enabled`, with the suggestion to create a private "email" channel and a warning when a public or web-public channel is selected; update `web/tests/settings_org.test.cjs`, `web/tests/dispatch.test.cjs`, and `web/tests/lib/events.cjs`; visual check in light and dark themes

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Retention and administrator tooling (plan commit 11), documentation (plan commit 13), and final verification.

- [X] T060 Add the `EmailInRawMessage` model to `zerver/models/email_in.py` with its migration in `zerver/migrations/` — `data-model.md` `EmailInRawMessage.log`, `EmailInRawMessage.realm`, `EmailInRawMessage.content`, `EmailInRawMessage.expires_at` — add `zerver_emailinrawmessage` to the non-exported tables in `zerver/lib/export.py`, and write a row from the audit helper in `zerver/lib/email_in.py` only under the conditions stated beneath that table in data-model.md
- [X] T061 [P] Create `zerver/management/commands/email_in_log.py` with the filters, output columns, and `--show-raw` option in contracts/server-settings.md (SC-009)
- [X] T062 [P] Create `zerver/management/commands/email_in_cleanup.py` deleting expired raw messages, expired reply tokens, and log rows older than `EMAIL_IN_LOG_RETENTION_DAYS`, and add a daily cron entry under `puppet/zulip/files/cron.d/` (data-model.md "Export, import, and deletion")
- [X] T063 Tests for T060 – T062 in `zerver/tests/test_email_in.py` and `zerver/tests/test_management_commands.py`: raw message kept only for non-`POSTED` outcomes and never when retention is 0; cleanup boundaries; realm deletion removes rows of all four tables; every processed email in the suite's scenarios has exactly one outcome row (SC-009); security invariant 8 across all outcomes
- [X] T064 [P] Update `docs/production/email-gateway.md` and `docs/production/settings.md`: enabling the feature, SMTP-only support (not IMAP polling), sender verification modes and their DNS requirements, every setting in contracts/server-settings.md, the audit and cleanup commands, and retention
- [X] T065 [P] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and `starlight_help/src/content/docs/using-zulip-via-email.mdx` following `docs/documentation/helpcenter.md`: the channel inbound address, who can see it, enabling and regenerating, senders without accounts, replying by email and invalidating reply addresses, the catch-all channel, and why an email may not be posted
- [X] T066 Finalize API documentation: confirm every addition in contracts/rest-api.md is in `zerver/openapi/zulip.yaml` with a `**Changes**` note and listed in the feature's file under `api_docs/unmerged.d/`, and that `zerver.tests.test_openapi` passes
- [X] T067 Run the "Automated checks" block of quickstart.md (`./tools/test-backend` modules listed there with `--coverage` for the new files, `./tools/test-js-with-node`, `./tools/lint`, `./tools/test-migrations`) and fix any gap, keeping `zerver/tests/test_email_mirror.py`'s existing cases unmodified
- [X] T068 Walk through manual scenarios 1 – 8 of quickstart.md in the development environment and record any deviation; then run the `/self-review` checklist in `.claude/skills/self-review/SKILL.md`
- [X] T069 Bring the unconfirmed decisions in research.md §14 and in "Decisions made while generating tasks" above to maintainers before merge (security-sensitive code, migrations, and API design all apply per `AGENTS.md` "When to Pause and Discuss")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 is independent of T002 – T004; T003 and T004 need T002.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Within it, T005 – T014 (channel state and API) and T015 – T020 (verification) are independent groups.
- **User Story 1 (Phase 3)**: Depends on Foundational. Builds the pipeline every other mail-processing story extends.
- **User Stories 2, 3, 5, 6, 7 (Phases 4, 5, 7, 8, 9)**: Each depends on User Story 1's pipeline in `zerver/lib/email_in.py` (address resolution, `EmailInLog`, rate limiters, refusal type).
- **User Story 4 (Phase 6)**: The UI tasks (T042 – T044) depend only on Foundational; T045 needs User Story 1's SMTP refusals.
- **Polish (Phase 10)**: T060 – T063 need User Story 1 (and User Story 2 for reply-token cleanup); documentation and final checks need all desired stories.

### User Story Dependencies

```text
Setup ─► Foundational ─┬─► US1 (P1, MVP) ─┬─► US2 (P2)
                       │                  ├─► US3 (P3)
                       │                  ├─► US5 (P5) ─► US7 (P7, reuses T046)
                       │                  └─► US6 (P6)
                       └─► US4 UI (P4)  (T045 also needs US1)
```

- **US2, US3, US5** are independent of each other.
- **US6** adds notices for whichever refusal sources exist when it is implemented (T052). If US6 is implemented before US2, US3, or US5 (the plan's commit order), each of those stories must call the notice sender for its own refusals when it lands; if after (this document's order), T052 covers them all.
- **US7** reuses the gateway-identity posting and mention neutralization from US5 (T046, T047).
- US1 acceptance scenario 2 and US2 acceptance scenarios 3 – 4 say the sender "is told"; until US6 lands, those refusals are logged and, where the contract defines one, answered at SMTP time, but no notice email is sent.

### Within Each User Story

- Models and migrations before library code; library code before SMTP-server and view changes; tests in the same commit as the code they cover.
- Tasks that edit `zerver/lib/email_in.py`, `zerver/lib/email_mirror_server.py`, `zerver/models/email_in.py`, `zerver/openapi/zulip.yaml`, or `zerver/tests/test_email_in.py` are sequential with each other, since they share files.
- Each migration must be numbered after the latest one on the branch at the time it is written.

### Parallel Opportunities

- Phase 1: T001 alongside T002; then T003 alongside T004.
- Phase 2: the verification group (T015 – T020) alongside the channel-state group (T005 – T014); T019 alongside T016 – T018.
- After User Story 1: US2, US3, and US5 touch different extension points and can be developed on separate branches, with merge care in `zerver/lib/email_in.py` and `zerver/tests/test_email_in.py`.
- Web tasks T038, T042 – T044, and T059 can proceed alongside any backend story once the API they call exists.
- Phase 10: T061, T062, T064, T065 are in different files.

---

## Parallel Example: Foundational phase

```bash
# Two developers (or agents) after Phase 1:
Task: "T005–T014 Channel fields, ChannelEmailInAddress, enable/view/regenerate API"   # zerver/models, actions, views, openapi
Task: "T015–T020 Sender verification module, SMTP DATA hook, queue event, tests"      # zerver/lib/email_in_verification.py, email_mirror_server.py
```

## Parallel Example: User Story 1

```bash
# US1's backend tasks share zerver/lib/email_in.py and run in order (T021 → T029).
# Work that can proceed at the same time, in other files:
Task: "T042 [US4] Add server_email_in_enabled and channel properties to web/src/state_data.ts, stream_types.ts, sub_store.ts"
Task: "T043 [US4] Email-in section in web/templates/stream_settings/stream_settings.hbs and web/src/stream_edit.ts"
```

## Parallel Example: after User Story 1

```bash
Task: "T039 [US3] Converter subclass in zerver/lib/markdown/from_html.py with tests in zerver/tests/test_markdown.py"
Task: "T050 [US6] Failure notice templates in templates/zerver/emails/email_in_failure_notice.*"
Task: "T038 [US2] Reply-address invalidation controls in web/src/settings_account.ts and web/src/user_profile.ts"
Task: "T059 [US7] Catch-all dropdown in web/src/settings_org.ts"   # once T055–T056 exist
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories; includes the API to enable a channel and read its address)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 2, with the address obtained from `GET /json/streams/{stream_id}/email_in_address`
5. The result ships dark: both switches are off by default, so it is safe to merge and deploy before any other story

### Incremental Delivery

1. Setup + Foundational → channels can be enabled; verdicts are produced
2. US1 → members post by email (MVP)
3. US2 → reply by email
4. US3 → attachments and images
5. US4 → channel settings UI (needed before design partners can self-serve; consider pulling T042 – T044 forward to follow US1)
6. US5 → senders without accounts
7. US6 → failure notices (needed before enabling for design partners, so refusals are not silent)
8. US7 → catch-all
9. Polish → retention, administrator commands, documentation, final verification

Each step is one or more commits that pass lint and tests alone and leave behavior unchanged while `EMAIL_IN_ENABLED` is off.

### Commit mapping

| Plan commit | Tasks |
| --- | --- |
| 1 upload refactor | T001 |
| 2 settings | T002 – T004 |
| 3 models and channel API | T005 – T014 |
| 4 sender verification | T015 – T020 |
| 5 post verified members' mail | T021 – T029 |
| 6 failure notices | T050 – T054 |
| 7 HTML, images, attachment limits | T039 – T041 |
| 8 reply tokens | T030 – T037 |
| 9 senders without accounts | T046 – T049 |
| 10 catch-all | T055 – T058 |
| 11 retention, cleanup, log command | T060 – T063 |
| 12 web app (split by surface) | T042 – T045; T038; T059 |
| 13 documentation | T064 – T066 |

Write commit messages with the `/commit-message` skill.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Every new code path is entered only after the `EMAIL_IN_ENABLED` check and the per-channel flag (security invariant 9)
- Never write a channel or reply token, or a message body, to a log line, an `EmailInLog` row, an event, or an error message
- Do not modify `ChannelEmailAddress`, `MissedMessageEmailAddress`, or the existing cases in `zerver/tests/test_email_mirror.py`
- Do not add any code that opens a network connection to a URL taken from an email
- Stop at any checkpoint to validate the story independently

## Implementation notes

Recorded by `/speckit-implement`. Nobody was available to answer questions, so
the following decisions were made during implementation; all of them, and the
unconfirmed decisions in research.md §14, still need maintainer review before
merge (T069 can only be completed by a human).

### Decisions

- **Legacy addresses with email-in on**: local parts that do not have the
  `channel+…`/`reply+…` form fall through to the existing email gateway code and
  its texts (unless the catch-all channel applies), and queue events for them
  carry no `email_in` key. This keeps every existing case in
  `zerver/tests/test_email_mirror.py` passing unmodified with the switch on;
  `zerver/tests/test_email_in.py` re-runs those classes with
  `EMAIL_IN_ENABLED=True` (SC-010).
- **Rate limits** are enforced in the SMTP conversation only; the worker does
  not apply them again to mail that was already accepted.
- **Reply addresses** keep working after their channel stops accepting email
  (contract: the token, not the channel flag, authorizes a reply).
- **Duplicate guard**: the key includes whether the sender was verified, so an
  unverified copy sent first cannot make the real email a duplicate. Raw email
  is not retained for `DUPLICATE` outcomes.
- **Deactivated members** are refused (`sender_deactivated`), never treated as
  senders without accounts.
- **Channels without named topics** get the subject as a `**Subject:**` line
  in the message.
- **Omitted attachments**: when an email is posted without some attachments,
  the member (or reply-address owner) also gets a notice naming them (US3
  scenario 6); senders without accounts do not.
- **Gateway-bot posts** go through `check_message`/`do_send_messages` with the
  "Email gateway" client rather than `internal_send_stream_message`, so that a
  sender-triggerable rejection (for example an empty subject where topics are
  required) is a logged refusal and not a server error log.
- **Audit log for automatic revocation** (password change, email change,
  deactivation) is written only when reply addresses were actually revoked.
- **`EmailInRefusal`** from data-model.md is named `EmailInRefusalError` in
  code (lint naming rule).
- **T003**: the system check tests are in `zerver/tests/test_checks.py`, where
  the other system checks are tested, not `zerver/tests/test_settings.py`.
- **T037**: the Reply-To test is in
  `zerver/tests/test_message_notification_emails.py`, next to the existing
  Reply-To tests.
- **T062**: the daily cleanup job is declared with `zulip::cron` in
  `puppet/zulip/manifests/app_frontend_once.pp`, as the other cron jobs are;
  there is no `puppet/zulip/files/cron.d/`.
- **T015**: `dkimpy` 1.1.8 and `pyspf` 2.0.14 were added. `pyspf` has had no
  release since 2020; maintainers should confirm it is acceptable.
- **API**: `PATCH /realm` has no entry in `zerver/openapi/zulip.yaml`, so
  `email_in_catch_all_channel_id` is documented through the register field,
  the realm `update_dict` event, and the changelog.
- **Existing query-count tests**: deleting messages makes two more queries
  (clearing `EmailInReplyToken.message` and `EmailInLog.message`), so the
  expected counts in `zerver/tests/test_retention.py` and
  `zerver/tests/test_message_delete.py` were raised by two.

### Verification performed

- `./tools/test-backend` for `test_email_in` (with the legacy gateway classes
  re-run), `test_email_mirror`, `test_checks`, `test_openapi`, `test_events`,
  `test_home`, `test_subs`, `test_realm`, `test_users`, `test_settings`,
  `test_upload`, `test_markdown`, `test_import_export`,
  `test_message_notification_emails`, `test_email_notifications`,
  `test_retention`, `test_message_delete` and others: passing.
- `./tools/test-js-with-node`, `./tools/lint`, `./tools/run-mypy`,
  `./tools/test-migrations`: passing.
- T068: quickstart scenarios 2 and 5 were run in the development environment
  with `send_to_email_mirror` and the queue workers. The channel settings,
  organization settings, and account settings UI were checked with Puppeteer
  screenshots as an administrator (light, dark, narrow). Not done by hand:
  scenarios 3, 4, 6, 7 and 8 (covered by automated tests only), the UI as a
  member and as a guest, the manage-user modal, and the end-to-end SMTP check
  against real DNS.
- Line coverage of `zerver/lib/email_mirror_server.py` could not be measured
  in this environment (code run inside the SMTP event loop is not traced,
  including the pre-existing lines); the other new modules are fully covered.
