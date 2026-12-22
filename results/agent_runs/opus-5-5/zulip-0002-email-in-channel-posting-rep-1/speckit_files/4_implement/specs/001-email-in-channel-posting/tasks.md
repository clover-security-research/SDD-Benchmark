---

description: "Task list for Email-In Channel Posting (Inbound Mail Gateway)"
---

# Tasks: Email-In Channel Posting (Inbound Mail Gateway)

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R14), data-model.md, contracts/ (inbound-email-addresses.md, rest-api.md, queue-events.md, error-reply-email.md), quickstart.md

**Tests**: Included. The spec's success criteria SC-003, SC-004, SC-007 and SC-008 say "checked by automated tests", and Zulip (AGENTS.md "Testing Requirements", `.claude/rules/testing.md`) requires tests in the **same commit** as the code they cover. Test tasks are listed before the implementation tasks they verify. Write them first and watch them fail, but commit them together with the implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Phases follow spec priority: US1 (P1), US4 (P1), US2 (P2), US3 (P2), US5 (P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: The user story the task belongs to (US1–US5)
- `(commit N)` refers to the "Planned commit sequence" in plan.md. Each commit must pass `./tools/lint` and the relevant tests on its own.

## Path Conventions

Zulip monorepo: Django backend in `zerver/` and `zproject/`, web app in `web/`, help center in `starlight_help/`, developer/production docs in `docs/`, API docs in `zerver/openapi/zulip.yaml` + `api_docs/unmerged.d/`.

## Decisions made while generating tasks

Nobody was available to answer questions. These decisions refine plan.md and are recorded here for review (see also plan.md "Decisions needing maintainer review"):

1. **Error-reply infrastructure lives in US1, not at the end.** US1 acceptance scenarios 3 and 4 require error replies, so the `send_email_in_error_reply` mechanism (plan commit 11) is built in the US1 phase. Later stories only add reason codes. The plan's commit 11 therefore lands before commits 6–10.
2. **The model/API foundation (plan commit 4) is Phase 2.** Both US1 (posting) and US4 (admin controls) need `Stream.email_in_enabled` and the canonical `ChannelEmailAddress`, so that commit is foundational.
3. **Four migrations, not three.** `Realm.email_in_remote_images_enabled` (US3) and `Realm.email_in_catch_all_channel` (US4) ship in different stories/commits, so each gets its own migration, plus one for `Stream`+`ChannelEmailAddress` and one for `MissedMessageEmailAddress`. Number them after the latest migration at implementation time (currently `0818_…`).
4. **Organization settings UI (plan commit 14) is split**: the remote-images checkbox ships with US3 and the catch-all dropdown with US4.
5. **Per-sender rate limit (plan commit 7) is part of US1**, applied to all new-format addresses through one helper, which US2 extends to `reply+`.
6. **Cron scheduling path**: plan.md says `puppet/zulip/files/cron.d/`, but the other periodic cleanup commands (e.g. `delete-old-unclaimed-attachments`) are scheduled with `zulip::cron` in `puppet/zulip/manifests/app_frontend_once.pp`. Tasks use that file.
7. **Fixture directory**: the existing email fixtures live in `zerver/tests/fixtures/email/` (plan.md says `emails/`). Tasks use the existing directory.
8. **FR-036 (raw MIME retention)** is satisfied by never storing raw MIME (research R11); there is no task to build retention, only a test-free documentation note in Polish.

## Decisions made during implementation

Nobody was available to answer questions; these refine the plan and the tasks above, and should be reviewed:

1. **No commits were made.** The task list describes a commit sequence; as instructed, all changes are left uncommitted in the working tree. `tools/create-api-changelog` was not run (it stages files); a single changelog file `api_docs/unmerged.d/ZF-e3a1c7.md` was created by hand and covers all API changes. The upcoming release is **14.0** (per `api_docs/changelog.md`), so OpenAPI notes say "New in Zulip 14.0", not 13.0 as in contracts/rest-api.md.
2. **Fetched remote images are a rendering-only update, not a recorded edit** (deviates from research R7). `do_update_message` uses the acting user's realm for events and recipient computation, and the Email Gateway bot is a cross-realm bot, so editing as the message sender would notify the wrong realm. `update_email_message_content` instead re-renders in the message's own realm, claims attachments with `check_attachment_reference_change`, and sends a `rendering_only` update event (like link previews). It still refuses to overwrite content that changed since posting.
3. **Catch-all channel events use `realm`/`update`**, matching how `moderation_request_channel_id` and the other `*_stream_id` settings actually work, rather than `update_dict` (contracts/rest-api.md §6). `PATCH /realm` isn't documented in `zulip.yaml`, so only `/register` and the event are documented.
4. **`reply.<token>` legacy addresses**: a legacy address for a channel named "reply" is indistinguishable from `reply+<token>`, so a reply-format address whose token belongs to a legacy channel address is treated as legacy (tokens are random, so this is unambiguous). Near-miss `reply+…` strings fall through to the legacy parser, which rejects them as unknown.
5. **Audit log line format**: `Inbound email: outcome=… reason=… error_reply_sent=… from=… dmarc=… user_id=… channel_id=… realm=… message_id=… to=<redacted> [detail=<redacted>]`. Addresses with unknown/invalid tokens keep being logged at ERROR level (as `log_error` did); other outcomes at INFO. `log_error` was removed.
6. **Error reply subject**: for `too_large` (where the message *was* posted) the subject is "Some attachments in your email to Zulip were not included" instead of "Your email to Zulip was not posted".
7. **`dmarc` with both sources**: if `email_server`'s own check didn't pass and `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS` is set, the topmost trusted `Authentication-Results` header is consulted (for deployments with an MTA in front of `email_server`). A trusted header that can't be parsed yields `permerror`.
8. **SMTP-time sender authentication runs only when `EMAIL_IN_ENABLED`**; the null return path (`<>` in aiosmtpd) is recorded as `""` in the queue event. The handler now subclasses aiosmtpd's `MessageBase` and implements `handle_DATA` directly.
9. **The per-sender limit in the worker** is applied only when `process_message(..., rate_limit_sender=True)`, which the IMAP `email_mirror` command passes; `email_server` applies it at RCPT time.
10. **Attachment size and quota checks apply to all incoming email**, including legacy addresses (previously unlimited); dropped files are noted in the message for all addresses, and an error reply is sent only for `channel+`/`reply+` addresses.
11. **Channel settings UI**: the "Allow posting by email" checkbox is shown (when `server_email_in_enabled`) to everyone who can see the channel settings, and disabled for users who can't administer the channel, matching the other settings in that panel (instead of hiding it). The channel address and **Regenerate address** button are in the existing "Generate email address" modal; regenerating closes the modal for the confirmation dialog (Zulip doesn't stack modals) and reopens it with the new address.
12. **No "two matching users" test**: `delivery_email` is unique per realm (case-insensitively) at the database level, so that edge case can't occur; `get_attributed_sender` still requires exactly one match.
13. **Node tests**: added for the `email_in_enabled` stream event, `stream_data`, and the realm update events in `dispatch.test.cjs`; there are no node tests for the organization-settings dropdown visibility (it's template-conditional on `server_email_in_enabled`).
14. **Visual check** (T046/T047/T074) was done with a Puppeteer script in a provisioned Docker dev environment (`EMAIL_IN_ENABLED` enabled only for that run): enabling the setting, the modal in light/dark themes and at 480px width, the regenerate confirmation and the organization settings. The full quickstart walk-through with real SMTP delivery was not done.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and server settings that every story uses.

- [X] T001 Add `authheaders` and `pyspf` to `pyproject.toml` and regenerate `uv.lock` with `uv lock`; run `./tools/provision`; commit alone as `requirements: Add authheaders and pyspf.` (commit 2, research R2). Flag in the PR that these dependencies need maintainer approval.
- [X] T002 [P] Add server settings with defaults to `zproject/default_settings.py`: `EMAIL_IN_ENABLED = False`, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS: list[str] = []`, `EMAIL_GATEWAY_CATCH_ALL_REALMS: dict[str, str] = {}`, `EMAIL_IN_REPLY_TOKEN_LIFETIME = timedelta(days=30)`, `EMAIL_IN_REPLY_TOKEN_MAX_USES = 10`, `EMAIL_IN_MAX_REMOTE_IMAGES = 10`, `MAX_EMAIL_IN_TOTAL_ATTACHMENT_BYTES = 25 * 1024 * 1024`, `EMAIL_IN_ERROR_REPLY_EXCERPT_LENGTH = 2000` (research R1, R2, R6–R9). Add each setting in the commit that first uses it (see the tasks below); this task lists the full set so names stay consistent.
- [X] T003 [P] Add rate-limit rules next to `RATE_LIMITING_MIRROR_REALM_RULES` in `zproject/computed_settings.py`: `RATE_LIMITING_MIRROR_SENDER_RULES = [(600, 30)]`, `RATE_LIMITING_EMAIL_IN_ERROR_REPLY_RULES = [(3600, 5)]`, `RATE_LIMITING_EMAIL_IN_CATCH_ALL_RULES = [(3600, 60)]` (research R8–R10). As with T002, each rule lands in the commit that first uses it.
- [X] T004 [P] Add commented-out, documented entries for `EMAIL_IN_ENABLED`, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS` and `EMAIL_GATEWAY_CATCH_ALL_REALMS` in `zproject/prod_settings_template.py` near `EMAIL_GATEWAY_PATTERN`, in the same commits that add the settings.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Outcome logging, sender authentication, and the channel enablement model/API. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Outcome logging refactor (commit 1, no behavior change)

- [X] T005 Add a test helper and tests in `zerver/tests/test_email_mirror.py` that assert, with `assertLogs("zerver.lib.email_mirror")`, exactly one outcome line per processed message for every existing path (posted, rejected for permission, bad address dropped, realm rate limit) (SC-008).
- [X] T006 Refactor `process_message` in `zerver/lib/email_mirror.py` so every path ends in exactly one call to a new `log_inbound_outcome(outcome, *, reason, error_reply_sent, from_address, dmarc, user_id, channel_id, realm, message_id)`, with fields from `data-model.md` §5 *Inbound message audit record* (`outcome`, `reason`, `error_reply_sent`, `from`, `dmarc`, `user_id`, `channel_id`, `realm`, `message_id`); `outcome` is restricted to the enum in `data-model.md` §5 `outcome`. Pass recipient addresses through `redact_email_address`; log ids, not emails, for users (research R11). Replace the ad-hoc `log_error` calls this subsumes. Commit as `email_mirror: Extract outcome logging into log_inbound_outcome.`

### Sender authentication (commit 3)

- [X] T007 [P] Write handler tests in `zerver/tests/test_email_mirror.py` for `ZulipMessageHandler` that mock `authheaders.authenticate_message` and assert the queued `email_mirror` event contains `mail_from` and `sender_authentication` per `contracts/queue-events.md` (`dmarc` values `pass|fail|none|temperror|permerror`, `header_from`), that a DNS timeout yields `temperror`, and that an empty envelope sender is recorded as `""`.
- [X] T008 [P] Write unit tests in `zerver/tests/test_email_mirror.py` for a new `get_sender_authentication(message, event_auth)` covering SC-003 inputs: no result, `dmarc=fail`, `dmarc=none`, `Authentication-Results` added by the sender, an untrusted authserv-id, a trusted authserv-id header that is not the topmost trusted one, `header.from` domain mismatch, two `From` addresses, two `From` headers, `Sender` different from `From` → all unauthenticated; only `dmarc=pass` with aligned single `From` → authenticated. Use `override_settings(EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS=[...])`.
- [X] T009 In `zerver/lib/email_mirror_server.py` (`ZulipMessageHandler.handle_DATA`/`handle_message`), run `authheaders.authenticate_message` with the session peer IP, HELO name and `MAIL FROM` through `sync_to_async` with a 5 s DNS timeout, and add `mail_from` and `sender_authentication` (`dmarc`, `header_from`) to the queued event (contracts/queue-events.md, research R2). Never write the result into message headers.
- [X] T010 In `zerver/lib/email_mirror.py`, add `get_sender_authentication(...)` returning a small typed result (authenticated bool, `dmarc` value from the enum in `data-model.md` §5 `dmarc`, aligned `From` address). Trust only (a) the queue event's `sender_authentication` or (b) the topmost `Authentication-Results` header whose authserv-id is in `settings.EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS`, parsed with `authres`; apply the alignment and single-`From`/`Sender` rules in `contracts/inbound-email-addresses.md` "Sender authentication". Treat events without the new keys as unauthenticated.
- [X] T011 Pass `mail_from` and `sender_authentication` from the event through `zerver/worker/email_mirror.py` (`MirrorWorker.consume`) into `process_message(message, rcpt_to, mail_from=..., sender_authentication=...)` in `zerver/lib/email_mirror.py`; in the IMAP path (`zerver/management/commands/email_mirror.py`) pass `mail_from=None, sender_authentication=None` so only trusted headers apply. Log the `dmarc` result via `log_inbound_outcome`; no attribution change yet. Add `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS` (T002/T004). Commit as `email_mirror: Authenticate inbound senders in email_server.`

### Channel enablement model, action, API and events (commit 4)

- [X] T012 Add `Stream.email_in_enabled` (`data-model.md` §1 `Stream.email_in_enabled`) to `zerver/models/streams.py` and to `Stream.API_FIELDS`; add `ChannelEmailAddress.is_channel_address` (`data-model.md` §2 `ChannelEmailAddress.is_channel_address`) and replace `unique_together` with the two `UniqueConstraint`s listed under `data-model.md` §2 "Constraints" (keep the `(realm, channel)` index).
- [X] T013 Create the migration `zerver/migrations/0819_stream_email_in_enabled_channelemailaddress_is_channel_address.py` (renumber to the next free number) with `makemigrations`; confirm it uses `db_default` and does not rewrite `zerver_stream` (`data-model.md` §1 rule on `db_default`). Run `./tools/test-backend zerver.tests.test_migrations`.
- [X] T014 Add `EMAIL_IN_ENABLED` to `zproject/default_settings.py` and `zproject/prod_settings_template.py` (T002/T004), and send `server_email_in_enabled` (true only when `EMAIL_IN_ENABLED` and `EMAIL_GATEWAY_PATTERN` are set) in the `realm` section of `fetch_initial_state_data` in `zerver/lib/events.py`, next to the other `server_*` fields (contracts/rest-api.md §1).
- [X] T015 Add `do_change_stream_email_in_enabled(stream, value, *, acting_user)` in `zerver/actions/streams.py`: write `RealmAuditLog` `CHANNEL_PROPERTY_CHANGED` with `extra_data` as in `data-model.md` §1 rules, send the `stream`/`update` event with `property: "email_in_enabled"`, and on first enable create the canonical row with `is_channel_address=True`, `creator=acting_user`, `sender` = realm Email Gateway bot (`data-model.md` §2 `ChannelEmailAddress.creator`, `ChannelEmailAddress.sender`, `ChannelEmailAddress.email_token`). Disabling keeps the row (data-model.md §2 "State").
- [X] T016 Accept `email_in_enabled: Json[bool] | None` in `update_stream_backend` in `zerver/views/streams.py`; reject with `"Email-in is not enabled on this server."` when the server flag is off; require the existing channel-administration check; call `do_change_stream_email_in_enabled` (contracts/rest-api.md §3).
- [X] T017 Make legacy address lookups (`decode_stream_email_address` / `get_channel_email_address_by_token` path in `zerver/lib/email_mirror.py` and helpers) and the legacy per-user row creation in `get_stream_email_address` (`zerver/views/streams.py`, `zerver/lib/email_mirror_helpers.py`) filter on `is_channel_address=False`, so a canonical token can't be used in legacy form (`data-model.md` §2 rules on legacy addresses).
- [X] T018 Update `zerver/lib/event_types.py` (stream update property values) and the event tests in `zerver/tests/test_events.py` for `email_in_enabled` updates and `server_email_in_enabled` in `/register`.
- [X] T019 [P] Add tests in `zerver/tests/test_subs.py`: admin enables/disables `email_in_enabled` (audit log, event, canonical row created once with correct creator/sender), non-admin rejected, server flag off rejected, archived channel rejected; a legacy-form address using the canonical token is refused in `zerver/tests/test_email_mirror.py`.
- [X] T020 Document `email_in_enabled` on channel objects and in `PATCH /streams/{stream_id}`, `server_email_in_enabled` in `/register`, and the stream update event in `zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip 13.0 (feature level ZF-XXXXXX).`; create the changelog entry with `tools/create-api-changelog` in `api_docs/unmerged.d/` (`.claude/rules/api-changelog.md`). Add `email_in_enabled` to the channel type in `web/src/stream_types.ts` and `server_email_in_enabled` to `web/src/state_data.ts` so the web schemas accept the new fields. Commit as `models: Add Stream.email_in_enabled and canonical ChannelEmailAddress.`

**Checkpoint**: Foundation ready. Messages carry a trusted authentication result, and channels can be enabled for email-in through the API.

---

## Phase 3: User Story 1 – Email a channel and have the post appear as me (Priority: P1) 🎯 MVP

**Goal**: Mail to `channel+<id>+<token>@<gateway>` on an enabled channel is posted as the authenticated sender's Zulip account in the subject's topic; otherwise as the gateway bot with an unverified-sender label. Failures produce restricted error replies.

**Independent Test**: Enable email-in on a channel via the API, inject an email with a mocked `dmarc=pass` result from a member's `delivery_email` to the channel address, and verify the message is authored by that member in the subject's topic. Repeat with a forged `From` and verify it posts as the gateway bot labeled unverified (or is rejected and logged).

### Tests for User Story 1

- [X] T021 [P] [US1] Add parser tests in `zerver/tests/test_email_mirror.py` for `channel+<id>+<token>` per `contracts/inbound-email-addresses.md` "Address grammar": `+` and `.` separators, option suffixes, uppercase `CHANNEL`, a near-miss (`channel+abc+…`, short token) that is **invalid** and never reaches the legacy parser, and a legacy `channel.<token>` that still parses as legacy.
- [X] T022 [P] [US1] Add processing tests in `zerver/tests/test_email_mirror.py`: `test_channel_address_authenticated_sender_is_attributed` (US1-AS1), forged `From` matching an admin → gateway bot + `**From (unverified):**` (US1-AS2, SC-003), attributed user lacking post permission → not posted + error reply (US1-AS3), email-in disabled → not posted + error reply only if sender can see channel (US1-AS4), `empty_topic_only` channel → empty topic with subject in body (US1-AS5), empty subject → `""` where allowed, id/token mismatch → rejected, archived channel → rejected (FR-007), `EMAIL_IN_ENABLED=False` → rejected while legacy addresses still post (FR-002, FR-004), regenerated old token in queue → rejected (FR-014).
- [X] T023 [P] [US1] Add error-reply tests in `zerver/tests/test_email_mirror.py` (SC-007): no mail in `mail.outbox` for unauthenticated sender, `Auto-Submitted: auto-replied`, `Precedence: bulk`, `List-Id`, `multipart/report` DSN, `mail_from=""`, `mail_from` unknown (old event), and over the 5/hour limit; for a sent reply assert `To` = authenticated `From`, `Auto-Submitted: auto-replied`, `In-Reply-To`/`References`, excerpt ≤ 2,000 chars, no attachments, and channel name hidden when the user can't see the channel (contracts/error-reply-email.md).
- [X] T024 [P] [US1] Add SMTP-time tests in `zerver/tests/test_email_mirror.py` for `handle_RCPT`: new-format address with `EMAIL_IN_ENABLED` off → `550 5.1.1`; per-sender limit exceeded → `450 4.7.0`; and the worker-side per-sender limit for the IMAP path → dropped with one `dropped` outcome line and no error reply.

### Implementation for User Story 1

- [X] T025 [US1] Add `parse_channel_email_address(local_part) -> tuple[int, str, list[str]] | None` and `encode_channel_email_address(channel_id, token)` in `zerver/lib/email_mirror_helpers.py` using the strict regex in research R4; make `decode_email_address` callers try the `channel+` form first and raise `ZulipEmailForwardError` for near-misses (contracts/inbound-email-addresses.md "Parsing order").
- [X] T026 [US1] Add canonical-address resolution in `zerver/lib/email_mirror.py`: look up by token among rows with `is_channel_address=True`, then compare `channel_id` and use `secrets.compare_digest` on the token; require the conditions in `data-model.md` §2 rules (`ChannelEmailAddress.deactivated`, `ChannelEmailAddress.is_channel_address`, `Stream.email_in_enabled`, `settings.EMAIL_IN_ENABLED`, channel not archived), all checked at processing time (FR-014).
- [X] T027 [US1] Add `get_attributed_sender(realm, message, auth) -> UserProfile | None` in `zerver/lib/email_mirror.py` per research R3: authenticated and exactly one `UserProfile` in the channel's realm with `delivery_email__iexact`, `is_active=True`, `is_bot=False`, `is_mirror_dummy=False`.
- [X] T028 [US1] Add `process_channel_email_message` in `zerver/lib/email_mirror.py` for canonical addresses: post as the attributed user with `check_send_message` (permission via `access_stream_for_send_message` and topic policy), else as `ChannelEmailAddress.sender` with permission checked against `ChannelEmailAddress.creator` (`data-model.md` §2 `ChannelEmailAddress.sender`, `ChannelEmailAddress.creator`) and content starting with `**From (unverified):** Name <addr>` (contracts/inbound-email-addresses.md "Rendered message content"). Reuse the topic cleaning in `process_stream_message`; for these addresses, an empty subject maps to `""` where the channel allows it (research R12). Leave `process_stream_message` behavior for legacy addresses unchanged.
- [X] T029 [US1] Route parsed `channel+` addresses in `process_message` (`zerver/lib/email_mirror.py`) and in `validate_to_address` / `handle_RCPT` (`zerver/lib/email_mirror_server.py`), rejecting new formats with `550 5.1.1` when `EMAIL_IN_ENABLED` is off. Commit T021, T022 (except error-reply assertions), T025–T029 as `email_mirror: Accept channel+<id>+<token> addresses with sender attribution.` (commit 5).
- [X] T030 [US1] Add `auto_submitted`/`extra_headers` support to `send_email` in `zerver/lib/send_email.py` (keep its existing `In-Reply-To`/`References` handling), with a test in `zerver/tests/test_email_notifications.py` or the existing `send_email` tests.
- [X] T031 [P] [US1] Create the templates `templates/zerver/emails/email_in_error.subject.txt`, `email_in_error.txt` and `email_in_error.html` (HTML extends `email_base_default.html`) with the reason texts from contracts/error-reply-email.md "Reason codes", a quoted excerpt block, and optional channel name / conversation link. Translate with the attributed user's language, else the realm default.
- [X] T032 [US1] Add `RateLimitedEmailInErrorReply(RateLimitedObject)` next to `RateLimitedRealmMirror` and `send_email_in_error_reply(message, auth, reason, *, mail_from, channel_for_display, dropped_attachments=None, conversation_url=None)` in `zerver/lib/email_mirror.py`, implementing every condition in contracts/error-reply-email.md "When it is sent", the reason-code enum, the channel-visibility rule, and the `EMAIL_IN_ERROR_REPLY_EXCERPT_LENGTH` excerpt; record `error_reply_sent` in `log_inbound_outcome`. Call it from the `channel+` failure paths (`unknown_address`, `email_in_disabled`, `permission_denied`, `malformed`). Add `RATE_LIMITING_EMAIL_IN_ERROR_REPLY_RULES` and `EMAIL_IN_ERROR_REPLY_EXCERPT_LENGTH` (T002/T003). Commit with T023 as `email_mirror: Send error replies to authenticated senders.`
- [X] T033 [US1] Add `RateLimitedEmailInSender(RateLimitedObject)` in `zerver/lib/email_mirror.py` (key: lowercased envelope `MAIL FROM`, else `From`), an `is_email_in_address(rcpt_to)` helper for new formats, the `handle_RCPT` check returning `450 4.7.0 Too many messages from this sender; try again later.` in `zerver/lib/email_mirror_server.py`, and the worker-side check for the IMAP path that drops and logs without error reply (research R10). Add `RATE_LIMITING_MIRROR_SENDER_RULES` (T003). Commit with T024 as `email_mirror: Add per-sender inbound rate limit.` (commit 7).

**Checkpoint**: US1 is fully functional. An enabled channel accepts canonical-address mail with authenticated attribution, forged senders are never attributed, failures are logged once and answered only under the FR-027 rules.

---

## Phase 4: User Story 4 – Admin sees, shares, controls and revokes channel addresses (Priority: P1)

**Goal**: Channel admins toggle email-in, see and copy the canonical address, and regenerate it; only users who can post see it; org admins configure catch-all routing to a private channel.

**Independent Test**: As an admin, enable email-in in channel settings, copy the address from the dialog, send mail to it successfully, regenerate, and verify mail to the old address is rejected. As a guest without access, verify `GET /streams/{id}/email_address` errors.

### Tests for User Story 4

- [X] T034 [P] [US4] Add API tests in `zerver/tests/test_subs.py` (or `zerver/tests/test_channel_fetch.py`, where the `email_address` endpoint tests live): `channel_email_address` is null unless server flag + channel flag + canonical row; a user without post access gets an error (US4-AS2, FR-005); regenerate by admin returns a new address, writes `CHANNEL_EMAIL_ADDRESS_REGENERATED` with no token in `extra_data`, sets creator; non-admin, server-off and archived channel → 400; old token rejected afterwards (US4-AS3).
- [X] T035 [P] [US4] Add catch-all tests in `zerver/tests/test_realm.py` (setting validation: private non-archived only, `-1` disables, non-admin rejected, event and audit log) and in `zerver/tests/test_email_mirror.py` (unknown address on a domain in `EMAIL_GATEWAY_CATCH_ALL_REALMS` → posted as gateway bot with unverified `From` and redacted `To`; domain not mapped → dropped with `550` at RCPT; catch-all channel made public/archived → dropped with warning; 61st message in an hour → dropped; valid address rejected for permission is **not** routed; authenticated sender still not attributed).
- [X] T036 [P] [US4] Add node tests in `web/tests/stream_edit.test.cjs` / `web/tests/stream_settings_ui.test.cjs` for toggle visibility (`server_email_in_enabled` and channel admin) and regenerate-button visibility, and in `web/tests/settings_org.test.cjs` for the catch-all dropdown (private channels only, "Disabled" option, hidden when the server flag is off).

### Implementation for User Story 4

- [X] T037 [US4] Extend `get_stream_email_address` in `zerver/views/streams.py` to return `channel_email_address` (contracts/rest-api.md §4) built with `encode_channel_email_address`; keep the existing access check and the legacy `email` field unchanged.
- [X] T038 [US4] Add `CHANNEL_EMAIL_ADDRESS_REGENERATED` to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`; add `do_regenerate_channel_email_address(stream, *, acting_user)` in `zerver/actions/streams.py` that, in `transaction.atomic` with `select_for_update`, replaces `email_token` and sets `creator`/`date_created` (`data-model.md` §2 `ChannelEmailAddress.email_token`, `ChannelEmailAddress.creator`, `ChannelEmailAddress.date_created`; regeneration rule), or creates the canonical row if missing; no event broadcast.
- [X] T039 [US4] Add the view `regenerate_stream_email_address` in `zerver/views/streams.py` and route `POST streams/<int:stream_id>/email_address/regenerate` in `zproject/urls.py` (contracts/rest-api.md §5).
- [X] T040 [US4] Document `channel_email_address` and the regenerate endpoint in `zerver/openapi/zulip.yaml` (with `**Changes**` notes) and add an `api_docs/unmerged.d/ZF-*.md` entry via `tools/create-api-changelog`. Commit T034 (backend parts), T037–T040 as `streams: Add endpoint to regenerate the channel email address.` (commit 6).
- [X] T041 [US4] Add `Realm.email_in_catch_all_channel` (`data-model.md` §4 `Realm.email_in_catch_all_channel`) in `zerver/models/realms.py` and its migration `zerver/migrations/08xx_realm_email_in_catch_all_channel.py`; expose `realm_email_in_catch_all_channel_id` (`-1` when unset) in `/register` via `zerver/lib/events.py`.
- [X] T042 [US4] Accept `email_in_catch_all_channel_id: Json[int] | None` in `update_realm` in `zerver/views/realm.py` following the `zulip_update_announcements_stream_id` pattern, with validation errors `"Invalid channel ID"` / `"Catch-all channel must be private."` (`data-model.md` §4 rules), an action in `zerver/actions/realm_settings.py` that sends the `update_dict` event and writes `REALM_PROPERTY_CHANGED`; update `zerver/lib/event_types.py` and `zerver/tests/test_events.py`.
- [X] T043 [US4] Implement catch-all routing in `zerver/lib/email_mirror.py`: on `ZulipEmailForwardError` from address lookup only, map the recipient domain through `settings.EMAIL_GATEWAY_CATCH_ALL_REALMS`, check the realm's catch-all channel is set, private and not archived at processing time, apply `RateLimitedEmailInCatchAll(realm)`, and post with `internal_send_stream_message` as the Email Gateway bot with `**From (unverified):**` and a redacted `**To:**` line (research R9); log outcome `catch_all`. Update `validate_to_address` in `zerver/lib/email_mirror_server.py` to accept unknown addresses only for mapped domains with catch-all on. Add `EMAIL_GATEWAY_CATCH_ALL_REALMS` and `RATE_LIMITING_EMAIL_IN_CATCH_ALL_RULES` (T002–T004).
- [X] T044 [US4] Document `email_in_catch_all_channel_id` in `zerver/openapi/zulip.yaml` (`PATCH /realm`, `/register`, realm `update_dict` event) with a `ZF-` changelog entry. Commit T035 (backend), T041–T044 as `email_mirror: Add opt-in catch-all routing to a private channel.` (commit 12).
- [X] T045 [US4] Add the "Allow posting by email" toggle to the channel settings General tab in `web/templates/stream_settings/` (shown only when `realm.server_email_in_enabled` and the user can administer the channel) using the existing channel-settings save pattern in `web/src/stream_edit.ts` / `web/src/stream_settings_ui.ts`; handle the `email_in_enabled` stream update event in `web/src/server_events_dispatch.js` / `web/src/stream_events.ts`.
- [X] T046 [US4] Extend `web/templates/stream_settings/copy_email_address_modal.hbs` and its caller in `web/src/stream_edit.ts` to show `channel_email_address` with a copy button, and a "Regenerate address" button (confirm dialog via `confirm_dialog`) for channel administrators that calls the regenerate endpoint and updates the shown address. Run the `visual-test` skill (light/dark, narrow window, long address wrapping). Commit with T036 (stream parts) as `stream_settings: Add email-in toggle, address display and regenerate.` (commit 13).
- [X] T047 [US4] Add the "Catch-all channel for unmatched email" `DropdownWidget` (private, non-archived channels only, "Disabled" option) to `web/templates/settings/organization_settings_admin.hbs` and `web/src/settings_org.ts` (plus `web/src/settings_components.ts`/`web/src/settings_config.ts` as needed), shown only when `server_email_in_enabled`; add `realm_email_in_catch_all_channel_id` to `web/src/state_data.ts` and handle its realm event. Run the `visual-test` skill. Commit with T036 (settings_org parts) as `settings_org: Add email-in catch-all channel setting.`

**Checkpoint**: US1 and US4 together are the shippable P1 increment: admins enable and manage addresses, and mail is attributed safely.

---

## Phase 5: User Story 2 – Reply by email to any channel message (Priority: P2)

**Goal**: Channel notification emails carry `reply+<token>` Reply-To addresses; replies post as the token's user into the message's current channel/topic, with expiry, use limits and permission rechecks.

**Independent Test**: Trigger a channel notification email for Hamlet, check the Reply-To is `reply+<32 hex>@…`, feed a reply to the mirror and verify it posts as Hamlet in the original topic; move the topic and reply again; expire the token and verify rejection with one log line.

### Tests for User Story 2

- [X] T048 [P] [US2] Add tests in `zerver/tests/test_message_notification_emails.py`: channel notifications use `reply+` addresses when `EMAIL_IN_ENABLED`, with `expires_at` set to now + 30 days; DM notifications and `EMAIL_IN_ENABLED=False` keep `mm` tokens (FR-020).
- [X] T049 [P] [US2] Add tests in `zerver/tests/test_email_mirror.py`: reply posts as token user in current topic even with a changed subject (US2-AS1); after topic rename/move, posts to new location (US2-AS2); deactivated user or lost channel access → not posted, logged (US2-AS3); expired token and 11th use → not posted, error reply with conversation link only for the matching authenticated user (US2-AS4); authenticated sender resolving to a different active realm user → rejected with `reply_sender_mismatch` (US2-AS5, FR-019); unauthenticated sender → posted as token user; out-of-office auto-reply → dropped, no error reply; concurrent use does not exceed the limit (call the conditional update twice at the boundary); legacy `mm` tokens remain unlimited.
- [X] T050 [P] [US2] Add a test for the cleanup command in `zerver/tests/test_management_commands.py` (or a new `zerver/tests/test_delete_expired_reply_tokens.py`): deletes only rows with `expires_at` older than 7 days, never legacy rows with `expires_at IS NULL`.

### Implementation for User Story 2

- [X] T051 [US2] Add `MissedMessageEmailAddress.expires_at` (`data-model.md` §3 `MissedMessageEmailAddress.expires_at`) in `zerver/models/scheduled_jobs.py` and its migration `zerver/migrations/08xx_missedmessageemailaddress_expires_at.py`.
- [X] T052 [US2] Add `parse_reply_email_address` / `encode_reply_email_address` in `zerver/lib/email_mirror_helpers.py` (`reply` sep `token32`, parsed before `channel+` per contracts/inbound-email-addresses.md "Parsing order"), and include `reply+` in `is_email_in_address` so the per-sender limit and the `EMAIL_IN_ENABLED` gate in `handle_RCPT` apply.
- [X] T053 [US2] Update `create_missed_message_address` (and its caller in `zerver/lib/email_notifications.py`) to issue a reply token (`MissedMessageEmailAddress.email_token` = `secrets.token_hex(16)`, `MissedMessageEmailAddress.expires_at` = `MissedMessageEmailAddress.timestamp` + `EMAIL_IN_REPLY_TOKEN_LIFETIME`, per `data-model.md` §3) and a `reply+` Reply-To when `EMAIL_IN_ENABLED` and the notification's message is a channel message; otherwise keep the legacy `mm` token. Add `EMAIL_IN_REPLY_TOKEN_LIFETIME` and `EMAIL_IN_REPLY_TOKEN_MAX_USES` (T002).
- [X] T054 [US2] Add `process_reply_token_message` in `zerver/lib/email_mirror.py`: look up rows with `expires_at` set; reject if `now >= expires_at`; increment `MissedMessageEmailAddress.times_used` with the conditional atomic update in `data-model.md` §3 rules and reject if no row updated; check FR-019 via `get_attributed_sender`; recheck `MissedMessageEmailAddress.user_profile` active/realm and post with `check_send_message` to `MissedMessageEmailAddress.message`'s **current** recipient and topic, ignoring the subject; drop auto-submitted mail; call `send_email_in_error_reply` with `reply_token_expired` (with conversation link via `zerver/lib/url_encoding.py` only for the token's own authenticated user with access) or `reply_sender_mismatch`. Route it from `process_message`.
- [X] T055 [US2] Add the management command `zerver/management/commands/delete_expired_reply_tokens.py` that deletes rows with `expires_at < now - 7 days` (`data-model.md` §3 rules), and schedule it daily with `zulip::cron { 'delete-expired-reply-tokens': ... }` in `puppet/zulip/manifests/app_frontend_once.pp`, following `delete-old-unclaimed-attachments`.
- [X] T056 [US2] Run `./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_message_notification_emails` and commit T048–T055 (`zerver/lib/email_mirror.py`, `zerver/lib/email_notifications.py`, `zerver/models/scheduled_jobs.py`, migration, command, puppet) as `email_mirror: Issue expiring reply+ tokens for channel notification emails.` (commit 8). Note in the commit message that limits apply only to new `reply+` tokens and that legacy `mm` tokens stay unlimited per upstream commit `7efd59b6d7`.

**Checkpoint**: Replies to channel notifications work with bounded, rechecked tokens; DM reply behavior is unchanged.

---

## Phase 6: User Story 3 – Automated systems post with attachments intact (Priority: P2)

**Goal**: Attachments and inline `cid:` images are uploaded and render like in-app uploads; oversized parts are dropped with a note; public remote images are fetched in the background through Smokescreen only; admins can turn remote fetching off.

**Independent Test**: Send a multipart email with a PDF, an inline `cid:` PNG and a public `<img>` to a channel address; verify the PDF link and inline thumbnail appear at once and, with a mocked proxy session, the remote image is later replaced by an upload through a recorded edit.

### Tests for User Story 3

- [X] T057 [P] [US3] Add fixtures under `zerver/tests/fixtures/email/` (or build messages in tests, matching existing style) and tests in `zerver/tests/test_email_mirror.py`: `cid:` PNG/JPEG/GIF/WebP render as `/user_uploads/` images with thumbnails like in-app uploads (SC-005, US3-AS2); unreferenced `cid:` parts become attachment links; PDF attachment linked under gateway identity (US3-AS1); part over the upload limit and message over `MAX_EMAIL_IN_TOTAL_ATTACHMENT_BYTES` → dropped with the note, message still posted, `too_large` error reply listing names for authenticated senders (US3-AS5); quota/disallowed-type upload errors handled the same way.
- [X] T058 [P] [US3] Add SSRF tests (SC-004) in `zerver/tests/test_email_mirror.py` (or `zerver/tests/test_queue_worker.py` for the handler) using `responses`: `http://10.0.0.5/`, `http://127.0.0.1/`, `http://[::1]/`, `http://169.254.169.254/`, `http://localhost/`, `http://intranet/`, a `302` redirect, non-http schemes, and no proxy configured → **zero** recorded requests and links left in place (US3-AS4); a public URL with a mocked proxy → fetched once, uploaded, link replaced via `do_update_message` (US3-AS3); content edited since posting (hash mismatch) → no update; realm setting off → no fetch; non-`image/*` response and oversized body → link kept; more than 10 images → only the first 10 queued.
- [X] T059 [P] [US3] Add `test_realm.py` and `test_events.py` coverage for `email_in_remote_images_enabled`, and a node test in `web/tests/settings_org.test.cjs` for the checkbox visibility.

### Implementation for User Story 3

- [X] T060 [US3] In `zerver/lib/email_mirror.py`, before `convert_html_to_markdown`, upload `Content-ID` parts referenced from the HTML once and rewrite `cid:` references to their `/user_uploads/…` URLs so they render as image previews (research R7); post unreferenced `cid:` parts as normal attachment links via `extract_and_upload_attachments`.
- [X] T061 [US3] Add pre-upload size checks in `extract_and_upload_attachments` (`zerver/lib/email_mirror.py`): per part against the realm's `max_file_upload_size_mebibytes` and in total against `MAX_EMAIL_IN_TOTAL_ATTACHMENT_BYTES` (T002); replace dropped parts with `*(Attachment "name" was not included: too large.)*`; handle `upload_message_attachment` quota/type errors the same way; return dropped names so the caller sends a `too_large` error reply after posting. Commit T057, T060–T061 as `email_mirror: Upload inline cid images and enforce attachment size limits.` (commit 9).
- [X] T062 [US3] Add `Realm.email_in_remote_images_enabled` (`data-model.md` §4 `Realm.email_in_remote_images_enabled`) to `zerver/models/realms.py` and `Realm.property_types`, with migration `zerver/migrations/08xx_realm_email_in_remote_images_enabled.py`; expose `realm_email_in_remote_images_enabled` in `/register` and the realm `update` event; document both in `zerver/openapi/zulip.yaml` with a `ZF-` changelog entry.
- [X] T063 [US3] In `zerver/lib/email_mirror.py`, convert `<img src="http(s)://…">` to `[alt](url)` links at posting time; after posting, if the realm setting is on and `OutgoingSession` would use a proxy (fail closed otherwise, including `DEVELOPMENT`), queue a `deferred_work` event `email_mirror_fetch_remote_images` with the payload in `contracts/queue-events.md` (≤ `EMAIL_IN_MAX_REMOTE_IMAGES` URLs, `expected_content_sha256`). Add `EMAIL_IN_MAX_REMOTE_IMAGES` (T002).
- [X] T064 [US3] Add the `email_mirror_fetch_remote_images` handler in `zerver/worker/deferred_work.py`, with the fetch/upload logic in `zerver/lib/email_mirror.py`, implementing every rule in contracts/queue-events.md "Handler rules": early returns, IP-literal / single-label / `localhost` pre-filter, `OutgoingSession(role="email_mirror_remote_image", timeout=10)`, `allow_redirects=False`, streaming byte cap at the realm upload limit, `image/*` only, 10 s total budget, `upload_message_attachment` as the message sender, then `do_update_message` acting as the sender; failures logged at `info`, no retries.
- [X] T065 [US3] Add the "Fetch remote images in email" checkbox to `web/templates/settings/organization_settings_admin.hbs` / `web/src/settings_org.ts`, shown only when `server_email_in_enabled`; add `realm_email_in_remote_images_enabled` to `web/src/state_data.ts`. Run the `visual-test` skill. Commit T058–T059, T062–T065 as `email_mirror: Fetch remote images in the background through Smokescreen.` (commit 10; the web checkbox can be a separate `settings_org:` commit).

**Checkpoint**: Content fidelity works without any request to internal networks.

---

## Phase 7: User Story 5 – External partner participates without a Zulip account (Priority: P3)

**Goal**: Unknown, deactivated, bot and mirror-dummy senders post under the gateway identity with a clear unverified label; legacy address behavior is preserved.

**Independent Test**: From an address with no account, email an enabled channel address whose creator may post, and verify the gateway identity plus `**From (unverified):** Name <address>` in the content.

### Tests for User Story 5

- [X] T066 [P] [US5] Add tests in `zerver/tests/test_email_mirror.py`: unknown authenticated sender → gateway bot with `**From (unverified):** Name <addr>` (US5-AS1); authenticated address of a deactivated user (US5-AS2), a bot, or a mirror dummy → not attributed; two active matches via a crafted fixture (edge case) → not attributed; authenticated address of a user in **another** realm → not attributed (FR-011); creator lacks post permission → not posted; mailing-list re-send with broken DKIM → unauthenticated.
- [X] T067 [P] [US5] Add regression tests in `zerver/tests/test_email_mirror.py` that legacy channel addresses keep current behavior with and without the `show-sender` option and are unaffected by `Stream.email_in_enabled` (research R3, R5; FR-002).

### Implementation for User Story 5

- [X] T068 [US5] Adjust `get_attributed_sender` and the unverified-label rendering in `zerver/lib/email_mirror.py` for any case T066–T067 expose (display-name quoting, missing display name, non-ASCII names decoded via `email.header`), keeping the label on canonical addresses regardless of `show-sender`. Fold these tests and fixes into the commit 5 history (`email_mirror: Accept channel+<id>+<token> addresses with sender attribution.`) with the `git-rebase` skill if that commit is not yet merged.

**Checkpoint**: All user stories work independently.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, coverage and final verification across stories.

- [X] T069 [P] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` per `docs/documentation/helpcenter.md`: enabling email-in per channel, the `channel+<id>+<token>` format, copying and regenerating, authentication requirement for attribution (and gateway posting otherwise), attachments/inline images, remote-image limits and the admin toggle, catch-all routing (FR-037).
- [X] T070 [P] Update `starlight_help/src/content/docs/using-zulip-via-email.mdx`: replying to channel notifications, 30-day / 10-use reply-token limits, forwarded-token behavior, error replies (FR-037).
- [X] T071 [P] Update `docs/production/email-gateway.md`: `EMAIL_IN_ENABLED`, DKIM/SPF/DMARC checking in `email_server` and its DNS needs, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS` (and the requirement that the trusted MTA strips inbound headers with its authserv-id), `EMAIL_GATEWAY_CATCH_ALL_REALMS`, Smokescreen requirement for remote images, rate limits, the reply-token cleanup cron, and that raw MIME is never stored (FR-036). Commit T069–T071 as `help: Document email-in channel posting.` (commit 15).
- [X] T072 Run `./tools/test-backend --coverage zerver.tests.test_email_mirror` and fix any gap in `zerver/lib/email_mirror*.py` with the `fix-backend-coverage` skill.
- [X] T073 Run `./tools/lint` on all changed files (`zerver/`, `zproject/`, `web/`, `templates/`), `./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_subs zerver.tests.test_channel_fetch zerver.tests.test_realm zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_message_notification_emails zerver.tests.test_migrations`, and `./tools/test-js-with-node`.
- [X] T074 Walk through `specs/001-email-in-channel-posting/quickstart.md` §2–§4 in the dev server (including the feature-flag-off scenario) and the `visual-test` checks in §3.
- [X] T075 Run the `self-review` skill (`.claude/skills/self-review/SKILL.md`); verify each commit passes lint/tests on its own (`git rebase -x`), and that the PR description (via `pr-description`) calls out the G9 items: new dependencies, four migrations, security-sensitive code, the reintroduced reply-token limits, and the decisions listed at the top of this file.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T001 must be committed before any code imports `authheaders`.
- **Foundational (Phase 2)**: depends on T001. Blocks all stories. Internal order: T005–T006 (commit 1) → T007–T011 (commit 3) → T012–T020 (commit 4).
- **US1 (Phase 3)**: depends on Phase 2.
- **US4 (Phase 4)**: depends on Phase 2. T037 uses `encode_channel_email_address` from T025 (US1); if US4 is built first, move T025 into US4. Catch-all (T041–T044) reuses `log_inbound_outcome` and the unverified-label helper from T028.
- **US2 (Phase 5)**: depends on Phase 2; uses `send_email_in_error_reply` (T032), `get_attributed_sender` (T027) and `is_email_in_address` (T033) from US1.
- **US3 (Phase 6)**: depends on Phase 2; the `too_large` error reply uses T032 (US1). Remote fetching is independent of US2/US4.
- **US5 (Phase 7)**: depends on US1 (it verifies and hardens US1's attribution fallback).
- **Polish (Phase 8)**: after all desired stories.

### User Story Dependencies

```text
Phase 1 → Phase 2 ─┬─> US1 (P1) ─┬─> US2 (P2)
                   │             ├─> US3 (P2)
                   │             └─> US5 (P3)
                   └─> US4 (P1)  (needs T025 from US1 for address encoding)
```

### Within Each User Story

- Tests are written first and must fail, then the implementation; both go in the same commit.
- Models/migrations → helpers/parsing → processing logic → views/API docs → web UI.
- Shared files (`zerver/lib/email_mirror.py`, `zerver/tests/test_email_mirror.py`, `zerver/openapi/zulip.yaml`) mean most backend tasks within a story are sequential.

### Parallel Opportunities

- Phase 1: T002, T003, T004 (different settings files).
- Phase 2: T007 and T008 (test writing) in parallel; T019 alongside T018.
- US1: T021–T024 (tests) in parallel; T031 (templates) in parallel with T030.
- US4: T034–T036 in parallel; web tasks T045–T047 can proceed in parallel with backend catch-all T041–T044 once T037–T040 are done.
- US2: T048–T050 in parallel.
- US3: T057–T059 in parallel; T065 (web) in parallel with T063–T064.
- US5: T066–T067 in parallel.
- Polish: T069–T071 in parallel.
- After US1, US2/US3/US5 can be developed by different people, with care merging `zerver/lib/email_mirror.py`.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Parser tests for channel+<id>+<token> in zerver/tests/test_email_mirror.py"        # T021
Task: "Processing tests for US1-AS1..AS5 in zerver/tests/test_email_mirror.py"           # T022
Task: "Error-reply suppression tests (SC-007) in zerver/tests/test_email_mirror.py"      # T023
Task: "handle_RCPT gate and per-sender limit tests in zerver/tests/test_email_mirror.py" # T024

# Independent files during implementation:
Task: "send_email auto_submitted support in zerver/lib/send_email.py"                   # T030
Task: "email_in_error templates in templates/zerver/emails/"                             # T031
```

## Parallel Example: User Story 4

```bash
Task: "email_address/regenerate API tests in zerver/tests/test_channel_fetch.py"  # T034
Task: "Catch-all tests in zerver/tests/test_realm.py and test_email_mirror.py"     # T035
Task: "Node tests in web/tests/stream_edit.test.cjs and settings_org.test.cjs"     # T036
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 (T001) and Phase 2 (commits 1, 3, 4).
2. Phase 3 (US1): canonical address posting with authenticated attribution, error replies, per-sender limit.
3. **STOP and VALIDATE**: run `zerver.tests.test_email_mirror` and quickstart §2 "US1 / US5". Email-in can be enabled through the API.
4. Add US4's address display/regenerate (commit 6 + commit 13) so admins can use it from the UI. US1 + US4 is the P1 release.

### Incremental Delivery

1. Setup + Foundational → feature dark behind `EMAIL_IN_ENABLED=False`.
2. US1 → MVP (API-enabled).
3. US4 → admin controls, regeneration, catch-all (P1 complete; PR split point after commit 6/13 and after commit 12).
4. US2 → reply tokens (PR split point after commit 8).
5. US3 → content fidelity.
6. US5 → hardened labeling for external senders.
7. Polish → docs, coverage, self-review.

### Suggested PR split (plan.md Complexity Tracking)

- PR A: commits 1–5, 7, 11 (Phase 1–3).
- PR B: commits 6, 12, 13, 14 (US4).
- PR C: commit 8 (US2).
- PR D: commits 9–10 (US3), then 15 (docs) with the last PR.

---

## Notes

- [P] = different files, no dependency on unfinished tasks.
- Every commit follows the `commit-message` skill and passes lint and tests on its own; never add a "fix" commit for an earlier commit in the series.
- Migrations and new dependencies call for maintainer discussion before implementation (AGENTS.md "When to Pause and Discuss").
- Never log or broadcast channel tokens; regenerate events are not broadcast.
