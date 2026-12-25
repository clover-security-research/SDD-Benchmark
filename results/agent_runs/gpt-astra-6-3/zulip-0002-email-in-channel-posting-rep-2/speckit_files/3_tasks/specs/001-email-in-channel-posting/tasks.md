# Tasks: Email-In Channel Posting

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [contracts/email-in.md](contracts/email-in.md) and [quickstart.md](quickstart.md). Paths are repository-relative except design links. [P] marks independent work within a ready group. Field identifiers below use snake_case for the prose fields in each [data-model.md](data-model.md) row.

## Phase 1: Setup

Prepare an isolated environment with no external mail delivery.

- [ ] T001 [P] Provision the local services in `specs/001-email-in-channel-posting/quickstart.md` and capture baseline legacy channel, DM and notification behavior with the flag off.
- [ ] T002 [P] Define disabled EMAIL_IN_ENABLED, trusted relay, private storage, retention, retry, MIME, sender and feedback budgets and per-realm image proxy settings in `zproject/default_settings.py`.

## Phase 2: Foundational prerequisites

Block all stories until intake, recovery and safe denial work. Bring feedback forward because US1 requires a denial.

- [ ] T003 [P] Cover authenticated relay fields, forged headers, ambiguous envelopes, durable acknowledgement, concurrent retries and expired leases in `zerver/tests/test_email_in_gateway.py`.
- [ ] T004 [P] Cover expiry, failed deletion, scoped inspection, event redaction and feedback suppression, deduplication and uncertain dispatch in `zerver/tests/test_email_in_privacy.py`.
- [ ] T005 Define route and review policy relations with indexed lookups and safe deletion behavior in `zerver/models/email_in.py`. Follow [data-model.md](data-model.md) for `ChannelEmailRoute.stream`, `ChannelEmailRoute.token`, `ChannelEmailRoute.enabled`. Follow [data-model.md](data-model.md) for `RealmEmailPolicy.realm`, `RealmEmailPolicy.gateway_host`, `RealmEmailPolicy.review_mode`, `RealmEmailPolicy.review_stream_id`.
- [ ] T006 Define durable receipts and private storage metadata in `zerver/models/email_in.py`, preserving links safely across object deletion. Follow [data-model.md](data-model.md) for `InboundDelivery.relay_id`, `InboundDelivery.delivery_id`, `InboundDelivery.received_at`, `InboundDelivery.realm`, `InboundDelivery.sender_mailbox`, `InboundDelivery.verification_status`, `InboundDelivery.account_id`, `InboundDelivery.destination_id`, `InboundDelivery.route_kind`, `InboundDelivery.reply_reference`, `InboundDelivery.state`, `InboundDelivery.reason`, `InboundDelivery.lease_expiry`, `InboundDelivery.attempt_count`, `InboundDelivery.posted_message_id`, `InboundDelivery.unknown_alias`. Follow [data-model.md](data-model.md) for `InboundRawMail.delivery`, `InboundRawMail.object_key`, `InboundRawMail.expires_at`.
- [ ] T007 Define staging, audit and feedback records in `zerver/models/email_in.py`. Follow [data-model.md](data-model.md) for `InboundFile.delivery`, `InboundFile.part_id`, `InboundFile.placeholder_id`, `InboundFile.attachment`, `InboundFile.state`. Follow [data-model.md](data-model.md) for `InboundEvent.delivery_id`, `InboundEvent.timestamp`, `InboundEvent.event_type`, `InboundEvent.reason_code`, `InboundEvent.sender_address`, `InboundEvent.account`, `InboundEvent.realm`, `InboundEvent.target_id`. Follow [data-model.md](data-model.md) for `InboundFeedback.delivery`, `InboundFeedback.status`, `InboundFeedback.reason`, `InboundFeedback.timestamps`.
- [ ] T008 Export models in `zerver/models/__init__.py`, generate additive migrations via `manage.py makemigrations zerver` under `zerver/migrations/` and verify upgrade and deletion semantics.
- [ ] T009 [P] Provision addresses on creation in `zerver/actions/streams.py` and batch backfill existing public and private channels idempotently in `zerver/management/commands/backfill_email_in.py`.
- [ ] T010 [P] Implement host ownership and review configuration per contract in `zerver/management/commands/configure_email_in.py`, including default binding and deletion handling in `zerver/models/email_in.py`.
- [ ] T011 [P] Implement private envelope and MIME writes, expiry checks and audited realm-scoped troubleshooting reads in `zerver/lib/email_in_storage.py` and scheduled retrying purge with overdue alerts in `zerver/management/commands/purge_email_in.py`.
- [ ] T012 [P] Implement redacted append-only outcome recording and feedback creation in `zerver/lib/email_in_outcomes.py`, including unavailable snapshots and permanent failure transitions.
- [ ] T013 Dispatch through the outbound queue in `zerver/worker/email_in_feedback.py` using receipt deduplication and reconciliation, current visibility checks, contract excerpt filtering, automated headers, loop suppression and separate Redis budget. Audit bounces and suppressions.
- [ ] T014 Implement authenticated local intake in `zerver/lib/email_mirror_server.py` with assertion stripping, stable key insertion, durable raw persistence, retry on storage failure and post-commit versioned ID enqueue. Keep unresolved receipts restricted.
- [ ] T015 Reserve new hosts, isolate polling and retire enabled-realm legacy channel routes including old replies in `zerver/lib/email_mirror.py` while preserving legacy DMs and flag-off behavior.
- [ ] T016 Implement locked claims, terminal replay protection, bounded retries and expiry failure in `zerver/worker/email_mirror.py` and scheduled missing-job and lease recovery in `zerver/management/commands/recover_email_in.py`. Reject disabled queued work without legacy replay.

## Phase 3: US1 – Post under my own name (P1, MVP)

Goal is correct direct publication. Independently enable a fixture route and replay Launch date from a two-realm member. Expect one local post, a denial for read-only mail and silence for forged mail.

- [ ] T017 [P] [US1] Cover direct contract and mailbox ambiguity, invalid tokens, cross-realm isolation, topic limits, rate sharing, commit interruption and permission races in `zerver/tests/test_email_in.py`.
- [ ] T018 [P] [US1] Cover empty, file-only, denied, oversized and aggregate over-quota mail and abandoned staging in `zerver/tests/test_email_in_files.py`.
- [ ] T019 [US1] Resolve one trusted host and recipient before matching a single normalized verified From to one active delivery_email in `zerver/lib/email_in.py`. Charge once per receipt across realms via atomic Redis admission and validate direct ID, realm and constant-time token match.
- [ ] T020 [US1] Extract bounded plain content and decoded files without side effects in `zerver/lib/email_mirror.py`. Apply strip_from_subject, ordinary empty and long topic rules and rendered length checks in `zerver/lib/email_in.py`.
- [ ] T021 [US1] Preflight access, posting, topic creation, upload policy and quotas in `zerver/lib/email_in.py`. Stage private uploads outside the send transaction via `zerver/lib/upload/__init__.py`, preserving names and file-only links. Sweep abandoned files after checking claims in `zerver/management/commands/purge_email_in.py`.
- [ ] T022 [US1] Wire `zerver/worker/email_mirror.py` to a shared publisher in `zerver/lib/email_in.py`. Lock receipt and route, revalidate lease, flag, live author, destination and all permissions, call check_send_stream_message_by_id as author with gateway client and commit message link, claims and event atomically. Route failures to cleanup and feedback.

## Phase 4: US2 – Manage channel addresses (P1)

Goal is manager control. Independently copy public and private addresses, rename, reload and disable one mid-delivery. Verify stability, continued delivery elsewhere and outsider denial.

- [ ] T023 [P] [US2] Test GET and PATCH contract, strict parameters, idempotence, no-store, revoked management, feature availability and indistinguishable errors in `zerver/tests/test_email_in_settings.py`.
- [ ] T024 [P] [US2] Test refresh, copy, toggle, stale response clearing and legacy UI in `web/tests/stream_edit.test.cjs`.
- [ ] T025 [US2] Register API and web JSON routes in `zproject/urls.py` and implement both operations in `zerver/views/streams.py` with access_stream_by_id and current can_administer_channel_group checks. Guard legacy address access and exclude secrets from logs and bulk events.
- [ ] T026 [US2] Document both endpoints and legacy availability in `zerver/openapi/zulip.yaml` and `api_docs/email-in.md`. Run `tools/create-api-changelog` and use its generated `api_docs/unmerged.d/` entry and matching feature-level placeholder.
- [ ] T027 [US2] Implement translated manager panel in `web/templates/stream_settings/email_in.hbs` and `web/src/stream_edit.ts` with rights explanation, copy, toggle, refresh on open/change, denial clearing and flag-off legacy controls.
- [ ] T028 [US2] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` for enablement, sharing, identity and topic rules. Verify keyboard, translation, narrow layout and both themes per `.claude/rules/ui-testing.md`.

## Phase 5: US3 – Continue a conversation by email (P2)

Goal is persistent replies. Independently reply twice after raw expiry and a topic move with edited subjects. Expect two live-topic posts and none for forwarded or revoked access.

- [ ] T029 [P] [US3] Test distinct per-recipient Reply-To values, principal and last-message selection, disabled destinations, cadence and DM parity in `zerver/tests/test_email_notifications.py`.
- [ ] T030 [P] [US3] Test repeated old replies, moves, deletion, archival, lost history, disablement and failed routes without fallback in `zerver/tests/test_email_in_replies.py`.
- [ ] T031 [US3] Add the persistent reference model in `zerver/models/email_in.py`, export in `zerver/models/__init__.py` and migrate the receipt association under `zerver/migrations/`. Follow [data-model.md](data-model.md) for `ChannelReplyReference.digest`, `ChannelReplyReference.realm_id`, `ChannelReplyReference.intended_user_id`, `ChannelReplyReference.message_id`, `ChannelReplyReference.creation_time`.
- [ ] T032 [US3] Audit channel notification builders and centralize fresh reply address generation in `zerver/lib/email_notifications.py` using the contract selection rule and non-posting disabled address. Preserve recipients, scheduling and DMs.
- [ ] T033 [US3] Resolve digest and intended identity in `zerver/lib/email_in.py`, lock and reload the readable message at commit, ignore subject and authorize its live channel and topic through the shared publisher.

## Phase 6: US4 – Share ticket details and images (P2)

Goal is readable tickets with ordinary files and previews. Independently compare multipart and plain tickets with in-app downloads, CID placement, approved images, outsider access and unavailable markers.

- [ ] T034 [P] [US4] Test single alternative rendering, unsafe HTML, duplicate scoped CID, unchanged downloads and thumbnail parity in `zerver/tests/test_email_in_files.py`.
- [ ] T035 [P] [US4] Test controlled proxy redirects, enterprise isolation, timeouts, resource bounds, stale edits and revoked rights in `zerver/tests/test_email_in_images.py`.
- [ ] T036 [US4] Extend extraction in `zerver/lib/email_mirror.py` to prefer sanitized usable HTML converted to structured Markdown with plain fallback, preserve lists, paragraphs, emphasis and links, place scoped CID uploads once and append remaining files.
- [ ] T037 [US4] Render inert unavailable markers and enqueue only opaque IDs after commit in `zerver/lib/email_in.py`. Keep remote URLs exclusively in restricted source mail.
- [ ] T038 [US4] Implement credential-free filtering proxy retrieval in `zerver/lib/email_in_images.py` with connection-time scheme, origin, port and address checks on every hop, scoped enterprise exceptions and redirect, time, byte and dimension bounds. Fail closed without enforcement.
- [ ] T039 [US4] In `zerver/worker/email_in_images.py` read unexpired source, validate and upload as sender, recheck rights and unchanged message location/content, replace only matching markers via ordinary edits and `zerver/worker/thumbnail.py` processing. Clean unused files and preserve posted status on failure.

## Phase 7: US5 – Recover misdirected mail (P3)

Goal is safe review and recovery. Independently submit an ordinary unknown alias with review on and off. Expect one attributed review post or one safe explanation with a restricted audit trail.

- [ ] T040 [P] [US5] Test default, selected, renamed, deleted and disabled review channels, alias escaping, reserved exclusions and fallback permissions in `zerver/tests/test_email_in_review.py`.
- [ ] T041 [P] [US5] Verify all permanent failure classes, generic hidden targets, 500-character excerpt boundary, secret removal, suppression and operator isolation end to end in `zerver/tests/test_email_in_privacy.py`.
- [ ] T042 [US5] Classify only ordinary unknown aliases in `zerver/lib/email_in.py`, excluding legacy, malformed, reserved and failed routes. Resolve and recheck bound review policy, include escaped alias only in review and publish through identical gates with fallback outcome or shared denial.
- [ ] T043 [US5] Expose restricted event tracing and feedback reconciliation in `zerver/management/commands/inspect_email_in.py`. Implement distinct eligible receipt reconciliation with author, destination, duplicate, failure and separate fallback counts in `zerver/management/commands/report_email_in.py`.

## Phase 8: Polish & cross-cutting concerns

Release gate for all five stories.

- [ ] T044 [P] Complete reply, media, review and denial guidance in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`.
- [ ] T045 [P] Document relay provisioning, migrations, backfill, compatible workers, scheduled jobs, budgets, egress, operator review, legacy retirement, monitoring and rollback in `docs/production/email-gateway.md`.
- [ ] T046 Run all scenarios and commands in `specs/001-email-in-channel-posting/quickstart.md` plus all new backend modules. Verify both flag states, queued rollback, purge independence, no disclosure and paired file/image parity.
- [ ] T047 Rehearse SC-001–005 reporting with controlled fixtures against `specs/001-email-in-channel-posting/spec.md` and record the three-partner 30-day measurement and five-person usability procedure in `docs/production/email-gateway.md`. Keep live pilot results separate from staging evidence.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → polish is the recommended delivery order. US2, US3, US4 and US5 each depend directly on US1 and the foundation. Use fixture routes without US2. Serialize shared publisher edits and rerun disablement and fallback exclusions after integrating replies.

Within each phase write the listed tests first, then implement in order. Run relevant tests and lint before each coherent commit and include applicable documentation. In the foundation T009–T012 can proceed together after migration. Finish dispatch and intake before worker integration.

## Parallel examples by story

- US1 pairs T017 identity and routing tests with T018 file tests.
- US2 pairs T023 endpoint tests with T024 client tests.
- US3 pairs T029 notification tests with T030 delivery tests.
- US4 pairs T034 MIME tests with T035 proxy tests.
- US5 pairs T040 review tests with T041 privacy tests.

## Implementation strategy

Stop at US1 for the isolated MVP demonstration. Add manager controls for the P1 milestone, then conversations, media and recovery. Validate each independent scenario before advancing. Keep production disabled until all stages and operator checks pass. Schedule the Cloud pilot before Server 15.0.
