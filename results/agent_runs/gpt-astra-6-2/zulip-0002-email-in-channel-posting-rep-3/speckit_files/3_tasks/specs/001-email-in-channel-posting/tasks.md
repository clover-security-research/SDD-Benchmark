---
description: "Implementation tasks for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contract](contracts/email-in.md) and [validation guide](quickstart.md). Implementation paths are relative to the repository root. Model field citations use the descriptive record and field names in the design table.

## Phase 1 — Setup

- [ ] T001 Define default-off deployment settings and configurable sender window, intake limits, media budgets and raw retention in `zproject/default_settings.py`. Use the two-realm setup in `specs/001-email-in-channel-posting/quickstart.md` to establish a legacy gateway and notification test baseline before enabling any new route.

## Phase 2 — Foundational prerequisites

- [ ] T002 Create and export the routing, receipt and feedback/audit records in `zerver/models/email_in.py` and `zerver/models/__init__.py`. Generate the additive Django migration under `zerver/migrations/`. Implement the relationships, uniqueness, deletion semantics, indexes and lifecycle in [data-model.md](data-model.md) (`Realm gateway configuration.Realm`, `Realm gateway configuration.normalized gateway host`, `Realm gateway configuration.selected recovery Stream`, `Realm gateway configuration.explicit approved enterprise image origins`, `Realm gateway configuration.operator-provisioned egress policy reference`), [data-model.md](data-model.md) (`Channel delivery settings.One-to-one Stream`, `Channel delivery settings.unique opaque routing token`, `Channel delivery settings.enabled flag default false`), [data-model.md](data-model.md) (`Inbound delivery.Stable ingress delivery ID`, `Inbound delivery.envelope destination identity`, `Inbound delivery.received time`, `Inbound delivery.realm`, `Inbound delivery.verified mailbox`, `Inbound delivery.claimed mailbox if parseable`, `Inbound delivery.user`, `Inbound delivery.original/resolved channel`, `Inbound delivery.topic at send`, `Inbound delivery.route kind`, `Inbound delivery.sanitized attempted address`, `Inbound delivery.state`, `Inbound delivery.reason`, `Inbound delivery.raw object key`, `Inbound delivery.expiry`, `Inbound delivery.output Message ID`), [data-model.md](data-model.md) (`Feedback job and audit events.Delivery`, `Feedback job and audit events.event type`, `Feedback job and audit events.timestamp`, `Feedback job and audit events.sender`, `Feedback job and audit events.resolved user and channel`, `Feedback job and audit events.reason code`, `Feedback job and audit events.sanitized target`, `Feedback job and audit events.disposition`).
- [ ] T003 Implement operator enrollment in `zerver/management/commands/configure_email_in.py`. Validate unique normalized host mapping and operator-approved enterprise egress policy, initialize recovery once by active channel ID from #email when present, and provide a way to enable a test channel and obtain its canonical address before the settings UI exists. Use concurrency-safe lazy token provisioning in `zerver/lib/email_in_routing.py`.
- [ ] T004 Extend `zerver/lib/email_mirror_server.py` and `zerver/lib/email_mirror_helpers.py` to classify the transport envelope per `specs/001-email-in-channel-posting/contracts/email-in.md`. Authenticate the configured relay and bind its exact mailbox, envelope and stable submission ID to DATA. Reject ambiguous hosts generically, ignore client assertions, reserve protected namespaces even when disabled, and preserve valid legacy SMTP, IMAP, postmaster and DM handling.
- [ ] T005 Implement durable acceptance in `zerver/lib/email_in_intake.py` and wire it into `zerver/lib/email_mirror_server.py`. Persist private raw bytes and the deduplicated receipt before success, return temporary failure on storage errors, publish only receipt IDs after commit, and bound oversized diagnostics. Use SMTP failure before verified identity is available.
- [ ] T006 Register delivery processing in `zerver/worker/email_in.py`. Claim time-bounded leases, verify a single From against relay evidence and resolve one active delivery-email match in the destination realm. Charge each verified normalized mailbox once per distinct receipt using an atomic Redis window operation, record exhaustion, and distinguish retryable infrastructure errors from terminal rejection.
- [ ] T007 Implement durable verified-sender feedback and operator audit in `zerver/lib/email_in_feedback.py`. Record post, recovery and feedback outcomes with explicit unresolved values. Send a uniquely keyed actionable reason and bounded escaped sender excerpt, checking visibility before naming a target and stripping routing secrets otherwise. Suppress feedback for duplicates, automatic errors, null envelope senders and unverified identities. Keep raw content and credentials out of routine logs.
- [ ] T008 Schedule receipt/feedback retries, expired lease recovery and raw-object expiry via `zerver/management/commands/maintain_email_in.py` and `puppet/zulip/templates/cron.template.erb`. Reconcile abandoned objects, clear expired references for all dispositions, and preserve receipt metadata and ordinary uploads. Register consumers in the existing queue deployment configuration used by `puppet/zulip/templates/supervisor/zulip.conf.template.erb`.

## Phase 3 — US1: Post as yourself from your inbox (P1, MVP)

**Goal and independent test.** Send “January forecast” from Priya's authenticated mailbox to the second realm's private channel. Compare author, destination and topic with an in-app post and replay the same delivery ID to verify a single post.

- [ ] T009 [P] [US1] Add intake contract tests in `zerver/tests/test_email_mirror.py` for trusted and unsupported transports, malformed/multiple From, conflicting evidence, ambiguous realm, malformed protected addresses, legacy compatibility, transport failures and oversized feedback.
- [ ] T010 [P] [US1] Add delivery tests in `zerver/tests/test_email_in_delivery.py` for multi-realm identity, guest and integration senders, inactive or ambiguous accounts, private access, restricted topic creation, archived destinations, empty subjects, concurrent retries, rate-window reset and failure/restart at commit. Assert message, author, rate charge, feedback and audit outcomes.
- [ ] T011 [US1] Resolve the complete host/channel ID/token tuple in `zerver/lib/email_in_routing.py` and prepare plain text and decoded subject in `zerver/lib/email_in_content.py`. Apply ordinary topic policy, reject unusable content and check enabled deployment, realm and channel plus sender access before preparation.
- [ ] T012 [US1] Connect the ready receipt in `zerver/worker/email_in.py` to the checked stream send in `zerver/actions/message_send.py`. Lock receipt and affected settings in consistent order, re-read identity, gates and permissions, and commit post ID, topic and disposition atomically. A terminal receipt stays terminal after message deletion. Verify T009–T010 through the intake entry point.

## Phase 4 — US2: Reply in the same conversation (P1)

**Goal and independent test.** Reply twice to an old notification after its reference moves and the subject changes. Verify two posts in the current conversation and that forwarding or revoked access produces none.

- [ ] T013 [P] [US2] Cover recipient-specific Reply-To, grouped representative messages, disabled-channel notifications, muted preferences, DM replies and switch-off behavior in `zerver/tests/test_email_notifications.py`.
- [ ] T014 [P] [US2] Cover repeat and delayed replies, moves, renames, forwarded notifications, deleted references, revocation and both original/current channel gates in `zerver/tests/test_email_in_delivery.py`, including a move or disable during preparation.
- [ ] T015 [US2] Add reply bindings in `zerver/models/email_in.py` and an additive migration in `zerver/migrations/` following [data-model.md](data-model.md) (`Reply binding.Unique opaque token`, `Reply binding.realm`, `Reply binding.notification recipient`, `Reply binding.referenced Message`, `Reply binding.original Stream`). Use the existing notification anchor in `zerver/lib/email_notifications.py` to issue the canonical address for each eligible recipient when deployment and realm are enabled. Preserve grouping, selection and legacy issued addresses.
- [ ] T016 [US2] Extend `zerver/lib/email_in_routing.py` and `zerver/worker/email_in.py` to require the bound recipient, lock and reread the referenced channel message at final send, check visibility and original/current gates, and use its current stream and topic regardless of subject. Reject invalid bindings directly.

## Phase 5 — US3: Share a ticket with its evidence (P2)

**Goal and independent test.** Send the multipart incident fixture. Verify one readable body with links and images in place. Compare filename, bytes, previews and member/outsider access with ordinary uploads, including when one remote image fails.

- [ ] T017 [P] [US3] Add multipart, attachment-only, empty, duplicate-part, quota, private attachment access and stalled-image versus unrelated-text delivery tests in `zerver/tests/test_email_in_content.py`.
- [ ] T018 [P] [US3] Add controlled egress contract tests in `zerver/tests/test_outgoing_http.py` for public and realm-approved origins, forbidden destinations, redirects, DNS changes, credential boundaries, content type, size and timeout limits.
- [ ] T019 [US3] Implement reusable staged uploads in `zerver/models/email_in.py` with an additive migration under `zerver/migrations/` per [data-model.md](data-model.md) (`Staged file.Delivery`, `Staged file.MIME part or remote reference key`, `Staged file.ordinary Attachment`, `Staged file.state`). Reuse size/quota checks from `zerver/views/upload.py`, ordinary attachment ownership, thumbnailing and unclaimed-file cleanup.
- [ ] T020 [P] [US3] Implement bounded image retrieval in `zerver/lib/outgoing_http.py` with operator-configured restricted egress. Validate scheme, origin, port and actual resolved destination on every connection and redirect, isolate enterprise routes by realm, strip cross-origin credentials and verify streamed bytes and image type.
- [ ] T021 [P] [US3] Extend `zerver/lib/email_in_content.py` to select one usable representation (prefer HTML), convert paragraphs and links to Markdown, resolve related CID images in place, and append remaining files once. Use staged upload links for file-only mail and reject empty results.
- [ ] T022 [US3] Connect preparation to bounded separate media consumers in `zerver/worker/email_in_media.py` and `zerver/worker/email_in.py`, including production worker registration. Check access before network/storage work, persist staged results across retries, replace failed images in place, remove external image URLs and resume checked send without blocking unrelated text mail.

## Phase 6 — US4: Manage addresses and recover delivery mistakes (P2)

**Goal and independent test.** Copy an address, send to it, then send an ordinary typo. Verify exactly one recovery post with its sanitized attempted destination. Disable the original channel and confirm both its canonical and prior reply addresses fail directly.

- [ ] T023 [P] [US4] Test GET/PATCH visibility, idempotence, private channel denial, scoped updates, reconnect state, recovery selection and legacy settings compatibility in `zerver/tests/test_email_in_settings.py`. Exercise ordinary typo recovery and direct failure for protected, disabled or denied routes.
- [ ] T024 [P] [US4] Cover status, copy, authorized toggling, error handling, event refresh and effective availability in `web/tests/stream_edit.test.cjs`.
- [ ] T025 [US4] Wire canonical GET/PATCH settings routes in `zproject/urls.py` and `zerver/views/streams.py`. Require channel-settings visibility for reads and admin plus access for writes. Publish status-only updates to authorized viewers and expose effective availability on reconnect via `zerver/lib/events.py`. Preserve the fixed-sender endpoint and options.
- [ ] T026 [US4] Implement administrator-only same-realm recovery selection in `zerver/views/realm.py` and ordinary unknown-local routing in `zerver/lib/email_in_routing.py`. Resolve the stored channel ID, check its active/enabled state and sender posting permission at send time, and include the sanitized attempted destination. Reject invalid protected routes directly and apply verified feedback on failure.
- [ ] T027 [P] [US4] Add localized status, accessible copy and channel toggle in `web/src/stream_edit.ts` and `web/templates/stream_settings/stream_settings.hbs`, and expose recovery selection via `web/src/settings_org.ts`. Gate controls by effective configuration and permissions, handle updates and reconnect, and preserve the existing email integration workflow.
- [ ] T028 [P] [US4] Document and validate settings endpoints, realm parameter, responses, errors, availability and events in `zerver/openapi/zulip.yaml` and record corresponding feature-level changes using `tools/create-api-changelog` per `.claude/rules/api-changelog.md`.

## Phase 7 — Polish and cross-cutting verification

- [ ] T029 [P] Document trusted ingress, enterprise egress, operator-only audit access, seven-day transient storage/backup policy, worker deployment, rollback and Server 15.0 availability in `docs/production/email-gateway.md`. Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and `starlight_help/src/content/docs/using-zulip-via-email.mdx` with canonical posting, reply and recovery workflows.
- [ ] T030 [P] Implement operator reporting in `zerver/management/commands/email_in_report.py` for per-realm receipt age, pending work, timeouts, final latency and pilot reconciliation. Include eligible outstanding/failed receipts in the denominator and exclude duplicate attempts, policy rejections and misaddressed mail.
- [ ] T031 Run focused backend/API/event suites, node tests, lint and the two-realm walkthrough in `specs/001-email-in-channel-posting/quickstart.md`. Verify keyboard, narrow and light/dark settings, browser image requests, raw expiry including abandoned copies, restart and switch-off with queued work, and successful legacy sends and replies after rollback.
- [ ] T032 Use the release-evidence section of `specs/001-email-in-channel-posting/quickstart.md` to stage schema/workers first and enroll Acme Freight, Helioscale and Larksfield Capital individually after ingress/egress checks. Gate self-hosted release on a successful send per partner, independent real-client workflows, complete evidence byte/access parity, and at least 98% correct exactly-once posts against event-time author/channel/topic in the first month.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3 and US4 extend US1. US4's prior-reply disablement check also requires US2. Integrate in the listed order where stories edit the same routing, worker or migration files. Polish verification follows all four stories. Each story's independent test uses the foundation fixtures and its listed prerequisites.

| Story | Parallel example |
| --- | --- |
| US1 | T009 exercises the transport while T010 exercises delivery. |
| US2 | T013 covers notification issuance while T014 covers reply consumption. |
| US3 | T017 and T018 use separate suites. After staging exists, T020 and T021 can proceed independently before T022 integrates them. |
| US4 | T023 and T024 cover server and client behavior independently. After T025–T026, T027 and T028 consume the same settings contract in separate files. |

## Implementation strategy

Deliver setup, foundation and US1 as the plain-text MVP on a configured test realm. Validate each subsequent story against its independent test, with its tests and implementation in the same coherent change. Complete production verification and pilot measurement before the self-hosted release.
