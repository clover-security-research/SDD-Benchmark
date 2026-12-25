---
description: "Implementation tasks for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/email-in.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. New modules named below are proposed locations. Field citations use the entity and field wording of the corresponding row in the data model. Within each phase, [P] identifies work on separate files that can proceed together once its prerequisites are complete. Write the specified acceptance tests before implementing the behavior and land each test with the code that makes it pass.

## Phase 1 — Setup

- [X] T001 In `zproject/default_settings.py` and `zproject/prod_settings_template.py` define disabled-by-default EMAIL_IN_ENABLED and operator settings for trusted relay identity, intake and decoded byte limits, sender window, retry deadline, private storage and raw retention. Keep legacy SMTP and IMAP settings independent.
- [X] T002 [P] Create synthetic relay submissions and two-realm fixtures in `zerver/tests/email_in_fixtures.py` following `specs/001-email-in-channel-posting/contracts/email-in.md`. Supply the envelope and verified mailbox independently of MIME, stable redelivery identifiers, two members, a guest, an integration account, private channels and an enabled recovery destination.

## Phase 2 — Foundation shared by all routes

- [X] T003 Define and register Django models in `zerver/models/email_in.py`, `zerver/models/streams.py` and `zerver/models/__init__.py`. Generate and review additive migrations with `manage.py` under `zerver/migrations/`. Implement [data-model.md](data-model.md) fields `Realm gateway.normalized gateway hostname`, `Realm gateway.realm`, `Realm gateway.pilot enablement`, `Realm gateway.recovery stream FK`, `Realm gateway.approved image-source references` and `Channel configuration.Stream enablement boolean`, `Channel configuration.persistent random token`. Implement race-safe lazy token creation and stable address derivation without migrating legacy tokens.
- [X] T004 In the same schema change in `zerver/models/email_in.py` implement [data-model.md](data-model.md) fields `Inbound delivery.Receipt ID`, `Inbound delivery.trusted ingress identity`, `Inbound delivery.normalized recipient key`, `Inbound delivery.realm`, `Inbound delivery.sender address`, `Inbound delivery.verification status`, `Inbound delivery.resolved user`, `Inbound delivery.addressed/original/current channel IDs`, `Inbound delivery.route kind`, `Inbound delivery.raw object reference`, `Inbound delivery.received and updated times`, `Inbound delivery.lease`, `Inbound delivery.attempts`, `Inbound delivery.status`, `Inbound delivery.reason`, `Inbound delivery.posted message ID`, `Delivery identity.realm/ingress namespace`, `Delivery identity.verified sender identity`, `Delivery identity.stable origin message key`, `Delivery identity.logical destination`, `Delivery identity.transport delivery ID`, `Delivery identity.envelope recipient` and `Delivery events and feedback.receipt ID`, `Delivery events and feedback.timestamp`, `Delivery events and feedback.route/decision`, `Delivery events and feedback.sender`, `Delivery events and feedback.resolved IDs`, `Delivery events and feedback.reason`, `Delivery events and feedback.feedback intent`, `Delivery events and feedback.intent ID`. Enforce canonical and provisional uniqueness, nullable unknowns and token-free audit keys per those rows.
- [X] T005 [P] Implement operator configuration in `zerver/management/commands/configure_email_in.py` for distinct realm hosts, independent rollout, validated recovery selection and approved image sources. Apply the initial #email binding and rename/deletion behavior from the Realm gateway row of [data-model.md](data-model.md).
- [X] T006 [P] Implement new-host intake in `zerver/lib/email_mirror_server.py` and `zerver/lib/email_in_intake.py`. Authenticate the configured relay connection, bind out-of-band assertions to each submission, stream with a byte cap, persist private raw data and commit the receipt before acknowledging. Persist bounded failure metadata for oversized mail. Publish receipt IDs after commit. Preserve legacy dispatch, postmaster handling and old worker payload decoding during mixed-version deployment.
- [X] T007 Implement lease acquisition, bounded backoff, terminal processing failure and stranded receipt requeue in `zerver/worker/email_in.py` and `zerver/management/commands/reconcile_email_in.py`. Schedule reconciliation and expiry using the deployment schedule in `puppet/zulip/`. Purge raw objects, partial spools and raw-bearing diagnostics including failed mail at the configured retention age while retaining token-free audit outcomes.
- [X] T008 Verify intake and lifecycle boundaries in `zerver/tests/test_email_in_intake.py` using the relay fixture. Cover unauthenticated submissions, header lookalikes, overlapping host names, duplicate envelopes, enqueue failure after commit, expired leases, seven-day cleanup and continued processing of legacy SMTP/IMAP and queued payloads.

## Phase 3 — US1: Participate as yourself (P1, MVP)

**Independent test.** Use a preconfigured enabled channel. Send the same subject from two permitted mailboxes, replay one submission concurrently and after a worker restart, and inspect the authors, topic and post count. Repeat with a guest and a private channel in the other realm.

- [X] T009 [P] [US1] Add direct-route contract and acceptance cases in `zerver/tests/test_email_in.py` for verified same-realm identity, ambiguous/inactive/missing accounts, guest rights, private access, stable channel/token pairing, subject normalization and every empty-topic policy. Reject disabled, archived and revoked destinations even after intake.
- [X] T010 [P] [US1] Add transactional concurrency tests in `zerver/tests/test_email_in_delivery.py` for duplicate submissions, interruption on either side of commit, and simultaneous distinct deliveries to different channels at the same sender limit. Assert one canonical outcome and rate charge per distinct admitted delivery.
- [X] T011 [US1] In `zerver/lib/email_in.py` classify reserved address forms before unassigned names, match the envelope host, stream ID and token, and match exactly one parsed From to the relay-verified active realm-local delivery mailbox. Return classified failures and record nullable resolved IDs. Preserve classified unassigned names for US5.
- [X] T012 [US1] In `zerver/lib/email_in.py` reconcile transport receipts to the scoped logical identity before charging or importing. Serialize configurable window admission by normalized verified sender across destinations, retain realm limits and persist the decision across retries.
- [X] T013 [US1] In `zerver/lib/email_in.py` and `zerver/worker/email_in.py` deliver plain text under the resolved user. Normalize the subject using existing email helpers. Lock the canonical receipt and affected rows in consistent order, reload gates, active identity, current channel access and topic policy, call the checked send path in `zerver/actions/message_send.py`, and atomically record the post ID, claims and terminal outcome. Return committed outcomes on replays.

## Phase 4 — US2: Manage channel addresses (P1)

**Independent test.** Enable a public and a private channel, copy both addresses as eligible participants, rename one channel, then disable it while mail is queued. Verify address stability, rejection for that channel and delivery to the other.

- [X] T014 [P] [US2] Cover PATCH and address GET success/error envelopes, initial state, availability and update events in `zerver/tests/test_email_in_settings.py`. Exercise admin, posting participant and unauthorized users, unavailable realms, concurrent first copy and absence of tokens from lists, logs and events.
- [X] T015 [P] [US2] Add controls and interaction tests in `web/tests/stream_edit.test.cjs` for availability, admin/participant visibility, copy confirmation, stale permissions and the existing Generate action.
- [X] T016 [US2] Extend `zerver/views/streams.py`, `zerver/actions/streams.py`, `zerver/lib/events.py` and `zproject/urls.py` with the contracted PATCH parameter and authenticated GET address route. Apply administration checks on update and current availability, channel access and posting rights on copy. Serialize enablement in initial state and updates, expose realm/deployment availability separately and preserve the legacy endpoint.
- [X] T017 [US2] Document settings, events, availability and copy responses in `zerver/openapi/zulip.yaml`; run `tools/create-api-changelog` and pair its generated entry in `api_docs/unmerged.d/` with matching OpenAPI change notes.
- [X] T018 [US2] Wire the server fields and events to translated toggle, copy, success and failure states in `web/src/stream_edit.ts` and `web/templates/stream_settings/stream_settings.hbs`. Retain Generate. Verify keyboard navigation, narrow layout, both themes and live permission changes using `.claude/skills/visual-test/SKILL.md`.

## Phase 5 — US3: Reply from an inbox (P2)

**Independent test.** Reply to an old notification after moving or renaming the conversation and editing the subject. Compare the intended user's reply with a forwarded reply, a deleted reference and a revoked membership.

- [X] T019 [P] [US3] Test Reply-To selection across eligible notification producers, grouped notifications, ambiguous digests, DMs and legacy replies in `zerver/tests/test_message_notification_emails.py` and `zerver/tests/test_email_notifications.py`.
- [X] T020 [P] [US3] Add reply-route tests to `zerver/tests/test_email_in_replies.py` covering age, repeated use for distinct replies, forwarding, moves during import, deleted messages, original/current enablement and visibility, current posting rights and edited subjects.
- [X] T021 [US3] Implement [data-model.md](data-model.md) fields `Notification reply.opaque token`, `Notification reply.intended UserProfile`, `Notification reply.realm`, `Notification reply.original stream ID`, `Notification reply.reference Message ID`, `Notification reply.notification creation time` in `zerver/models/email_in.py` with an additive migration. Centralize issuance in `zerver/lib/email_notifications.py` per eligible outgoing notification with a unique reference, preserving other producers' existing behavior.
- [X] T022 [US3] Resolve reserved reply tokens in `zerver/lib/email_in.py`, bind the verified user and realm, and deduplicate by reference and intended user. At commit lock and reload the reference and channels, check original access and current message visibility, check both channel gates and current posting rights, and send to the live topic regardless of subject. Fail privately for invalidated references.

## Phase 6 — US4: Read a ticket update with its files (P2)

**Independent test.** Send a multipart ticket with a PDF, repeated inline screenshot, approved hosted image and unavailable image. Compare bytes, placement, ownership, preview and private download access with an in-app upload. Replay and count uploads.

- [X] T023 [P] [US4] Exercise MIME alternatives, related scopes, encodings, text formatting, unnamed CID parts, limits, file-only/empty bodies, quota and interrupted staging in `zerver/tests/test_email_in_content.py`. Assert one post and one upload per distinct part across retries, including private-channel access and eventual thumbnails.
- [X] T024 [P] [US4] In `zerver/tests/test_email_in_images.py` verify public and explicitly approved enterprise fixtures, per-hop policy and credential scope, bounded downloads, isolated image failure and caption placement against the content contract.
- [X] T025 [US4] Implement [data-model.md](data-model.md) fields `Imported part.delivery`, `Imported part.part key`, `Imported part.staged path`, `Imported part.attachment FK`, `Imported part.status` in `zerver/models/email_in.py` with an additive migration. In `zerver/lib/email_in_content.py` persist intent before storage writes, reuse leased parts and upload under the author via `zerver/lib/upload/__init__.py`. Reconcile abandoned objects and unclaimed rows in `zerver/management/commands/reconcile_email_in.py` while preserving claimed files.
- [X] T026 [US4] Build MIME selection and scoped CID substitution in `zerver/lib/email_in_content.py` using `zerver/lib/markdown/from_html.py`. Preserve paragraphs, emphasis, links and image positions, append remaining files once, accept file-only mail and classify empty content and size/quota failures. Enforce raw, decoded, upload and quota limits.
- [X] T027 [US4] Implement bounded HTTPS import in `zerver/lib/email_in_images.py` using the configured egress infrastructure in `zerver/lib/outgoing_http.py`. Enforce destination policy at connect and every redirect, exact approved enterprise origin/path and source-specific credentials, image type, byte, timeout and redirect limits. Replace individual unavailable images in place.
- [X] T028 [US4] Integrate content preparation with `zerver/lib/email_in.py` after preliminary authorization and before final locks. Claim staged files with the checked send and receipt commit, allow the existing `zerver/worker/thumbnail.py` flow to finish after publication, and verify retries reuse prepared parts.

## Phase 7 — US5: Recover misaddressed mail (P3)

**Independent test.** Deliver an unassigned name and a damaged structured address to the same host. Inspect the fallback record, then send oversized mail and verify one bounded, private failure notice even after a relay retry.

- [X] T029 [P] [US5] Test recovery routing in `zerver/tests/test_email_in_recovery.py` for authorized unassigned names, missing/disabled/denied recovery, ambiguous hosts, reserved or legacy names and failed direct/reply deliveries. Assert the original author, topic, canonical stream identity and traceable fallback.
- [X] T030 [P] [US5] Test failure notices and restricted audit access in `zerver/tests/test_email_in_feedback.py` for all contract reason categories, visibility changes, missing verification, null return paths, automatic mail, delivery reports, redaction and retry after uncertain submission.
- [X] T031 [US5] In `zerver/lib/email_in.py` resolve only unassigned names on uniquely mapped hosts to the configured same-realm recovery stream. Record fallback and run the ordinary direct-delivery authorization, subject, import, admission and commit path.
- [X] T032 [US5] In `zerver/lib/email_in_feedback.py` and `zerver/worker/email_in.py` persist a single feedback intent on permanent rejection or exhausted processing retries. Submit idempotently by intent ID to the verified From mailbox, recheck target visibility and apply contract excerpt, redaction and loop-suppression rules. Record notice submission, suppression and transport failures without attachments or secrets.
- [X] T033 [US5] Implement restricted receipt/event lookup in `zerver/management/commands/inspect_email_in.py` by ID, time, sender and target. Show timestamps, route, outcomes, reasons and explicit unknowns. Gate and audit raw retrieval separately and handle expired raw storage.

## Phase 8 — Polish and release validation

- [X] T034 [P] Document relay trust, host mapping, private storage, reconciliation, expiry, approved egress provisioning, sender limits, receipt inspection and independent pilot switches/rollback in `docs/production/email-gateway.md`. Document the new channel and reply workflow alongside the legacy integration in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`.
- [X] T035 [P] Run the backend, node, visual and legacy compatibility checks in `specs/001-email-in-channel-posting/quickstart.md`, including new test modules, migration checks and `tools/lint` for changed files. Review intake trust, image egress and schema changes before activation.
- [ ] T036 Use `specs/001-email-in-channel-posting/quickstart.md` for staged release acceptance. Verify independent disablement stops pending and future posts while cleanup and legacy workers continue. Before expanding beyond the three independently enabled Cloud partners to Server 15.0, reconcile month-one distinct eligible receipts including processing failures, require ≥98% exactly-once correct posts, 100% supported file parity, zero unauthorized posts/private disclosures and one ordinary-client send-and-reply exercise per partner.

## Dependencies and parallel examples

Setup → foundation → US1. US2, US3 and US4 can each build on US1. US5 uses the shared route classification and terminal outcomes from US1 and integrates reply and content failures from US3 and US4. Complete all stories before release validation. Serialize shared edits to the handler and models and order additive migrations against the preceding migration.

| Story | Work that can run together |
| --- | --- |
| US1 | T009 direct-route acceptance and T010 transaction tests |
| US2 | T014 API/event tests and T015 browser logic tests |
| US3 | T019 outgoing selection tests and T020 inbound reply tests |
| US4 | T023 MIME/storage tests and T024 image policy tests |
| US5 | T029 recovery tests and T030 feedback/audit tests |

## Implementation strategy

Validate US1 with operator-configured fixtures as the first demonstrable increment. Add US2 for self-service pilot configuration and deploy server support before exposing its web controls. Validate notification replies and ticket imports independently on that foundation, then exercise recovery and feedback across all routes. Keep rollout disabled until the full acceptance and operational checks pass.

## Implementation validation

The backend acceptance and compatibility run passed 523 tests, including digest,
legacy gateway, upload, thumbnail and event tests. The final intake and feedback
rerun also passed, including independent two-realm rollback. All three additive
migrations applied on a disposable database starting at 0818. The Node suite,
production frontend build, type checks and changed-file lint passed. Commit
message lint was inapplicable in this uncommitted working tree. Browser checks
covered keyboard controls, permission changes and four widths in both themes.

T036 remains open for the live pilot. This checkout has synthetic relay mail
and test organizations. The three partners' ordinary-client exercises and
month-one receipt reconciliation require observations from their deployments.
