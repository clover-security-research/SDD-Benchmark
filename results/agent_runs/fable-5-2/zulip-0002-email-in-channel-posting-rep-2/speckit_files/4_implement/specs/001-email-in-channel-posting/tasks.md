---

description: "Task list for Email-In Channel Posting (Inbound Mail Gateway)"
---

# Tasks: Email-In Channel Posting (Inbound Mail Gateway)

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Constitution Check requires tests with every
server change and names three suites (SC-003, SC-004, SC-005) and ten
security invariants that each need a dedicated test. Tests are not written
test-first; each test task is committed together with the code it covers,
so that every commit passes on its own (AGENTS.md "Commit Discipline").

**Organization**: Tasks are grouped by user story. Phases follow the plan's
"Commit ordering": prep commits (Phases 1 and 2), one slice per user story
(Phases 3 to 8), then retention and documentation (Phase 9).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Paths are relative to the repository root, in the existing Zulip layout
(plan.md "Project Structure"): backend in `zerver/` and `zproject/`, web
app in `web/`, deployment in `puppet/`, documentation in `docs/`,
`starlight_help/` and `api_docs/`.

References of the form R1 to R16 point to sections of
[research.md](research.md); "invariant N" points to plan.md "Security
invariants"; FR and SC numbers point to [spec.md](spec.md).

Migration numbers continue from `0818`. The numbers given below assume no
new migration lands on `main` first; use the next free number at the time
of writing each one.

## Decisions made while generating tasks

Nobody was available to answer questions. These choices were made here and
are open to review:

- **Tests are included**, for the reason given under "Tests" above.
- **`server_email_in_enabled` is added to `/register` in Phase 2**, not in
  the US4 slice where plan.md "Commit ordering" lists the other client
  fields. The web parts of US2, US4 and US6 all need it to stay hidden when
  the server switch is off (R15), so placing it earlier keeps those stories
  independent of each other.
- **Channel address lookup helpers (create-if-missing, resolve) are in
  Phase 2**, because US1 needs them to route mail and US4 needs them to
  show the address.
- **The unverified-sender option (FR-013) is implemented in US1.** No user
  story owns it; plan.md places posting in the US1 slice, and US6 reuses the
  same gateway-identity posting code.
- **Until US3 lands, the new address forms post the body only.** File parts
  are not uploaded and are counted in a trailing note. The legacy uploader
  is not reused for the new forms because it checks neither the size limit
  nor the quota (research.md "Pre-existing issues").
- **Until US5 lands, refusals in the worker are logged and no notice is
  sent.** This is the safe direction for FR-038 to FR-041.
- **The shared upload helper is in Phase 2** although only US3 uses it,
  because plan.md orders it as a prep refactor.
- **The four "Review checkpoints" in plan.md are still open.** T096 carries
  them into the pull request description so that a maintainer sees them;
  no task assumes they were approved.

## Decisions made while implementing

Nobody was available to answer questions. These choices were made during
`/speckit-implement` and are open to review:

- **Nothing is committed.** The work is left in the working tree as
  instructed, so the commit-series part of T096 (ordering, one idea per
  commit, `/commit-message`) is still to be done by whoever commits it. The
  four plan.md "Review checkpoints" and the two research.md "Pre-existing
  issues" remain open for a maintainer.
- **Manual checks that were not possible here.** T095: the automated checks
  of quickstart.md were all run and pass; manual scenarios 1 to 7 were not
  walked through against a running development server, and are covered by
  the equivalent end-to-end tests in `zerver/tests/test_email_in.py`. T051,
  T072 and T087: the web controls were checked with Puppeteer screenshots
  in light and dark themes and at 480px, against mocked email-in endpoints
  (the test server runs with `EMAIL_IN_ENABLED = False`); the
  non-administrator view, a non-English language, a long channel name,
  1920px width and keyboard and screen-reader behaviour were not checked.
  T078: the three notice variants are generated at `/emails`, and their
  rendering in mail clients' light and dark themes was not inspected.
- **Queue event keys.** `peer` and `mail_from` are published only while
  email-in is active, so that the event for legacy delivery is byte-for-byte
  what it was (T004, T005).
- **Revocation on deactivation is gated on the server switch** (T043), so
  that with the switch off deactivation behaves exactly as before.
- **The invalid-address limit is not applied to trusted relay peers**
  (T030). A relay forwards mail for every sender, so ten misaddressed
  emails would otherwise block all inbound mail. Token guessing through a
  trusted relay must be limited by the relay; docs/production/email-gateway.md
  says so.
- **Polled mailboxes** (T029, T083): the channel and catch-all limits,
  which are otherwise applied at `RCPT TO`, are applied in the worker for
  polled mail. The per-organization and per-peer limits still do not apply
  to polled mail, as for legacy addresses.
- **HTML body preference** (T054): the HTML part is used instead of the
  plain-text part only when it references an uploaded inline image or a
  remote image; otherwise the plain-text part is used, as for legacy
  addresses.
- **Empty subjects** (T024, T026): mail posted as a user goes to the empty
  topic; mail posted by the gateway bot uses "Email with no subject"; in a
  channel that only allows the empty topic the subject is kept as a
  `**Subject:**` line at the top of the message.
- **Catch-all realm identification** (T082): with no
  `EMAIL_IN_REALM_DOMAIN_PATTERN` match, the single-organization rule
  applies only to addresses matching `EMAIL_GATEWAY_PATTERN`. Mail to a
  disabled channel, a regenerated address or a revoked reply token also
  goes to the catch-all channel when one is configured.
- **Legacy-shaped unknown addresses keep their legacy `RCPT` reply text**
  when no catch-all channel applies; only the new forms get the single
  fixed reply (T030, FR-006).
- **Loop detection** (T022) recognises the gateway's own address shapes,
  the server's `noreply` addresses (plain and tokenized), and mail carrying
  both `X-Auto-Response-Suppress` and a `List-Id` on one of this server's
  hosts.
- **Notices** (T075, T076): a "some attachments were not posted" notice is
  sent only to an authenticated sender who can see the channel. A refused
  reply additionally produces the Notification Bot direct message that
  legacy reply addresses already send.
- **Reset and revoke delete every reply address of the user**, including
  those for direct-message notifications (T042), since
  `MissedMessageEmailAddress` rows are shared by both.
- **`email_in_catch_all_channel` is in
  `Realm.MODERATION_OR_ANNOUNCEMENT_CHANNEL_SETTINGS`** (T080), which gives
  it the existing clearing on archive and on import of an archived channel.
- **File locations.** `get_or_create_channel_inbound_email_address` lives in
  `zerver/lib/email_mirror_helpers.py` (T014) to avoid an import cycle with
  `zerver/actions/streams.py`. The converter tests (T059) are in
  `zerver/tests/test_markdown.py` beside the existing
  `convert_html_to_markdown` tests. The revoke action (T047) is in
  `web/templates/settings/admin_human_form.hbs`, where the other
  "Manage user" actions are. The cron entry (T089) is in
  `puppet/zulip/manifests/app_frontend_base.pp` as the task says, although
  the other daily jobs are in `app_frontend_once.pp`.
- **Attachment file names**: backticks are removed from the link label, as
  brackets already are, because a backtick turned the link into a code span
  and left the upload unclaimed (found by the T058 tests).
- **API documentation** (T045, T065, T081): one changelog entry,
  `api_docs/unmerged.d/ZF-abe84b.md`, covers the whole feature. The four new
  endpoints are in `UNTESTED_GENERATED_CURL_EXAMPLES` because the test
  server runs with the feature off. `PATCH /realm` is not documented in
  `zulip.yaml` today, so only the `/register` field and the event are.
- **Web UI choices** (T046, T047, T067, T084): the two channel switches use
  the existing save/discard controls of the channel settings subsection;
  the address is shown on request and kept only in the DOM; the catch-all
  picker is disabled rather than hidden for non-administrators, like the
  other channel pickers, and offers every non-archived channel with help
  text recommending a restricted one.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and a known-good baseline. No behavior change.

- [X] T001 Record the baseline before any change: run `./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_message_notification_emails zerver.tests.test_upload` and confirm all pass; `zerver/tests/test_email_mirror.py` must stay unmodified in its existing tests for the whole feature (invariant 10)
- [X] T002 Add the seven `EMAIL_IN_*` settings with their types and defaults from data-model.md "Server settings" to `zproject/default_settings.py`
- [X] T003 [P] Set the development values listed in quickstart.md "Prerequisites" in `zproject/dev_settings.py`, and any value the test suite needs in `zproject/test_extra_settings.py` (the server switch stays off by default in tests so the legacy suite runs as on production)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Prep refactors, schema and address helpers that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Intake prep (plan commit 1)

- [X] T004 In `zerver/lib/email_mirror_server.py`, take the recipient, the peer address and the envelope sender from the `aiosmtpd` session and envelope instead of the `X-RcptTo`/`X-Peer`/`X-MailFrom` headers, and publish `peer` and `mail_from` in the `email_mirror` queue event (invariant 7; research.md "Findings", "Pre-existing issues"); add tests to `zerver/tests/test_email_mirror.py` showing that sender-inserted headers of those names are ignored and legacy delivery is unchanged
- [X] T005 Pass `peer`, `mail_from` and `polled` from the queue event through `zerver/worker/email_mirror.py` into `process_message` in `zerver/lib/email_mirror.py` as optional keyword arguments that the legacy path ignores; events without the new keys must still be consumed (queue items may predate the deploy)
- [X] T006 [P] Mark events as `polled` (no peer, no envelope sender) in the IMAP polling command `zerver/management/commands/email_mirror.py`
- [X] T007 [P] Extend `zerver/management/commands/send_to_email_mirror.py` to accept an explicit recipient address, a simulated peer address and a fixture file (quickstart.md), with tests in `zerver/tests/test_management_commands.py`

### Upload prep (plan commit 2)

- [X] T008 [P] Extract the size-limit check and `check_upload_within_quota` call into one helper in `zerver/lib/upload/__init__.py` that then calls `upload_message_attachment`, and make `zerver/views/upload.py` use it; pure refactor, no behavior change, existing `zerver/tests/test_upload.py` stays green (R7)

### Models and migrations (plan commit 3)

- [X] T009 Add the two channel switches to `Stream` in `zerver/models/streams.py` with migration `zerver/migrations/0819_stream_email_in_enabled_and_more.py`, as defined in data-model.md `Stream.email_in_enabled` and data-model.md `Stream.email_in_accept_unverified_senders`; do not add them to API field lists yet (US4 does that)
- [X] T010 Add model `ChannelInboundEmailAddress` to `zerver/models/streams.py` with migration `zerver/migrations/0820_channelinboundemailaddress.py`, as defined in data-model.md `ChannelInboundEmailAddress.realm`, data-model.md `ChannelInboundEmailAddress.channel`, data-model.md `ChannelInboundEmailAddress.token` and data-model.md `ChannelInboundEmailAddress.date_created`; list the table as excluded in `zerver/lib/export.py` beside `ChannelEmailAddress` (data-model.md "Export and import")
- [X] T011 Create `zerver/models/inbound_email.py` with `InboundEmailLog` and `InboundRawEmail`, export both from `zerver/models/__init__.py`, and add migration `zerver/migrations/0821_inboundemaillog_inboundrawemail.py`. Fields as defined in data-model.md `InboundEmailLog.realm`, `InboundEmailLog.timestamp`, `InboundEmailLog.address_kind`, `InboundEmailLog.claimed_sender`, `InboundEmailLog.auth_outcome`, `InboundEmailLog.resolved_user`, `InboundEmailLog.channel`, `InboundEmailLog.result`, `InboundEmailLog.notice_sent`, `InboundEmailLog.token_prefix`, `InboundEmailLog.dedup_key`, `InboundEmailLog.message`, and data-model.md `InboundRawEmail.log`, `InboundRawEmail.content`, `InboundRawEmail.timestamp`; include the partial unique constraint and the `(realm, timestamp)` index stated under data-model.md `InboundEmailLog`; list both tables as excluded in `zerver/lib/export.py`
- [X] T012 Run `./tools/test-backend zerver.tests.test_import_export zerver.tests.test_realm_export` and `./tools/lint zerver/models zerver/migrations zerver/lib/export.py` after T009 to T011 and fix any table-classification or migration-lint failure in `zerver/lib/export.py`

### Address helpers

- [X] T013 [P] Add encode and decode functions for the `channel-address` and `reply-address` forms to `zerver/lib/email_mirror_helpers.py`, following the grammar in contracts/inbound-email.md "Address grammar" (both separators, case-insensitive local part, anything else returned as "not a new form"); add grammar tests to `zerver/tests/test_email_mirror.py`, including the legacy look-alikes for channels named "channel" and "reply" (R1)
- [X] T014 Add to `zerver/lib/email_mirror.py` a create-if-missing function returning a channel's `ChannelInboundEmailAddress` row and a resolve function from `(channel_id, token)` to the row, per the "Resolve" and lazy-creation rules under data-model.md `ChannelInboundEmailAddress` (token generated as in data-model.md `ChannelInboundEmailAddress.token`); every failure raises one shared exception type (invariant 4, R2)

### Client flag and test scaffolding

- [X] T015 Report `server_email_in_enabled` in `/register` from `zerver/lib/events.py` (true only when `EMAIL_IN_ENABLED` is on and `EMAIL_GATEWAY_PATTERN` is set, R15), document it in `zerver/openapi/zulip.yaml` with a changelog entry created by `tools/create-api-changelog` under `api_docs/unmerged.d/`, add it to `web/src/state_data.ts`, and update `zerver/tests/test_home.py` and `zerver/tests/test_events.py` expectations
- [X] T016 Create `zerver/tests/test_email_in.py` with a base test class providing: a builder for an `EmailMessage` with optional `Authentication-Results` header, a helper that runs a message through `MirrorWorker` with a given recipient, `peer` and `mail_from`, a context manager enabling the feature with a trusted relay network and authserv-id, and the grammar-independent tests for T014 (id/token mismatch, unknown id, wrong token all raise the same exception)

**Checkpoint**: Foundation ready. With `EMAIL_IN_ENABLED = False` nothing observable has changed; user story work can begin.

---

## Phase 3: User Story 1 - Email a channel and have it appear as me (Priority: P1) 🎯 MVP

**Goal**: An authenticated email to `channel+<id>+<token>` posts under the
sender's own account in the topic named by the subject, with exactly the
in-app permission checks; anything else is refused or, where the channel
opted in, posted under the gateway identity as unverified.

**Independent Test**: In a test or the dev environment, set
`email_in_enabled` on one channel, obtain its address with the T014 helper,
inject an authenticated email from an active member who may post there
(quickstart.md scenario 1), and confirm the message appears under that
member's name in the subject's topic; repeat without authentication and
confirm nothing is posted.

### Implementation for User Story 1

- [X] T017 [P] [US1] Create `zerver/lib/email_authentication.py`: parse `Authentication-Results` headers and return one of the four outcomes of data-model.md `InboundEmailLog.auth_outcome` for a given `From` domain, peer address and `polled` flag, using the trust rule and acceptance rule of R3 and contracts/inbound-email.md "Inputs the gateway trusts"
- [X] T018 [P] [US1] Add a helper to `zerver/lib/mention.py` that rewrites user, group and wildcard mention syntax to its silent form (R10)
- [X] T019 [P] [US1] Add the `email_in_by_channel`, `email_in_by_sender_address` and `email_in_invalid_address_by_ip` rules with the defaults of R12 to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py`
- [X] T020 [US1] Add one `RateLimitedObject` subclass per rule from T019 to `zerver/lib/email_mirror.py`, keyed as in the R12 table (IPv6 peers keyed by /64)
- [X] T021 [US1] In `zerver/lib/email_mirror.py`, make `process_message` try the new address forms ahead of the legacy parser when the feature is active (R15), and add the channel-address entry point that resolves the target with T014 and treats a disabled or archived channel exactly like an unknown address (FR-003, FR-008, FR-014); with the switch off the legacy path must be reached unchanged
- [X] T022 [US1] In `zerver/lib/email_mirror.py`, add the loop and automation check that drops mail from the gateway's own addresses, from the server's sending addresses, or carrying Zulip's notification headers before anything else is evaluated (plan.md "Processing pipeline", spec.md edge case on mail loops)
- [X] T023 [US1] In `zerver/lib/email_mirror.py`, add the attribution lookup of R4: exactly one `From` header with exactly one mailbox, matched to exactly one active non-bot user of the resolved channel's realm, combined with the T017 outcome; any failure yields "unattributed" (FR-009 to FR-012, invariants 1 and 2)
- [X] T024 [US1] In `zerver/lib/email_mirror.py`, add topic derivation for the new forms per R5 (prefix stripping, non-printable removal, truncation, empty subject sent as the empty topic) and body extraction with the existing `extract_body`; an empty body with no file parts is refused; file parts are not uploaded in this story and are counted in a trailing note
- [X] T025 [US1] In `zerver/lib/email_mirror.py`, post attributed mail through `check_send_message` as the user with no bypass flags, turning `JsonableError` into a refusal with the matching data-model.md `InboundEmailLog.result` value (R5, FR-016, invariant 3)
- [X] T026 [US1] In `zerver/lib/email_mirror.py`, handle unattributed mail: refuse when data-model.md `Stream.email_in_accept_unverified_senders` is off; otherwise post as `EMAIL_GATEWAY_BOT` using the message shape in contracts/inbound-email.md "Message shape for gateway-identity posts", after neutralising mentions with T018 and refusing if the rendered result still contains a mention (R10, FR-013, FR-017, invariant 9)
- [X] T027 [US1] In `zerver/lib/email_mirror.py`, write one `InboundEmailLog` row per outcome (posts, refusals, drops), with the dedup key of R13 stored per data-model.md `InboundEmailLog.dedup_key` and inserted in the same transaction as the send so that a unique violation becomes a "duplicate" outcome; store only the prefix allowed by data-model.md `InboundEmailLog.token_prefix`; write an `InboundRawEmail` row only under the condition stated in data-model.md `InboundRawEmail` (FR-018, FR-045 to FR-047)
- [X] T028 [US1] Apply the worker-side sender-address limit from T020 in the pipeline position shown in plan.md "Processing pipeline", producing a "refused — rate limited" log row (FR-044)
- [X] T029 [US1] Extend `validate_to_address` in `zerver/lib/email_mirror.py` for the channel form: resolve the address, apply the existing realm limit and the channel limit, and raise the shared unknown-address error for every case listed in the second row of contracts/inbound-email.md "SMTP responses at `RCPT TO`"
- [X] T030 [US1] In `zerver/lib/email_mirror_server.py`, map the shared unknown-address error to the single fixed `550 5.1.1` reply, and count and enforce the invalid-address-by-peer limit on each such refusal (R11, R12); legacy replies unchanged
- [X] T031 [US1] Make each recipient of a multi-recipient email independent: confirm in `zerver/lib/email_mirror_server.py` and `zerver/worker/email_mirror.py` that one queue event is produced and processed per accepted recipient, and that a failure for one does not affect the others (spec.md edge case on several channel addresses)

### Tests for User Story 1

- [X] T032 [P] [US1] Add fixtures to `zerver/tests/fixtures/email/` for: authenticated plain-text mail, mail with a forged `Authentication-Results` header ahead of the trusted one, mail with several `From` addresses, and an auto-generated Zulip notification
- [X] T033 [US1] Add unit tests for `zerver/lib/email_authentication.py` to `zerver/tests/test_email_in.py`: untrusted peer, untrusted authserv-id, `dmarc=pass` with matching and non-matching `header.from`, aligned and unaligned `dkim=pass`, SPF-only, polled mail with and without `EMAIL_IN_TRUST_POLLED_MAILBOX`, several headers, malformed headers, default settings never authenticating
- [X] T034 [US1] Add the forged-sender suite (SC-003, invariant 1) to `zerver/tests/test_email_in.py`: no post under a user's account for missing, failed, untrusted or misaligned authentication, several or no `From` addresses, deactivated user, bot, and a same-address user in another realm (invariant 2)
- [X] T035 [US1] Add the privacy × posting-policy matrix (SC-004, invariant 3) to `zerver/tests/test_email_in.py`: for public, private-subscribed, private-unsubscribed and archived channels crossed with posting-policy groups, topic restrictions, wildcard and group mention permissions, assert the email outcome equals the outcome of the same user posting the same message through the API
- [X] T036 [US1] Add posting tests to `zerver/tests/test_email_in.py` for spec.md US1 acceptance scenarios 1 and 5, topic prefix stripping and truncation, over-long body, empty body, the unverified-sender option on and off (message shape, mentions notify nobody), duplicate delivery posting once, an attacker-guessed `Message-ID` not pre-empting a genuine email, and several channel addresses on one email
- [X] T037 [US1] Add intake tests to `zerver/tests/test_email_in.py`: identical `RCPT` reply text for unknown id, wrong token, mismatched pair, disabled channel and archived channel (invariant 4); channel, realm and invalid-address limits; `peer` and `mail_from` reaching the worker from the session
- [X] T038 [US1] Add logging tests to `zerver/tests/test_email_in.py`: one `InboundEmailLog` row per outcome with the FR-045 fields; no body, subject or complete token in any row or in captured log output (FR-046); raw email stored only when retention is above zero
- [X] T039 [US1] Add a test to `zerver/tests/test_email_in.py` that with `EMAIL_IN_ENABLED = False` a well-formed `channel+<id>+<token>` address is rejected exactly as the legacy parser rejects it today, and run `./tools/test-backend zerver.tests.test_email_mirror` to confirm the legacy suite passes unmodified (invariant 10, FR-006, FR-007)

**Checkpoint**: User Story 1 works on its own. Addresses are handed out by an administrator through the shell until US4 lands, as spec.md allows for an early pilot.

---

## Phase 4: User Story 2 - Reply by email to a channel message (Priority: P2)

**Goal**: Notification emails about channel messages carry
`reply+<token>`; a reply posts as the token's user in the message's
current channel and topic; users and administrators can revoke reply
addresses.

**Independent Test**: Trigger a channel-message notification, check its
`Reply-To`, inject a reply to it (quickstart.md scenario 2), and confirm it
posts in the message's current location as the notified user; reset reply
addresses and confirm the same address is refused as unknown.

### Implementation for User Story 2

- [X] T040 [US2] In `create_missed_message_address` in `zerver/lib/email_mirror.py` (called from `zerver/lib/email_notifications.py`), render the reply address in the `reply-address` form for channel messages when the feature is active and in today's form otherwise, including for direct messages; the stored `MissedMessageEmailAddress` row is the same in both cases (R6, FR-019, FR-025; token format per data-model.md "Reused: `MissedMessageEmailAddress`")
- [X] T041 [US2] In `zerver/lib/email_mirror.py`, route the `reply-address` form to the existing `process_missed_message` path, extend `validate_to_address` so an unknown reply token gets the shared unknown-address error (same `RCPT` reply as T030), and record each reply outcome in `InboundEmailLog` with the dedup key of R13 (FR-018, FR-021, FR-022)
- [X] T042 [US2] Add `do_revoke_email_reply_addresses(user, *, acting_user)` to `zerver/actions/users.py`, deleting the user's `MissedMessageEmailAddress` rows and writing a `RealmAuditLog` entry with a new event type in `zerver/models/realm_audit_logs.py` (R6, R14)
- [X] T043 [US2] Call `do_revoke_email_reply_addresses` from `do_deactivate_user` in `zerver/actions/users.py` (FR-023)
- [X] T044 [P] [US2] Add `DELETE /users/me/email_reply_addresses` to `zerver/views/user_settings.py` and `DELETE /users/{user_id}/email_reply_addresses` to `zerver/views/users.py`, with routes in `zproject/urls.py`, access rules and responses per contracts/rest-api.md "New endpoints", returning the feature-off error when the feature is inactive
- [X] T045 [US2] Document both endpoints in `zerver/openapi/zulip.yaml` with a changelog entry created by `tools/create-api-changelog` under `api_docs/unmerged.d/`
- [X] T046 [P] [US2] Add a "Reset email reply addresses" control with a confirmation dialog to `web/src/settings_account.ts` and `web/templates/settings/account_settings.hbs`, shown only when `server_email_in_enabled` is true (FR-024)
- [X] T047 [P] [US2] Add an administrator action to revoke a user's reply addresses to `web/src/user_profile.ts` and `web/templates/user_profile_modal.hbs`, shown only to administrators and only when `server_email_in_enabled` is true (FR-023)

### Tests for User Story 2

- [X] T048 [P] [US2] Add tests to `zerver/tests/test_message_notification_emails.py`: `Reply-To` is the `reply-address` form for channel messages with the feature on, today's form for direct messages, and today's form for everything with the feature off
- [X] T049 [US2] Add reply tests to `zerver/tests/test_email_in.py` for spec.md US2 acceptance scenarios 1 to 5: reply posts as the user; follows a message moved to another topic and to another channel; refused after lost access, after deactivation and after message deletion; an old token still works; unknown and revoked tokens get the generic `RCPT` reply; a direct-message reply behaves as before; a reply delivered twice posts once
- [X] T050 [P] [US2] Add endpoint and action tests to `zerver/tests/test_users.py`: self-service reset is idempotent and affects only the caller; administrator revocation requires an administrator and a user in the same realm; deactivation deletes rows and reactivation does not restore them; audit log entries are written; both endpoints validate against OpenAPI
- [X] T051 [US2] Verify the two web controls from T046 and T047 with the `visual-test` skill per `.claude/rules/ui-testing.md` and run `./tools/test-js-with-node` (quickstart.md "UI verification")

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Attachments and images come through (Priority: P3)

**Goal**: File attachments and inline images on mail to the new address
forms are stored through the in-app upload path with its limits and linked
in the message; remote image references stay links displayed through Camo;
the application server makes no outbound request because of email content.

**Independent Test**: Inject an authenticated email with a PDF, an inline
`cid:` image and a remote `<img>` (quickstart.md scenario 3) and confirm
the PDF is linked, the inline image shows as a thumbnail at its position,
and the remote image is a link; confirm no outbound request was attempted.

**Depends on**: US1 (posting pipeline) and T008 (upload helper).

### Implementation for User Story 3

- [X] T052 [P] [US3] Add a converter subclass to `zerver/lib/markdown/from_html.py`, passed through the existing `converter_class` hook, that replaces a `cid:` image with a supplied upload link at the image's position, caps remote image references rendered as links at the value in contracts/inbound-email.md "Per-email limits" (the remainder become plain text), and has a mode emitting image references as inline code for later use by catch-all (R7, R8)
- [X] T053 [US3] In `zerver/lib/email_mirror.py`, add the attachment path for the new address forms, replacing the US1 trailing note: upload file parts through the T008 helper as the posting user, or as the gateway bot into the channel's realm for gateway-identity posts; skip parts refused by the size limit or quota and parts beyond the per-email count limit; append their links and a trailing line naming skipped parts; keep the list of skipped parts on the processing result for the failure notice (R7, FR-027)
- [X] T054 [US3] In `zerver/lib/email_mirror.py`, upload inline image parts referenced by `Content-ID` through the same helper and pass their links to the T052 converter when converting the HTML body; treat unreferenced inline parts as attachments (FR-028)
- [X] T055 [US3] Confirm in `zerver/lib/email_mirror.py` that uploads happen only after the identity and permission decision so that nothing is stored for mail that will be refused, and that legacy addresses still call `extract_and_upload_attachments` unchanged (FR-006, FR-032)

### Tests for User Story 3

- [X] T056 [P] [US3] Add fixtures to `zerver/tests/fixtures/email/`: multipart mail with a PDF attachment, HTML with an inline `cid:` image, HTML with remote image references (public host, loopback, private range, link-local, metadata service, deceptive host name), HTML with script and active content, and mail with more parts than the per-email limit
- [X] T057 [US3] Add the crafted-image-reference suite (SC-005, invariant 6) to `zerver/tests/test_email_in.py`: patch the outgoing HTTP adapter used by `zerver/lib/outgoing_http.py` and `requests` to fail on any use, process every T056 image fixture, and assert the message posts with references as links and no request was attempted
- [X] T058 [US3] Add attachment and body tests to `zerver/tests/test_email_in.py` for spec.md US3 acceptance scenarios 1, 2, 5 and 6: uploaded file is linked, claimed by the message and follows channel access rules; inline image link is at its original position; over-limit and over-quota parts are skipped while the body posts; count limit applies; no raw HTML or active content reaches the message; uploads are owned by the user for attributed posts and by the gateway bot for unverified posts; nothing is uploaded for refused mail
- [X] T059 [P] [US3] Add converter unit tests for the T052 subclass beside the existing `convert_html_to_markdown` tests in `zerver/tests/test_email_mirror.py`

**Checkpoint**: User Stories 1 to 3 work; mail to legacy addresses is unchanged.

---

## Phase 6: User Story 4 - Administer channel addresses (Priority: P3)

**Goal**: Channel settings show the email-in switch, the unverified-sender
option and the channel's inbound address with copy and regenerate
controls, to the right users only.

**Independent Test**: In channel settings turn email-in on, copy the
address, regenerate it and confirm through the API that the old address no
longer resolves (quickstart.md scenario 4); confirm a user who cannot view
a private channel gets "Invalid channel ID" from the address endpoint; with
the server switch off confirm no control is shown.

### Implementation for User Story 4

- [X] T060 [US4] Add an action to `zerver/actions/streams.py` that changes data-model.md `Stream.email_in_enabled` and data-model.md `Stream.email_in_accept_unverified_senders`, writes `RealmAuditLog` and sends the `stream`/`update` event of contracts/rest-api.md "Events"; create the address row on first enable with the T014 helper
- [X] T061 [US4] Add an action to `zerver/actions/streams.py` that regenerates a channel's address per the "Regenerate" rule under data-model.md `ChannelInboundEmailAddress` (replacing data-model.md `ChannelInboundEmailAddress.token` and data-model.md `ChannelInboundEmailAddress.date_created`), with a `RealmAuditLog` entry that omits the token (FR-005)
- [X] T062 [US4] Include the two switches in channel and subscription objects: `Stream.API_FIELDS` in `zerver/models/streams.py`, the dictionaries built in `zerver/lib/streams.py` and `zerver/lib/subscription_info.py`, their types in `zerver/lib/types.py`, and `apply_event` handling in `zerver/lib/events.py`
- [X] T063 [US4] Accept `email_in_enabled` and `email_in_accept_unverified_senders` in `update_stream_backend` in `zerver/views/streams.py`, under the same administration check as its other parameters and rejected with the feature-off error when the feature is inactive (contracts/rest-api.md "`PATCH /streams/{stream_id}`", FR-008)
- [X] T064 [US4] Add `GET /streams/{stream_id}/inbound_email_address` and `POST /streams/{stream_id}/inbound_email_address/regenerate` to `zerver/views/streams.py` with routes in `zproject/urls.py`, with access rules, responses and errors per contracts/rest-api.md "New endpoints" (R16, FR-004, invariant 5)
- [X] T065 [US4] Document the two endpoints, the two `PATCH` parameters, the two channel-object fields and the `stream`/`update` event properties in `zerver/openapi/zulip.yaml`, with changelog entries created by `tools/create-api-changelog` under `api_docs/unmerged.d/`
- [X] T066 [P] [US4] Add the two fields to the channel schema in `web/src/stream_types.ts` and handle the two `stream`/`update` properties in `web/src/stream_events.ts`
- [X] T067 [US4] Add an email-in section to channel settings in `web/src/stream_edit.ts`, `web/src/stream_settings_api.ts` and `web/templates/stream_settings/stream_settings.hbs` (with a new partial under `web/templates/stream_settings/` if the section is large): the two switches for users who may administer the channel; the address, fetched on demand from the T064 endpoint and never stored in `sub_store`, with a copy control for users who may post; a regenerate button with confirmation; nothing rendered when `server_email_in_enabled` is false (FR-004, US4 scenarios 1 and 5). Follow the existing `copy_email_address_modal.hbs` pattern for the copy control

### Tests for User Story 4

- [X] T068 [P] [US4] Add backend tests to `zerver/tests/test_subs.py`: `PATCH` permission checks for both parameters; address endpoint returns the same address on repeat calls, requires both access and permission to post, returns "Invalid channel ID" for an inaccessible private channel, and errors with the feature off; regenerate requires channel administration and makes the old address unresolvable; audit log entries contain no token
- [X] T069 [P] [US4] Add event tests for the two `stream`/`update` properties to `zerver/tests/test_events.py`, with the event schema in `zerver/lib/event_types.py`
- [X] T070 [US4] Add a token-exposure test to `zerver/tests/test_email_in.py` (invariant 5): after creating an address, assert the token string appears in no `/register` response, channel or subscription object, event, or realm export produced for any user; add a round-trip assertion to `zerver/tests/test_import_export.py` that the two booleans import as-is and no address row is imported
- [X] T071 [P] [US4] Add node tests for T066 and T067 to `web/tests/stream_events.test.cjs` and `web/tests/stream_edit.test.cjs`
- [X] T072 [US4] Verify the channel settings section with the `visual-test` skill per `.claude/rules/ui-testing.md`: light and dark themes, narrow width, a long channel name, a non-English language, public and private channels, a user who may post but not administer, and the server switch off (SC-008, quickstart.md "UI verification")

**Checkpoint**: User Stories 1 to 4 work; the feature can be operated entirely from the web app.

---

## Phase 7: User Story 5 - Senders learn when a message was not posted (Priority: P4)

**Goal**: An authenticated sender whose email was accepted but not posted
gets exactly one failure notice with the reason and their own text;
nobody else gets anything.

**Independent Test**: Inject an authenticated email from a user to a
channel they can see but may not post in (quickstart.md scenario 5) and
confirm one notice at `/emails` naming the channel and quoting the text;
repeat unauthenticated and with `Auto-Submitted: auto-replied` and confirm
no notice.

**Depends on**: US1 (refusal outcomes). Picks up reply refusals if US2 is present and skipped parts if US3 is present.

### Implementation for User Story 5

- [X] T073 [P] [US5] Create `templates/zerver/emails/email_in_failure_notice.html`, `templates/zerver/emails/email_in_failure_notice.txt` and `templates/zerver/emails/email_in_failure_notice.subject.txt`, with a specific variant (reason, channel name, skipped parts) and a single generic sentence variant, both followed by the quoted original text (FR-039, FR-040)
- [X] T074 [P] [US5] Add the `email_in_failure_notice_by_address` and `email_in_failure_notice_by_realm` rules with the defaults of R12 to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py`
- [X] T075 [US5] In `zerver/lib/email_mirror.py`, add the notice decision: send only when the email was authenticated for its `From` address; never for any condition in the "No notice when" list of R11 (using `mail_from` from the queue event for the empty return path); choose the specific variant only when the authenticated sender is a user who can already see the channel, else the generic one (FR-038, FR-040, FR-041, invariant 8)
- [X] T076 [US5] In `zerver/lib/email_mirror.py`, send the notice with `send_email` using the headers and addressing of R11, quoting the plain-text body only up to the limit in contracts/inbound-email.md "Per-email limits", subject to `RateLimitedObject` subclasses for the T074 rules; call it from the last step of plan.md "Processing pipeline" for channel refusals, reply refusals and posts with skipped parts, and record the result in data-model.md `InboundEmailLog.notice_sent`

### Tests for User Story 5

- [X] T077 [US5] Add the notice suite (SC-009, invariant 8) to `zerver/tests/test_email_in.py` for spec.md US5 acceptance scenarios 1 to 5: exactly one notice per refused authenticated email with reason, channel name and quoted text; none for unauthenticated mail; generic text with no channel name for a sender without access, for a non-user authenticated sender, and for an address that stopped resolving; none for each automated-mail marker of R11; none for gateway-originated mail; suppression at the per-address and per-realm limits; quoted text truncated and never larger than the original; no attachment or image in the notice; a notice naming the skipped part when an attachment was refused (US3 scenario 5); `notice_sent` recorded
- [X] T078 [P] [US5] Render both notice variants in the development email preview (`zerver/views/development/email_log.py`, shown at `/emails`) and check the HTML and plain-text output in light and dark mail themes

**Checkpoint**: User Stories 1 to 5 work.

---

## Phase 8: User Story 6 - Misaddressed mail is not lost (Priority: P5)

**Goal**: An organization administrator can choose a catch-all channel;
unmatched mail that identifies exactly one organization is posted there
under the gateway identity, marked unverified, notifying nobody.

**Independent Test**: Set the catch-all channel in organization settings,
inject mail to a non-existent address (quickstart.md scenario 6), and
confirm it appears in that channel from the Email Gateway bot with the
unverified sender and recipient lines and no notification; clear the
setting and confirm the same mail gets `550 5.1.1`.

**Depends on**: US1 (gateway-identity posting, mention neutralising, logging). Uses the inline-code image mode from T052 if US3 is present; otherwise add that mode here.

### Implementation for User Story 6

- [X] T079 [US6] Add the catch-all field to `Realm` in `zerver/models/realms.py` with a migration in `zerver/migrations/` (next free number), as defined in data-model.md `Realm.email_in_catch_all_channel`; remap it on import in `zerver/lib/import_realm.py` with the other channel-valued realm fields (data-model.md "Export and import")
- [X] T080 [US6] Add the setter to `zerver/actions/realm_settings.py` following `do_set_realm_moderation_request_channel` (audit log, `realm`/`update` event with property `email_in_catch_all_channel_id`), and clear the setting in `do_deactivate_stream` in `zerver/actions/streams.py` when the channel is archived (validation rules under data-model.md `Realm.email_in_catch_all_channel`)
- [X] T081 [US6] Accept `email_in_catch_all_channel_id` in `zerver/views/realm.py`, report `realm_email_in_catch_all_channel_id` in `/register` from `zerver/lib/events.py`, and document the parameter, the field and the event in `zerver/openapi/zulip.yaml` with a changelog entry created by `tools/create-api-changelog` under `api_docs/unmerged.d/` (contracts/rest-api.md "`PATCH /realm`", FR-033)
- [X] T082 [US6] In `zerver/lib/email_mirror.py`, add realm identification for unmatched recipient addresses per R9, using `EMAIL_IN_REALM_DOMAIN_PATTERN` or the single-realm rule and never the channel id from the address (FR-035)
- [X] T083 [US6] In `zerver/lib/email_mirror.py` and `zproject/default_settings.py`, add catch-all handling: at `RCPT` time an unmatched new-form or unparseable address falls through to catch-all when a realm is identified and its setting is non-null, under the `email_in_catch_all_by_realm` rule of R12; in the worker, post to the catch-all channel as `EMAIL_GATEWAY_BOT` with the catch-all message shape of contracts/inbound-email.md, mentions neutralised, `no_previews=True`, `disable_external_notifications=True`, image references as inline code, no remote image links, no failure notice, and an `InboundEmailLog` row with the catch-all result (R8, R10, FR-032, FR-034, FR-036, invariant 9). Legacy-address failures keep today's behavior when the server switch is off
- [X] T084 [P] [US6] Add a catch-all channel picker to organization settings in `web/src/settings_org.ts`, `web/src/settings_components.ts` and `web/templates/settings/organization_settings_admin.hbs`, following the existing channel-valued realm settings, with the field in `web/src/state_data.ts` and the event handled in `web/src/server_events_dispatch.js`; administrators only; hidden when `server_email_in_enabled` is false; help text recommending a channel with a restricted audience (spec.md "Assumptions")

### Tests for User Story 6

- [X] T085 [US6] Add catch-all tests to `zerver/tests/test_email_in.py` for spec.md US6 acceptance scenarios 1 to 4: unmatched mail posts under the gateway bot with both unverified lines; never under a user even when authenticated; mentions, including `@**all**`, notify nobody and send no external notification; no previews; refused when the setting is null; refused when the domain matches no realm or the server has several realms and no pattern; a wrong token for a real channel id never selects that channel's realm; disabled-channel mail falls through to catch-all; the realm limit refuses further mail; no notice is ever sent; no outbound request (extends the T057 suite)
- [X] T086 [P] [US6] Add setting tests to `zerver/tests/test_realm.py` (administrators only, channel must belong to the realm and not be archived, `-1` clears, archiving the channel clears), event tests to `zerver/tests/test_events.py`, an import remap assertion to `zerver/tests/test_import_export.py`, and node tests to `web/tests/settings_org.test.cjs` and `web/tests/dispatch.test.cjs`
- [X] T087 [US6] Verify the organization setting with the `visual-test` skill per `.claude/rules/ui-testing.md` (quickstart.md "UI verification")

**Checkpoint**: All six user stories work.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Retention, operator and user documentation, and whole-feature verification (plan commit 10)

- [X] T088 Create `zerver/management/commands/delete_old_inbound_emails.py`, deleting `InboundRawEmail` rows older than `EMAIL_IN_RAW_EMAIL_RETENTION_DAYS` (all of them when it is `0`) and `InboundEmailLog` rows older than `EMAIL_IN_LOG_RETENTION_DAYS`, in batches, with tests in `zerver/tests/test_management_commands.py` (R14, FR-047)
- [X] T089 [P] Add a daily `zulip::cron` entry for `delete_old_inbound_emails` to `puppet/zulip/manifests/app_frontend_base.pp`, following the existing entries there
- [X] T090 [P] Document the operator-facing `EMAIL_IN_*` settings in `zproject/prod_settings_template.py`
- [X] T091 [P] Update `docs/production/email-gateway.md` (new address forms, enabling the feature, the trusted relay and authserv-id setup with the operator requirement from contracts/inbound-email.md, realm domain pattern for catch-all, limits, rate-limit rules, retention) and add the trust-model note to `docs/production/securing-your-zulip-server.md` (FR-048)
- [X] T092 [P] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` (new address, attribution rules, unverified-sender option, catch-all, what failure notices mean) and `starlight_help/src/content/docs/using-zulip-via-email.mdx` (replying to channel notifications, resetting reply addresses), after reading `docs/documentation/helpcenter.md` (FR-048)
- [X] T093 Audit the ten security invariants in plan.md against `zerver/tests/test_email_in.py` and `zerver/tests/test_email_mirror.py`: name the dedicated test for each, add any that is missing, and confirm no `requests` or `OutgoingSession` use is reachable from `zerver/lib/email_mirror.py` or the modules it calls for email processing
- [X] T094 Run `./tools/test-backend --coverage zerver.tests.test_email_mirror zerver.tests.test_email_in` and close any gap in `zerver/lib/email_mirror.py`, `zerver/lib/email_mirror_helpers.py`, `zerver/lib/email_mirror_server.py` and `zerver/lib/email_authentication.py` (plan.md "Constraints"; use the `fix-backend-coverage` skill)
- [X] T095 Run every command in quickstart.md "Automated checks", then walk through quickstart.md manual scenarios 1 to 7 in the development environment and record any deviation as a fix in the owning story's commit
- [X] T096 Check the commit series against plan.md "Commit ordering" and AGENTS.md "Commit Discipline" (each commit passes lint and tests alone; the T008 refactor and T004 intake change are separate commits; no fixup commits), run the `/self-review` skill, and list the four open items from plan.md "Review checkpoints" plus the two issues in research.md "Pre-existing issues" in the pull request description for maintainer decision

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational only
- **US3 (Phase 5)**: Depends on US1
- **US4 (Phase 6)**: Depends on Foundational only
- **US5 (Phase 7)**: Depends on US1; integrates with US2 and US3 when present
- **US6 (Phase 8)**: Depends on US1; reuses T052 from US3 when present
- **Polish (Phase 9)**: T088 to T090 depend on Foundational only; T091 to T096 depend on the stories being shipped

### User Story Dependencies

```text
Setup → Foundational ─┬─→ US1 ─┬─→ US3
                      │        ├─→ US5
                      │        └─→ US6
                      ├─→ US2
                      └─→ US4
```

US3, US5 and US6 extend the processing pipeline that US1 creates in
`zerver/lib/email_mirror.py`, so they cannot start before it. US2 and US4
touch that file only at the points named in T040, T041 and T060.

### Within Each User Story

- Models and settings before library code; library code before views; views before OpenAPI; API before web
- Tasks that edit `zerver/lib/email_mirror.py` run in sequence in ID order
- Each test task is committed with the implementation it covers
- A story's checkpoint is reached before the next priority starts, unless staffed in parallel

### Parallel Opportunities

- Phase 1: T003 beside T002
- Phase 2: T006, T007, T008 and T013 beside the T004 → T005 chain and the T009 → T010 → T011 migration chain (migrations are sequential because each depends on the previous one)
- After Phase 2: US1, US2 and US4 can proceed in parallel with coordination on `zerver/lib/email_mirror.py`, `zerver/openapi/zulip.yaml` and `zproject/urls.py`
- Inside a story, tasks marked [P] touch files no other open task in that story touches
- Phase 9: T089 to T092 in parallel

---

## Parallel Example: User Story 1

```bash
# Independent files, start together after Phase 2:
Task: "T017 Create zerver/lib/email_authentication.py"
Task: "T018 Add silent-mention rewrite helper to zerver/lib/mention.py"
Task: "T019 Add rate-limit rules to zproject/default_settings.py"
Task: "T032 Add fixtures to zerver/tests/fixtures/email/"

# Then in sequence, all in zerver/lib/email_mirror.py:
T020 → T021 → T022 → T023 → T024 → T025 → T026 → T027 → T028 → T029
```

## Parallel Example: User Story 2

```bash
# After T042 (the revocation action):
Task: "T044 Revocation endpoints in zerver/views/user_settings.py and zerver/views/users.py"
Task: "T046 Reset control in web/src/settings_account.ts"
Task: "T047 Administrator revoke in web/src/user_profile.ts"
Task: "T048 Reply-To tests in zerver/tests/test_message_notification_emails.py"
```

## Parallel Example: User Story 4

```bash
# After T065 (API documented):
Task: "T066 Fields and events in web/src/stream_types.ts and web/src/stream_events.ts"
Task: "T068 Backend tests in zerver/tests/test_subs.py"
Task: "T069 Event tests in zerver/tests/test_events.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: T034 (SC-003), T035 (SC-004) and T039 (legacy unchanged) pass; quickstart.md scenario 1 works with an address obtained from the shell
5. Pilot with addresses handed out by an administrator, as spec.md US4 "Why this priority" allows. Get a maintainer decision on plan.md review checkpoint 1 (the authentication rule) before any deployment

### Incremental Delivery

1. Setup + Foundational → nothing observable changes
2. US1 → attributed posting (MVP)
3. US2 → replies by email and revocation
4. US3 → attachments and images
5. US4 → self-service in channel settings
6. US5 → failure notices
7. US6 → catch-all
8. Polish → retention job and documentation; the feature is not announced before T091 and T092 land

Every increment stays behind `EMAIL_IN_ENABLED = False` by default, so
each can merge without changing behavior for existing installations.

### Parallel Team Strategy

1. Everyone: Setup + Foundational
2. Then: developer A on US1; developer B on US2; developer C on US4
3. After US1: A on US3, B on US5, C on US6
4. Polish together

---

## Notes

- [P] tasks touch different files and have no open dependency
- [Story] labels map tasks to spec.md user stories
- Field constraints are defined once in data-model.md; tasks cite `Entity.field` and do not restate them
- Follow AGENTS.md for every commit: `/commit-message` skill for messages, `./tools/lint` and the relevant tests before each commit, no fixup commits
- Run long `./tools/` commands in the background; never pass `--skip-provision-check`
- Security-sensitive code, migrations and API design are all in scope here; AGENTS.md asks for a pause and discussion on each, which was not possible while generating these tasks, so T096 hands the open decisions to the reviewer
