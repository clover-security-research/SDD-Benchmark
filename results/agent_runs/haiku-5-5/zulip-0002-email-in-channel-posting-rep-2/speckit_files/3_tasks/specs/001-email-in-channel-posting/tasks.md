# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/inbound-email.md, quickstart.md

**Tests**: Included. The spec does not request tests explicitly, but AGENTS.md requires tests for every server change and the plan's test files are already named. Each story phase starts with its tests.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US6). Setup, Foundational, and Polish tasks have no story label.
- Field constraints cite `data-model.md` as `Entity.field`.

## Decisions recorded at task generation

Nobody was available to answer, so these were decided here. The WG should confirm them with the open items in research.md.

- **D1 Tests included.** AGENTS.md requires tests for every server change. Test tasks precede implementation in each phase.
- **D2 Address row created with the channel.** A `ChannelInboundAddress` row is created in the same transaction as each channel, and a data step in the schema migration backfills existing channels. This keeps the "every channel has an address" rule (FR-001) without a write on the read path. Creation is in Foundational because US1 needs an address to post to.
- **D3 Management endpoint.** Enable, disable, and regenerate use one new admin-only endpoint, `PATCH /json/streams/{stream_id}/inbound_email_address`. The address is returned in channel details to members who can see the channel. Both are public API changes. They are added to the plan's pause item 5 alongside C12 and C13.
- **D4 Catch-all at RCPT time.** With both gates on, gateway-host addresses that match no form are accepted at `RCPT TO` and routed by C6. With the gate off, behavior is unchanged.
- **D5 Default channel value.** `Realm.channel_inbound_email_default_channel` stays `NULL` for new realms, so unmatched mail bounces (FR-033) until an administrator chooses a channel. The admin picker pre-selects a channel named `email` when one exists. Nothing is created automatically (spec Assumptions).
- **D6 Endpoint location.** The plan names `zerver/views/messages.py`, which does not exist in this checkout. The reply-address endpoint goes in `zerver/views/message_fetch.py`.
- **D7 PR split.** PR A (the reply-path sender gate, plan commit item C7) is separable. It must carry the sender-authentication module (T013) and the user-lookup helper (T012) it depends on, so PR A can merge before PR B. PR B rebases onto it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings and rate-limit rules that every later phase reads

- [ ] T001 Add settings to `zproject/default_settings.py`: `CHANNEL_INBOUND_EMAIL_ENABLED = False` (FR-039), `CHANNEL_INBOUND_EMAIL_TRUSTED_AUTHSERV_ID` defaulting to the server hostname (research R1), `CHANNEL_INBOUND_EMAIL_QUOTE_LIMIT = 3000` (C8), `CHANNEL_INBOUND_EMAIL_FAILED_RETENTION_DAYS = 7` (FR-036), and `EMAIL_GATEWAY_IMAGE_HOST_ALLOWLIST = []` (FR-023)
- [ ] T002 [P] Add `CHANNEL_INBOUND_EMAIL_SENDER_RATE_LIMIT_RULES` in `zproject/computed_settings.py`, defaulting to `RATE_LIMITING_MIRROR_REALM_RULES` (research R12, FR-034)
- [ ] T003 [P] Audit `zerver/lib/url_preview/` for blocking of loopback, link-local, metadata, and private addresses, which plan.md says is unverified. Record the result in research.md R9. Do not reuse that fetcher unless the audit shows it blocks all of them (FR-023)
- [ ] T004 [P] Choose the HTTP client for remote image fetches. It must connect to a pinned, pre-validated IP while keeping the original Host header and TLS SNI (research R9). Record the choice in research.md R9, and in `pyproject.toml` if a new dependency is added

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, shared helpers, and the audit, bounce, and failed-mail modules. Every user story uses these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Add `channel_inbound_email_enabled` (Boolean, default `False`) and `channel_inbound_email_default_channel` (nullable FK to `Stream`, `on_delete=SET_NULL`) to `Realm` in `zerver/models/realms.py` (data-model.md `Realm.channel_inbound_email_enabled`, `Realm.channel_inbound_email_default_channel`)
- [ ] T006 [P] Add the `ChannelInboundAddress` model in `zerver/models/streams.py`: `realm` (FK, CASCADE, indexed), `channel` (OneToOne to `Stream`, CASCADE, unique), `routing_token` (CharField(32), unique, indexed), `enabled` (default `True`), `date_created` (default now), and `date_regenerated` (nullable) (data-model.md `ChannelInboundAddress.realm`, `.channel`, `.routing_token`, `.enabled`, `.date_created`, `.date_regenerated`)
- [ ] T007 [P] Add the `ChannelInboundEmailLog` and `FailedInboundEmail` models in `zerver/models/inbound_email.py`, including the `outcome` and `reason` enums and the `(realm, timestamp)` index (data-model.md `ChannelInboundEmailLog.realm`, `.timestamp`, `.sender_address`, `.user`, `.channel_id`, `.recipient_address`, `.outcome`, `.reason`, `.message_id`; `FailedInboundEmail.realm`, `.received`, `.expires`, `.storage_path`, `.log`)
- [ ] T008 Generate the schema migration under `zerver/migrations/` following `docs/subsystems/schema-migrations.md`, with the changes from T005 to T007. Put the backfill that creates one `ChannelInboundAddress` per existing `Stream`, with a random 32-character `routing_token` (data-model.md `ChannelInboundAddress.routing_token`), in a separate migration from the schema change. Depends on T005, T006, T007
- [ ] T009 [P] Add encode and decode for the channel form `channel.<channel_id>.<routing_token>` in `zerver/lib/email_mirror_helpers.py`. Validate per contract C1: positive integer with no leading zero, 32 characters from `[A-Za-z0-9]`, lowercase generation (data-model.md `ChannelInboundAddress.routing_token`, `ChannelInboundAddress.channel`). Add dispatch-order tests in `zerver/tests/test_email_mirror.py`: the channel form is tried before the reply and legacy forms (C1)
- [ ] T010 Add `is_channel_inbound_email_enabled(realm)` in `zerver/lib/email_mirror_helpers.py`. It returns true only when `settings.CHANNEL_INBOUND_EMAIL_ENABLED` and `realm.channel_inbound_email_enabled` are both on (FR-005, FR-039; data-model.md `Realm.channel_inbound_email_enabled`). Test both gates off and each gate on alone in `zerver/tests/test_email_mirror.py`. Depends on T009
- [ ] T011 Prep, no behavior change: extract the subject-to-topic helper and the body-posting helper from `process_stream_message` in `zerver/lib/email_mirror.py`, so legacy and new paths share them (FR-013, research R7). Existing tests in `zerver/tests/test_email_mirror.py` must pass unchanged
- [ ] T012 Prep, no behavior change: extract a sender lookup helper in `zerver/lib/email_mirror.py` that returns active users in one realm whose `delivery_email` matches case-insensitively, and separates zero, one, and multiple matches (research R5, FR-006 to FR-008). Depends on T011
- [ ] T013 [P] Add the sender-authentication module `zerver/lib/email_mirror_sender_auth.py`. Consider only `Authentication-Results` headers whose authserv-id equals `CHANNEL_INBOUND_EMAIL_TRUSTED_AUTHSERV_ID`. Require exactly one From address (`multiple_from`). Accept `dmarc=pass` with `header.from` equal to the From domain, or `dkim=pass` with `header.d` aligned to it. Otherwise return `no_authentication_evidence` (contract C3, FR-010, FR-011, research R1). Use an existing registrable-domain helper if one exists, or add the minimal one and note it in research R1. Tests go in new `zerver/tests/test_email_mirror_inbound.py`
- [ ] T014 [P] Add `record_outcome` in new `zerver/lib/email_mirror_audit.py`. It writes one `ChannelInboundEmailLog` row per outcome, with sender address stored as the claimed sender, user set only after authentication, and the reason code from data-model.md (FR-037, SC-002; data-model.md `ChannelInboundEmailLog.outcome`, `.reason`, `.user`, `.sender_address`). Tests in `zerver/tests/test_email_mirror_inbound.py`
- [ ] T015 Add `store_failed_mail` to `zerver/lib/email_mirror_audit.py`. It writes the raw message as a private file through the upload backend in `zerver/lib/upload/__init__.py`, creates a `FailedInboundEmail` row with `expires` equal to `received` plus `CHANNEL_INBOUND_EMAIL_FAILED_RETENTION_DAYS`, and links the audit row (research R13, FR-036; data-model.md `FailedInboundEmail.expires`, `.storage_path`, `.log`). Depends on T014
- [ ] T016 [P] Add the bounce module `zerver/lib/email_mirror_bounce.py`. It composes the bounce per contract C8 and C9: reason text, target line, subject and body truncated at `CHANNEL_INBOUND_EMAIL_QUOTE_LIMIT` with `[truncated]`, and the suppression rules in C8 (`Auto-Submitted`, `Precedence`, `List-*`, null `Return-Path`, `MAILER-DAEMON`, gateway's own address). It sends through `send_email` in `zerver/lib/send_email.py` (FR-027 to FR-031, FR-028, research R11)
- [ ] T017 [P] Add `templates/zerver/emails/channel_inbound_email_bounce.txt` and `templates/zerver/emails/channel_inbound_email_bounce.html`, mirroring the plain-text layout in contract C8
- [ ] T018 [P] Add a per-sender-address rate limiter, `RateLimitedSenderAddress`, beside `RateLimitedRealmMirror` (locate with `git grep`), using `CHANNEL_INBOUND_EMAIL_SENDER_RATE_LIMIT_RULES` and keyed on the lowercased From address (research R12, FR-034). Test it in `zerver/tests/test_email_mirror_inbound.py`
- [ ] T019 Create the `ChannelInboundAddress` row in the same transaction as each channel creation in `zerver/actions/streams.py`, with a random routing token from the same generator as `ChannelEmailAddress.email_token` (decision D2; data-model.md `ChannelInboundAddress.channel`, `.routing_token`). Test in new `zerver/tests/test_channel_inbound_address.py` that public and private channels each get exactly one row. Depends on T006, T008

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Post to a channel by email as myself (Priority: P1) 🎯 MVP

**Goal**: Email to a channel's inbound address is posted to that channel as the sender's own account, in a topic from the subject.

**Independent Test**: From a mailbox registered to a realm user who may post, with a trusted `Authentication-Results` header, send mail to a public channel's inbound address, then to a private channel the user belongs to. Verify the author, the topic, and the channel in each case.

### Tests for User Story 1

- [ ] T020 [US1] In `zerver/tests/test_email_mirror_inbound.py`, add tests that mail from an authenticated, registered sender posts to a public channel as that user with the subject as topic (US1 AC1, contract C5). Add a test for a private channel member (US1 AC2), and one that an empty or prefix-only subject posts to `Email with no subject` (US1 AC3)
- [ ] T021 [US1] In `zerver/tests/test_email_mirror_inbound.py`, add tests that: no matching user posts nothing and bounces with `no_matching_user` (US1 AC4, FR-008); the match is case-insensitive (FR-006); two active users with one address are refused as `ambiguous_user` (FR-007); a user without channel posting permission gets `no_permission` (FR-009, contract C4); an archived channel gets `channel_unavailable`; and a mail to several channel addresses posts to the good ones when one fails (FR-014)

### Implementation for User Story 1

- [ ] T022 [US1] Extend `handle_RCPT` in `zerver/lib/email_mirror_server.py` to accept channel-form addresses when both gates are on. With the gate off, reject with 550 and send no bounce. Unknown or malformed addresses get `550 5.1.1`, and permission failures get `550 5.7.1`, as in contract C2 (data-model.md `Realm.channel_inbound_email_enabled`). Depends on T010
- [ ] T023 [US1] In `process_message` in `zerver/lib/email_mirror.py`, dispatch channel-form addresses to a resolver. It looks up `ChannelInboundAddress` by channel ID, compares the token with `constant_time_compare`, and returns `unknown_address` or `address_regenerated` on mismatch, `address_disabled` when `enabled` is false, and `channel_unavailable` when the channel is archived or deleted (contract C2, FR-012; data-model.md `ChannelInboundAddress.routing_token`, `ChannelInboundAddress.enabled`, `ChannelInboundAddress.channel`). Depends on T009, T019
- [ ] T024 [US1] In `zerver/lib/email_mirror.py`, run sender authentication from T013 before any user lookup. If evidence is missing, bounce with `no_authentication_evidence` and post under no identity (FR-010, FR-011, contract C3). Otherwise resolve the sender with the T012 helper, which matches `delivery_email` case-insensitively among active users in the channel's realm (research R5). Depends on T012, T013, T023
- [ ] T025 [US1] In `zerver/lib/email_mirror.py`, check `access_stream_for_send_message` and that the channel is not archived (contract C4, FR-009). Post with `internal_send_stream_message` as the resolved user, keeping `email_gateway=True` (research R17), with the topic from the T011 helper (contract C5, FR-013). Record a `posted` outcome with T014. Depends on T011, T014, T024
- [ ] T026 [US1] In `zerver/lib/email_mirror.py`, handle each channel recipient separately so one failure does not block others (FR-014, research R6). For each failure, send one bounce with T016, write an audit row with T014, and store the raw mail with T015. Depends on T016, T025

**Checkpoint**: User Story 1 works on its own. This is the MVP.

---

## Phase 4: User Story 2 - Find and share each channel's inbound address (Priority: P1)

**Goal**: Channel members see the inbound address with a copy control. Admins can disable, re-enable, and regenerate it, and the realm can turn the feature on.

**Independent Test**: Open settings for a public and a private channel, copy the address, disable it and confirm mail bounces, re-enable it, and regenerate it and confirm the old address bounces and the new one posts.

### Tests for User Story 2

- [ ] T027 [US2] In `zerver/tests/test_channel_inbound_address.py`, add tests that the address appears in channel details for members of a public channel and a private channel, and not for non-members of the private channel (FR-002, US2 AC2). Add tests that nothing is shown when either gate is off (FR-005, FR-039)
- [ ] T028 [US2] In `zerver/tests/test_channel_inbound_address.py`, add tests that a disabled address bounces with `address_disabled` and posts nothing, then posts again after re-enabling (FR-003, US2 AC3). Add tests that regenerating sets `date_regenerated`, the old address bounces with `address_regenerated` and the same "not recognized" text as `unknown_address` (C2, C9), and the new address posts (FR-004, US2 AC4). Add tests that only realm administrators may change these (FR-003, FR-004)

### Implementation for User Story 2

- [ ] T029 [US2] Add `do_set_channel_inbound_email_enabled` and `do_regenerate_channel_inbound_address` in `zerver/actions/streams.py`, following the existing `do_change_stream_*` pattern. Regeneration replaces `routing_token` in place and sets `date_regenerated` (data-model.md `ChannelInboundAddress.enabled`, `ChannelInboundAddress.routing_token`, `ChannelInboundAddress.date_regenerated`). Depends on T019
- [ ] T030 [US2] In `zerver/views/streams.py`, add admin-only `PATCH /json/streams/{stream_id}/inbound_email_address` with optional `enabled` and `regenerate` parameters (decision D3). Add the `channel_inbound_email_address` field to channel details, shown only to users who can see the channel and only when both gates are on. Register the route in `zerver/urls.py`. Depends on T029, T010
- [ ] T031 [US2] Document the endpoint in `zerver/openapi/zulip.yaml`, the new channel details field, and the realm setting from T032, with changelog entries under `.claude/rules/api-changelog.md`. Add the new endpoint to plan.md pause item 5. Depends on T030, T032
- [ ] T032 [US2] Expose `channel_inbound_email_enabled` through the realm settings API in `zerver/views/realm.py`, admin-only, following the existing boolean realm settings. Test in the realm settings test module (`zerver/tests/test_realm.py`). Depends on T005
- [ ] T033 [US2] In the channel settings module under `web/src/` (locate with `git grep` for existing channel settings UI), show the inbound address with a copy control for users who can see the channel, following `.claude/rules/frontend.md`. Add JS tests under `web/tests/` if logic is added. Depends on T030
- [ ] T034 [US2] In `web/src/settings_org.ts`, add the realm toggle for `channel_inbound_email_enabled`, and the per-channel enable, disable, and regenerate controls in the channel settings UI. Depends on T032, T033
- [ ] T035 [US2] Visually check the address control and the realm toggle in light and dark mode and at narrow widths, using the visual-test skill and `.claude/rules/ui-testing.md`. Depends on T033, T034

**Checkpoint**: Users can find the address, and admins can control it, independently of US1 posting behavior.

---

## Phase 5: User Story 3 - Reply to any channel message by email (Priority: P2)

**Goal**: A reply to a channel notification, or to a reply address fetched on demand, posts to the same topic under the replying user, with the sender gate applied.

**Independent Test**: Trigger a notification for a message in topic T, reply from a registered, authenticated address, and confirm the reply posts to T under that user. Repeat with a notification older than a week. Reply from a non-matching address and confirm it is bounced.

**PR note**: T036 and T038 belong to PR A and must merge first (decision D7).

### Tests for User Story 3

- [ ] T036 [US3] [PR A] In `zerver/tests/test_email_mirror.py`, add tests that a reply from a From address that does not match the token's user is bounced and not posted, and that a reply from the matching, authenticated sender posts to the same topic (contract C7, FR-016)
- [ ] T037 [US3] In `zerver/tests/test_email_mirror.py`, add tests that a reply to a notification older than a week posts to the correct topic (US3 AC2, FR-017), and that a reply after the user is deactivated or loses access is refused (US3 AC3)

### Implementation for User Story 3

- [ ] T038 [US3] [PR A] In `process_missed_message` in `zerver/lib/email_mirror.py`, apply the sender gate from T013 and the user lookup from T012 for the token's user before posting (contract C7, FR-016, research R10). Bounce failures with the reason from C3 or C4
- [ ] T039 [US3] Make channel message notification emails carry a reply address from `create_missed_message_address` in `zerver/lib/email_notifications.py` (FR-015). Add tests to the existing missed-message notification tests (locate with `git grep` for `create_missed_message_address`)
- [ ] T040 [US3] Add `GET /json/messages/{message_id}/reply_email_address` in `zerver/views/message_fetch.py` (decision D6), returning `{ "reply_email_address": ... }` for any channel message the caller can see. Return `400` when the gateway is not configured (contract C13, FR-018). Register the route in `zerver/urls.py`. Test in `zerver/tests/test_email_mirror.py`. Depends on T038
- [ ] T041 [US3] Document the endpoint from T040 in `zerver/openapi/zulip.yaml` and add the changelog entry under `.claude/rules/api-changelog.md`. Add it to plan.md pause item 5. Depends on T040

**Checkpoint**: Two-way email works for notifications and for on-demand addresses.

---

## Phase 6: User Story 4 - Attachments and images come through (Priority: P2)

**Goal**: Attachments are stored like uploads. Inline images, and remote images that pass the SSRF policy, render. Anything else becomes a visible placeholder.

**Independent Test**: Send mail with a PDF attachment, an inline image, an HTML body with a public remote image, and an HTML body with an allowlisted private-host image. Verify each attachment downloads and each image renders. Send mail with a loopback or metadata image URL and confirm a placeholder with zero outbound requests.

### Tests for User Story 4

- [ ] T042 [US4] In `zerver/tests/test_email_mirror_remote_images.py`, add tests that: loopback, link-local, `169.254.169.254`, `fd00:ec2::254`, and `metadata.google.internal` are refused even when allowlisted (FR-023); allowlisted private hosts and public hosts are fetched; a redirect to a private address is refused; the connection uses the pinned IP and does not resolve the name again; caps and the 10-second limit hold (FR-025; research R9)
- [ ] T043 [US4] In `zerver/tests/test_email_mirror_inbound.py`, add tests that an inline `cid:` image renders (US4 AC2), that a file attachment is stored with upload rules and linked (FR-020, US4 AC1), and that an HTML body is preferred with plain text as fallback (FR-019, US4 AC6)
- [ ] T044 [US4] In `zerver/tests/test_email_mirror_inbound.py`, add tests that remote image failures and limits produce placeholders naming the reason, that the post still succeeds (FR-024), and that a loopback or metadata URL produces zero requests (quickstart S6.5)

### Implementation for User Story 4

- [ ] T045 [US4] Add `zerver/lib/email_mirror_remote_images.py`. Accept only `http` and `https`. Resolve A and AAAA records and reject loopback, link-local, and metadata addresses unconditionally. Allow private addresses only for hosts in `EMAIL_GATEWAY_IMAGE_HOST_ALLOWLIST`. Connect to the validated IP, re-validate each redirect (at most 3), cap at 10 images, 10 MiB, and 10 seconds, and accept only `image/*` that passes `libvips_check_image` (research R9, FR-022 to FR-025). Use the client chosen in T004. Depends on T001, T003, T004
- [ ] T046 [US4] In `zerver/lib/email_mirror.py`, upload `Content-ID` parts with `image/*` type through `upload_message_attachment`, and replace their `cid:` references with Markdown image syntax (research R8, FR-021). Attachments go through `extract_and_upload_attachments` (FR-020). Depends on T025
- [ ] T047 [US4] In `zerver/lib/email_mirror.py`, on the new path only, convert the HTML body with `convert_html_to_markdown` from `zerver/lib/markdown/from_html.py`, and fall back to plain text when there is no HTML part (research R8, FR-019). Depends on T011, T025
- [ ] T048 [US4] In `zerver/lib/email_mirror.py`, fetch HTML remote images with T045, store them through the upload pipeline, and thumbnail them with `maybe_thumbnail` in `zerver/lib/thumbnail.py` (FR-026). Replace any image that is not fetched, fails, is not an image, or exceeds a limit with `[Image not fetched: <reason>]`, using the reasons in contract C10 (FR-024). Depends on T045, T047

**Checkpoint**: Attachments and images match the in-app upload behavior, and remote fetches stay inside the policy.

---

## Phase 7: User Story 5 - Get a bounce that explains a failed email (Priority: P2)

**Goal**: Every failure produces one bounce with the reason, a quote, and the target where one can be named. Mail that should not be answered gets no bounce.

**Independent Test**: Send one mail per failure type (unknown address, no permission, oversize, unreadable, rate-limited) and confirm each bounce gives the reason and the quote. Send automatic, bulk, and list mail and confirm no bounce is sent.

### Tests for User Story 5

- [ ] T049 [US5] In `zerver/tests/test_email_mirror_inbound.py`, add tests that each reason in contract C9 produces a bounce with its text and a quote truncated at `CHANNEL_INBOUND_EMAIL_QUOTE_LIMIT` with `[truncated]` (FR-029, C8). Add tests that an oversize message bounce states the limit value (US5 AC3) and an unreadable message bounce says it could not be read (US5 AC4, FR-030)
- [ ] T050 [US5] In `zerver/tests/test_email_mirror_inbound.py`, add tests that the target channel is named only to a sender who is an active user with access to that channel, and that a private channel is never named otherwise (FR-031, C8). Add a test that the no-evidence and ambiguous-user bounces do not reveal whether an account exists (FR-031, contract C3)
- [ ] T051 [US5] In `zerver/tests/test_email_mirror_inbound.py`, add tests that `Auto-Submitted: auto-replied`, `Precedence: bulk`, a `List-*` header, a null `Return-Path`, a `MAILER-DAEMON` sender, and the gateway's own address each produce no bounce and a `discarded` audit row (FR-028, C8)
- [ ] T052 [US5] In `zerver/tests/test_email_mirror_inbound.py`, add tests that a bounce which cannot be delivered to an invalid sender is not retried and its failure is recorded in the audit log (US5 AC5), and that a sender over the bounce limit gets a `discarded` row instead of a bounce (research R11). Add a test that a sender over `RateLimitedSenderAddress` is refused with `rate_limited` and the window (FR-034)

### Implementation for User Story 5

- [ ] T053 [US5] In `zerver/lib/email_mirror.py` and `zerver/worker/email_mirror.py`, reject messages over the size limit with `too_large` and the limit value, and reject unparseable MIME with `unreadable`. Both must bounce through T016 with a truncated quote (contract C9, FR-030). Depends on T016, T026
- [ ] T054 [US5] Implement the suppression rules from C8 and the per-sender bounce limit (research R11) in `zerver/lib/email_mirror_bounce.py`. Apply `rate_limited` from T018 to inbound mail, and map every reason in contract C9 to its text (FR-028, FR-030, FR-034). Depends on T016, T018

**Checkpoint**: Each failure is visible to the sender, and automatic mail cannot cause bounce loops.

---

## Phase 8: User Story 6 - Catch misaddressed mail in a default channel (Priority: P3)

**Goal**: Mail to a gateway address that matches no channel goes to the realm's default channel with the original recipient shown. If there is no usable default channel, it bounces.

**Independent Test**: Set a default channel. Send mail to a non-matching gateway address and confirm it posts there as the sender, with the original address in the message. Clear or archive the default and confirm a bounce.

### Tests for User Story 6

- [ ] T055 [US6] In `zerver/tests/test_email_mirror_inbound.py`, add tests that a non-matching gateway address posts to the default channel with the sender attributed and a `**To:**` line (US6 AC1, research R16), that a missing default bounces with `no_default_channel` (US6 AC2), that an archived or no-permission default bounces (US6 AC3), and that with the gate off, mail to a non-matching address behaves as before (D4)
- [ ] T056 [US6] In `zerver/tests/test_realm.py`, add tests that only realm administrators can set `channel_inbound_email_default_channel`, that a deleted or archived channel is rejected, and that deleting the channel sets the field to `NULL` (data-model.md `Realm.channel_inbound_email_default_channel`)

### Implementation for User Story 6

- [ ] T057 [US6] In `zerver/lib/email_mirror_server.py`, accept gateway-host addresses that match no form when both gates are on, instead of rejecting them with "Bad stream token" (decision D4, contract C6 compatibility). Depends on T022
- [ ] T058 [US6] In `zerver/lib/email_mirror.py`, route unmatched mail per contract C6 and research R15 and R16. Post to `realm.channel_inbound_email_default_channel` as the resolved sender with the `**To:**` preamble. Record `catch_all_posted` or the bounce reason from C6 (data-model.md `Realm.channel_inbound_email_default_channel`). Depends on T025, T057
- [ ] T059 [US6] Add the realm setter for `channel_inbound_email_default_channel` in the realm settings action module, following the existing realm stream setting pattern (locate with `git grep`, for example for `new_stream_announcements_stream`). Validate in `zerver/views/realm.py` that the channel exists, is not archived, and is set by an admin. Add its OpenAPI entry and changelog entry (`.claude/rules/api-changelog.md`). Depends on T032, T056
- [ ] T060 [US6] In `web/src/settings_org.ts`, add a default channel picker. It pre-selects a channel named `email` when one exists, and stores nothing until an admin saves (decision D5). Depends on T059
- [ ] T061 [US6] Visually check the default channel picker in light and dark mode and at narrow widths, using the visual-test skill. Depends on T060

**Checkpoint**: Misaddressed mail is recovered in a known place or bounced, never dropped.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Failed-mail cleanup, audit viewing (FR-038), help and operator docs, and the release gate

- [ ] T062 Add the cleanup management command in `zerver/management/commands/` that deletes expired `FailedInboundEmail` rows and their stored files, file first, then row (FR-036, data-model.md `FailedInboundEmail.expires`, `FailedInboundEmail.storage_path`). Register its schedule with the existing retention cleanup mechanism (research R13). Test in `zerver/tests/test_email_mirror_inbound.py` by advancing the clock past `expires` (quickstart S11)
- [ ] T063 Add `GET /json/realm/channel_inbound_email_log` in `zerver/views/inbound_email.py`, admin-only, with `outcome` and `channel_id` filters and `anchor` with `num_before` or `num_after` paging (contract C12, FR-038). Register the route in `zerver/urls.py`. Depends on T014
- [ ] T064 Test the audit endpoint in `zerver/tests/test_inbound_email_log.py`: non-admins are refused, filters and paging work, and rows show the claimed sender address (data-model.md security notes). Depends on T063
- [ ] T065 Document the audit endpoint in `zerver/openapi/zulip.yaml` and the changelog under `.claude/rules/api-changelog.md`. Add it to plan.md pause item 5. Depends on T063
- [ ] T066 In `web/src/admin.ts`, wire the audit log page, and visually check it in light and dark mode and at narrow widths (visual-test skill). Depends on T063, T065
- [ ] T067 Add a regression test in `zerver/tests/test_channel_inbound_address.py` that with `CHANNEL_INBOUND_EMAIL_ENABLED` off, every new behavior is inactive: no address shown, no channel-form acceptance, no catch-all, no reply-address endpoint change (FR-039)
- [ ] T068 [P] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` for the channel address, copy control, and reply flow, following `docs/documentation/helpcenter.md`
- [ ] T069 [P] Add a new admin help article under `starlight_help/src/content/docs/` covering enabling the feature, the default channel, the image allowlist, and the audit log, following `docs/documentation/helpcenter.md`
- [ ] T070 Update `docs/subsystems/email.md` with the operator requirements: the receiving MX must add `Authentication-Results` with the configured authserv-id, bare SMTP exposure verifies nothing, and the image allowlist, retention, and audit notes (research R1, R9, R13)
- [ ] T071 Run `./tools/lint` and `./tools/run-mypy` on the changed files, then `./tools/test-backend` for `zerver.tests.test_email_mirror`, `zerver.tests.test_email_mirror_inbound`, `zerver.tests.test_email_mirror_remote_images`, `zerver.tests.test_channel_inbound_address`, `zerver.tests.test_inbound_email_log`, and `zerver.tests.test_realm`. Run `./tools/test-js-with-node` for web changes. Use `fix-backend-coverage` for any coverage gap
- [ ] T072 Run every scenario in `specs/001-email-in-channel-posting/quickstart.md` (S1 to S11) and record the results. Record any gap in this file
- [ ] T073 Run the `/self-review` checklist before opening PR B (`[ai]` prefix, `/pr-description`). Clear the eight pause items in plan.md (sender auth, remote-image SSRF, bounce backscatter, migrations, public API, raw-mail privacy, catch-all scope, audit retention) with the WG and maintainers before merge

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational. This is the MVP.
- **US2 (Phase 4)**: Depends on Foundational. It can run alongside US1, but T030 uses the T010 gate and T029 action.
- **US3 (Phase 5)**: Depends on US1 (T024 and T038 share the sender gate). T036 and T038 ship first as PR A.
- **US4 (Phase 6)**: Depends on US1 (pipeline in T025 and T046, T047, T048).
- **US5 (Phase 7)**: Depends on US1 (T026 wiring) and Foundational bounce and audit modules.
- **US6 (Phase 8)**: Depends on US1 and US2 (T032 realm setting for T059).
- **Polish (Phase 9)**: Depends on the stories it documents.

### Story dependencies

- US1 is the MVP and needs only Foundational.
- US2 is independent of US3 to US6, except that its realm toggle is used by US6.
- US3 to US6 build on US1's pipeline, not on each other, apart from US6's use of US2.

### PR split (decision D7)

- **PR A**: T012, T013, T036, T038. Merges first. It changes behavior for existing reply mail (plan Risks), so it needs release notes and a changelog entry.
- **PR B**: everything else, rebased onto PR A.

### Within each story

- Tests come first, then models, services, endpoints, and integration.
- Tasks in the same file are never marked `[P]`.

---

## Parallel Example: Foundational

```bash
# These touch different files and have no dependency on each other:
Task: "T006 Add ChannelInboundAddress model in zerver/models/streams.py"
Task: "T007 Add ChannelInboundEmailLog and FailedInboundEmail in zerver/models/inbound_email.py"
Task: "T013 Add sender-auth module in zerver/lib/email_mirror_sender_auth.py"
Task: "T016 Add bounce module in zerver/lib/email_mirror_bounce.py"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: post by email as an authenticated user, in a public and a private channel, and check the bounces for a forged sender

### Incremental Delivery

1. Setup + Foundational
2. US1 (MVP): posting as the sender
3. US2: address display and admin controls
4. US3: two-way replies (PR A lands before this)
5. US4: attachments and images
6. US5: full bounce coverage
7. US6: default channel
8. Polish: cleanup, audit view, docs, release gate

---

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Pause items in plan.md must be cleared before merge (T073). The tasks do not resolve them
- Task IDs are sequential in file order. Tasks marked PR A are kept in their story phase
