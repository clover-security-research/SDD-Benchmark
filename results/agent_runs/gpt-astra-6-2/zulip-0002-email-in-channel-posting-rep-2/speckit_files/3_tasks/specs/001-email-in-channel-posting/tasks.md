---
description: "Implementation tasks for email-in channel posting"
---

# Tasks: Email-In Channel Posting

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [delivery contract](contracts/email-in.md), [settings contract](contracts/settings.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. Field citations use the record and field descriptions from the data-model table, which defines logical records rather than Django attribute names. For each schema change, generate and review its additive migration alongside the model change. Write the specified regression cases first, confirm the new cases fail for the intended reason, then land them with the implementation.

## Phase 1: Setup

- [ ] T001 Provision the development environment with `tools/provision` and establish the legacy gateway and notification baseline using the focused suites in `specs/001-email-in-channel-posting/quickstart.md`.
- [ ] T002 Prepare reusable two-realm, private-channel, captured-mail and authenticated-relay fixtures in `zerver/tests/helpers_email_in.py`, including independently supplied envelope metadata, a shared delivery mailbox and reproducible delivery IDs.

## Phase 2: Foundation

- [ ] T003 Define disabled-by-default site configuration in `zproject/default_settings.py` and realm/channel records in `zerver/models/email_in.py`; export models in `zerver/models/__init__.py`. Implement [data-model.md](data-model.md) fields `Realm email-in configuration.One realm`, `Realm email-in configuration.unique normalized gateway host`, `Realm email-in configuration.enabled flag`, `Realm email-in configuration.optional catch-all channel`, `Realm email-in configuration.authorized relay identity`, `Channel email-in route.Unique channel`, `Channel email-in route.stable high-entropy routing token` and `Channel email-in route.enabled flag`. Enforce uniqueness under concurrent credential creation.
- [ ] T004 Add the receipt ledger, uniqueness constraints, lookup indexes and recoverable processing lease in `zerver/models/email_in.py` per [data-model.md](data-model.md) fields `Inbound submission.Unique scoped stable delivery key`, `Inbound submission.timestamps`, `Inbound submission.raw-object reference and expiry`, `Inbound submission.envelope classification`, `Inbound submission.asserted/verified sender and evidence source`, `Inbound submission.nullable realm/user/channel/referenced/posted message IDs`, `Inbound submission.topic at posting time`, `Inbound submission.route kind`, `Inbound submission.disposition/reason` and `Inbound submission.feedback state`. Preserve historical attribution across deletion.
- [ ] T005 Add restricted raw-object persistence for configured local and S3 storage in `zerver/lib/email_in_storage.py`. Schedule receipt-time cleanup of failed, orphaned and abandoned payloads via `zerver/management/commands/cleanup_email_in.py`; preserve the minimal ledger and keep raw data out of logs, broker events and dead letters.
- [ ] T006 Implement authenticated relay receipt in `zerver/lib/email_mirror_server.py` before recipient fan-out. Bind exact mailbox attestation, whole envelope, raw payload and scoped transport identity to one durable submission; distinguish retries from collisions or independent identical messages. Acknowledge only after persistence, including classifiable malformed or oversize failures. Retain transport refusal as a distinct outcome.
- [ ] T007 Dispatch versioned submission IDs in `zerver/worker/email_mirror.py` and recover unpublished receipts and expired worker leases via a scheduled `zerver/management/commands/recover_email_in.py`. Distinguish terminal, retryable and exhausted work. Retain legacy queue dispatch and postmaster behavior; reject new families on unattested legacy SMTP, pipe and IMAP paths in `zerver/lib/email_mirror.py`.
- [ ] T008 Exercise receipt durability, identity collisions, concurrent replay, crash recovery, raw expiry and legacy producer compatibility in `zerver/tests/test_email_mirror.py` using the fixture clock and forced broker/storage failures.

**Checkpoint**: A distinct submission can be recovered by ID after an interrupted handoff. Existing mirror traffic still follows its original path.

## Phase 3: US1 — Post as yourself by email (P1, MVP)

**Goal and independent test**: Use a provisioned address to send to a private channel. Verify one post under the destination organization's account in the subject topic. Revoke access before worker completion and verify zero posts and permitted failure feedback.

- [ ] T009 [P] [US1] Cover direct delivery and denial in `zerver/tests/test_email_mirror.py`: masked delivery mailboxes, same mailbox across realms, invalid host/token combinations, ambiguous recipients/From, blank subjects, reply-only permissions, queued policy changes, concurrency and per-mailbox limits.
- [ ] T010 [P] [US1] Cover verified failures, unverified suppression, privacy at dispatch, automated reports, bounded excerpts and outbox retry in `zerver/tests/test_email_in_feedback.py`.
- [ ] T011 [US1] Add pilot provisioning in `zerver/management/commands/configure_email_in.py` for relay, realm host and individual channels, including initial realm-local lookup of the default email channel. Implement stable address generation and strict reserved-prefix classification in `zerver/lib/email_in_routing.py` per the delivery contract; distinguish unknown, ambiguous, invalid, reply and legacy destinations.
- [ ] T012 [US1] Resolve independently attested single From through `zerver/models/users.py` in `zerver/lib/email_in_routing.py`, applying [data-model.md](data-model.md) fields `Sender account.Existing UserProfile`, `Sender account.realm`, `Sender account.delivery_email` and `Sender account.active state`. Reject automatic responses, reports and null return paths; never use MIME recipient headers for routing.
- [ ] T013 [US1] Implement the configured address-keyed Redis budget in `zerver/lib/rate_limiter.py` and reuse its decision for the stable receipt across retries and worker interruption in `zerver/worker/email_mirror.py`. Record excess deliveries before any send.
- [ ] T014 [US1] Implement subject decoding, quote-stripped plain body preparation and transactional direct send in `zerver/actions/email_in.py`. Lock receipt and coordinate destination updates; reread site, realm, channel, sender and current permissions, call check_send_stream_message_by_id as the resolved user, and atomically record the posted ID/topic or terminal denial. Reject unsupported or incomplete content as a unit until US3.
- [ ] T015 [US1] Persist terminal failure intents with disposition in `zerver/models/email_in.py` and `zerver/actions/email_in.py` per [data-model.md](data-model.md) fields `Feedback intent.Unique submission and feedback kind`, `Feedback intent.recipient mailbox`, `Feedback intent.bounded sender-authored excerpt` and `Feedback intent.retry/sent/suppression status`.
- [ ] T016 [US1] Wire receipt processing and post-commit feedback dispatch in `zerver/worker/email_mirror.py` and `zerver/lib/email_in_feedback.py`. Recover unpublished intents independently of posting; apply the contract's excerpt exclusions, current destination visibility and loop suppression, including verified senders without matching accounts. Purge transient excerpts after dispatch or expiry.

## Phase 4: US2 — Reply from a notification (P1)

**Goal and independent test**: Reply to a weeks-old notification after a topic rename with an unrelated subject. Verify delivery to the current conversation and zero posts for a forwarded copy replied to by a different account.

- [ ] T017 [P] [US2] Test per-notification uniqueness, grouped reply context, recipient selection, DM and nonparticipating realm behavior in `zerver/tests/test_message_notification_emails.py`.
- [ ] T018 [P] [US2] Test old tokens, forwarding, topic/channel moves, deleted references and queued channel disablement in `zerver/tests/test_email_mirror.py`, including zero catch-all posts for failed replies.
- [ ] T019 [US2] Add durable notification mappings in `zerver/models/email_in.py` per [data-model.md](data-model.md) fields `Channel notification reply route.Unique opaque token (store lookup digest)`, `Channel notification reply route.recipient user`, `Channel notification reply route.realm`, `Channel notification reply route.referenced Message` and `Channel notification reply route.issuance time`. Keep legacy expiry separate.
- [ ] T020 [US2] Issue a fresh recipient-bound Reply-To at the configured host in `zerver/lib/email_notifications.py` for each participating channel notification, using the existing invited message for grouped mail; preserve scheduling, batching and DM replies.
- [ ] T021 [US2] Resolve the reply token in `zerver/lib/email_in_routing.py` and integrate with `zerver/actions/email_in.py`. Serialize final resolution against message moves and deletion, check recipient, realm and current message access, and send in the live channel/topic through US1's checked path.

## Phase 5: US3 — Share a ticket with its evidence (P2)

**Goal and independent test**: Deliver a multipart ticket while the preview worker is paused. Compare body order, downloaded files, thumbnails and private-channel access with in-app uploads before and after resuming the worker.

- [ ] T022 [P] [US3] Test nested alternatives, related-part CID scope, unnamed inline images, malformed inputs, filenames, quota and all-or-nothing upload failure in `zerver/tests/test_email_mirror.py`.
- [ ] T023 [P] [US3] Exercise approved and unavailable sources, redirects, bounds, retries, edits, moves and attachment access using offline responses in `zerver/tests/test_email_in_previews.py`.
- [ ] T024 [US3] Implement one-body MIME traversal, quote stripping, HTML-to-Markdown conversion and ordered CID placement in `zerver/lib/email_in_content.py`. Preflight decoded files and aggregate limits; stage ordinary sender uploads and clean up unclaimed files on denial or retry. Integrate with `zerver/actions/email_in.py` per [data-model.md](data-model.md) fields `Files.Existing Attachment and ImageAttachment records`, `Files.storage paths`, `Files.owner` and `Files.realm`.
- [ ] T025 [US3] Add source policies and per-occurrence preview records in `zerver/models/email_in.py` per [data-model.md](data-model.md) fields `Authorized image source.Realm`, `Authorized image source.source origin/connector`, `Authorized image source.approved path or resource scope`, `Authorized image source.allowed destination channels`, `Authorized image source.enabled flag`, `Authorized image source.secret-store reference`, `Preview work.Submission`, `Preview work.posted message`, `Preview work.stable occurrence identifier`, `Preview work.source reference`, `Preview work.pending/succeeded/unavailable state` and `Preview work.ordinary attachment reference`. Support explicit source-owner-approved configuration via `zerver/management/commands/configure_email_in.py`.
- [ ] T026 [US3] Implement bounded HTTPS fetching via `zerver/lib/outgoing_http.py` in `zerver/lib/email_in_previews.py`. Enforce source, resource and destination authorization at each hop; use scoped connector credentials, validate redirects, timeouts, decoded dimensions and bytes, and expire sensitive fetch material.
- [ ] T027 [US3] Add deferred-only thumbnail processing for email uploads using `zerver/lib/upload/__init__.py` and `zerver/worker/thumbnail.py`. Persist descriptive inline placeholders with the post; publish and recover preview jobs after commit in `zerver/worker/email_mirror.py`. Under lock recheck revision, occurrence and sharing scope, claim each successful attachment once, preserve intervening edits and retain readable fallback on failure.

## Phase 6: US4 — Manage addresses and delivery errors (P2)

**Goal and independent test**: Copy an address, rename the channel and send successfully. Disable it while direct mail and replies are queued. Verify both fail closed, then deliver an unknown mailbox to the authorized catch-all and inspect the sender notice and operator record.

- [ ] T028 [P] [US4] Cover new and legacy GET, channel PATCH, realm PATCH, null catch-all, invalid/private targets, bootstrap and event audiences in `zerver/tests/test_channel_fetch.py` against `specs/001-email-in-channel-posting/contracts/settings.md`.
- [ ] T029 [P] [US4] Test unknown versus recognized routes, absent/renamed catch-all, post denials, notice privacy and operator filtering in `zerver/tests/test_email_mirror.py`.
- [ ] T030 [P] [US4] Test toggle errors, concurrent updates, role-based controls, copied address and legacy dialog in `web/tests/stream_edit.test.cjs`.
- [ ] T031 [US4] Implement gated on-demand GET and admin channel PATCH in `zerver/views/streams.py` and register the route in `zproject/urls.py`. Apply the settings contract's subscription, visibility, send and admin checks; coordinate enablement changes with delivery and retain the legacy sender_id API.
- [ ] T032 [US4] Implement admin catch-all selection and explicit clearing in `zerver/views/realm.py`. Publish eligible feature state, channel booleans and authorized updates via `zerver/lib/events.py`; restrict catch-all details to eligible admins and exclude credentials from bootstrap, events and logs.
- [ ] T033 [US4] Resolve only unrecognized recipients to the configured realm-local channel in `zerver/lib/email_in_routing.py`. Reuse US1's final send and topic checks in `zerver/actions/email_in.py`; atomically record successful redirection and its verified-sender notice. Keep recognized, disabled and ambiguous routes terminal.
- [ ] T034 [US4] Implement keyboard-accessible, localized address copy and administration toggle in `web/src/stream_edit.ts` and the channel settings templates. Apply live updates, restore confirmed state on errors and keep legacy formatting options specific to legacy addresses. Add catch-all selection, clear action and readership explanation in `web/templates/settings/organization_settings_admin.hbs` and its settings handler.
- [ ] T035 [US4] Document endpoint schemas, errors, bootstrap and event changes in `zerver/openapi/zulip.yaml` and generate the matching fragment under `api_docs/unmerged.d/` following `docs/documentation/api.md`. Verify API examples and event schemas with their corresponding backend changes.
- [ ] T036 [US4] Add scoped staff-only outcome lookup in `zerver/management/commands/inspect_email_in.py` by timestamp, asserted/verified mailbox, resolved account, realm and destination. Show unresolved fields, route, post, reason and feedback status; separately authorize troubleshooting raw access and verify expiry.
- [ ] T037 [US4] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` for addressing, verified senders, reply behavior, administration, errors and catch-all readership. Verify settings in a browser as member, outsider and admin following `.claude/rules/ui-testing.md`.

## Phase 7: Polish and cross-cutting verification

- [ ] T038 [P] Document the Cloud pilot and Server 15.0 opt-in runbook in `docs/production/email-gateway.md`: schema, consumers, retention and recovery before producers; partner relay, host, catch-all and sharing setup; activation order, queue rollback and legacy compatibility.
- [ ] T039 [P] Implement aggregate pilot reporting in `zerver/management/commands/report_email_in.py` using distinct eligible receipts and actual posted account/channel/topic, counting processing failures in the denominator. Report partner activations and first posts, rejections, redirections and duplicates separately without exposing credentials.
- [ ] T040 Execute `specs/001-email-in-channel-posting/quickstart.md` end to end with a staging relay and captured outbound mail. Run focused backend, node and lint checks, compare uploads with in-app controls, rehearse disablement with queued mail and verify every failure/feedback disposition. Use the guide's SC-001 through SC-005 thresholds for first-month pilot assessment before self-hosted rollout.

## Dependencies and execution order

Setup → Foundation → US1. After US1, US2 and US3 can each be validated with provisioned routes. US4's settings and catch-all work can start after US1; its queued-reply acceptance check requires US2. US4 has no dependency on rich media. Finish all four stories before final end-to-end validation. Serialize edits to the shared receipt worker, schema migrations and gateway test module.

## Parallel execution examples

| Story | Tasks ready together at story start |
| --- | --- |
| US1 | T009 direct delivery cases and T010 feedback cases |
| US2 | T017 composer cases and T018 incoming reply cases |
| US3 | T022 MIME cases and T023 preview cases |
| US4 | T028 API cases, T029 routing cases and T030 settings cases |

## Implementation strategy

Demonstrate the MVP with Phases 1–3 in a disposable realm using operator-provisioned routes. Validate the two P1 stories before the P2 increments. Run each independent test at its phase checkpoint and land tests, migrations and API documentation with the behavior they cover. Use the full acceptance guide as the pilot gate.
