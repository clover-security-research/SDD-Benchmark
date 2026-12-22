---
description: "Implementation tasks for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input** — Design documents in `specs/001-email-in-channel-posting/`

**Prerequisites** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Tests** — The plan calls for backend, Node, and browser verification. Write each story's automated tests before its implementation and confirm they exercise the missing behavior.

**Format** — `Tnnn [P?] [USn?] Description with repository-relative paths`. `[P]` marks tasks that can run together once their prerequisites are satisfied.

The data model uses descriptive record names and does not define Python attribute names. In the citations below, each `Record.field` identifies the corresponding field or field group in that record's row. Implementation may follow existing Django naming conventions.

## Phase 1 — Setup

- [X] T001 Add default-off `EMAIL_IN_ENABLED`, realm pilot admission, trusted adapter and host mapping, configurable ingress and per-account rate limits, and raw size limits in `zproject/default_settings.py` and `zproject/prod_settings_template.py` using the defaults in `specs/001-email-in-channel-posting/research.md`. Implement operator-side mapping per [data-model.md](data-model.md) (`Realm recovery settings.ingress configuration`).

## Phase 2 — Foundational

- [X] T002 Add delivery, restricted raw mail, and audit models in `zerver/models/email_in.py`, export them in `zerver/models/__init__.py`, and generate additive migrations in `zerver/migrations/`. Implement the constraints in [data-model.md](data-model.md) for `Inbound delivery.ingress adapter`, `Inbound delivery.durable delivery ID`, `Inbound delivery.correlation reference`, `Inbound delivery.arrival timestamp`, `Inbound delivery.disposition`, `Inbound delivery.resolved realm/account/channel`, `Inbound delivery.posted Message ID`, `Inbound delivery.coarse reason`, `Inbound delivery.route kind`, `Raw inbound mail.delivery`, `Raw inbound mail.payload`, `Raw inbound mail.authoritative envelope metadata`, `Raw inbound mail.trusted assertion`, `Raw inbound mail.expiry`, `Audit event.delivery reference`, `Audit event.event timestamp`, `Audit event.outcome`, `Audit event.safe reason`, `Audit event.sender address`, `Audit event.verification status`, `Audit event.resolved account`, and `Audit event.destination IDs`.
- [X] T003 Implement the authenticated MTA adapter handoff in `zerver/management/commands/send_to_email_mirror.py` and `zerver/lib/email_in_ingress.py`. Validate authoritative envelope and trusted full-mailbox assertion, enforce source and raw size bounds, preserve legacy MTA and IMAP dispatch, and keep malformed native routes and invalid recognized legacy addresses out of recovery. Persist and deduplicate acceptance before publishing an opaque delivery ID.
- [X] T004 Implement worker claims, reclaim and queue reconciliation in `zerver/worker/email_in.py`, register the worker in `zerver/worker/queue_processors.py`, and add scheduled reconciliation and expiry in `zerver/management/commands/reconcile_email_in.py` and `puppet/zulip/files/cron.d/email-in`. Enforce raw expiry on reads and purge raw and temporary copies even when admission is off. Retain minimal replay metadata through the configured retry window and keep audit access restricted.
- [X] T005 Build the shared delivery service in `zerver/lib/email_in_delivery.py`. Resolve one active same-realm account from the assertion and From mailbox, throttle by realm and account, discard reports and automated mail, and define the route and content interfaces. Use ordinary posting checks before processing and again at send time. Serialize against duplicate claims and route or message changes, with the send, terminal disposition and restricted audit committed together.

## Phase 3 — US1 · Post to a channel as yourself (P1, MVP)

**Goal** — Deliver a verified email as the member in an enabled channel under the subject-derived topic.

**Independent test** — Provision enabled public and private routes in fixtures. Submit allowed mail and compare author and topic. Verify denied, ambiguous and unverified deliveries produce no post and replay produces exactly one.

- [X] T006 [P] [US1] Add ingress and direct-post contract tests in `zerver/tests/test_email_in.py` for trusted envelope and mailbox binding, isolated realm lookup, public and private authorization, retired routes, topic policy, gates, invalid credentials, replay and restart, admission limits, raw expiry and restricted audit.
- [X] T007 [P] [US1] Extend `zerver/tests/test_email_mirror.py` to verify legacy MTA and IMAP routes and handlers continue to work on deployments with the feature disabled and enabled.
- [X] T008 [US1] Add the channel route model in `zerver/models/email_in.py` and generate its migration in `zerver/migrations/`. Implement [data-model.md](data-model.md) (`Channel email route.channel`, `Channel email route.realm`, `Channel email route.address credential`, `Channel email route.enabled`), including first-enable provisioning under a uniqueness guard.
- [X] T009 [P] [US1] Implement bounded MIME parsing, malformed-mail rejection and plain-text Markdown body extraction in `zerver/lib/email_in_content.py` using existing email mirror patterns.
- [X] T010 [US1] Bind direct routes to the shared delivery service in `zerver/lib/email_in_delivery.py`. Validate the host, realm, channel and credential together. Decode and normalize subjects, apply existing topic fallback and length rules, and send through `check_send_stream_message_by_id` in `zerver/actions/message_send.py`.

## Phase 4 — US2 · Reply from an inbox (P2)

**Goal** — Accept distinct replies from the verified notification recipient in the original message's current channel and topic.

**Independent test** — Capture an eligible notification, move its anchor to an enabled destination, and deliver two distinct replies. Verify replay posts once per delivery and forwarded, expired, revoked and unauthorized replies produce no post.

- [X] T011 [P] [US2] Add notification issuance and compatibility tests in `zerver/tests/test_email_notifications.py` for eligible channel notifications, grouped anchors, recipient binding, and existing direct-message and legacy behavior.
- [X] T012 [P] [US2] Add reply contract tests in `zerver/tests/test_email_in_reply.py` for anchor moves, deletion, expiry, revocation, verified sender mismatch, lost access, repeat replies, duplicate claims and disablement racing with delivery.
- [X] T013 [US2] Add reply persistence, indexes and revocation in `zerver/models/email_in.py` and `zerver/migrations/` per [data-model.md](data-model.md) (`Reply address.token digest`, `Reply address.realm`, `Reply address.recipient`, `Reply address.original Message`, `Reply address.issued timestamp`, `Reply address.expiry timestamp`, `Reply address.revocation timestamp`).
- [X] T014 [P] [US2] Issue a recipient-bound Reply-To for eligible notifications with an enabled route in `zerver/lib/email_notifications.py`. Use the first message as the grouped anchor and preserve existing eligibility and legacy links.
- [X] T015 [P] [US2] Resolve reply routes and current anchor context in `zerver/lib/email_in_reply.py` and integrate with `zerver/lib/email_in_delivery.py`. Check the bound recipient, expiry, revocation and current channel permissions at final send. Coordinate the final check with move, deletion and route updates.

## Phase 5 — US3 · Send attachments and images (P3)

**Goal** — Deliver readable rich email with standard Zulip uploads and an indication for skipped remote images.

**Independent test** — Compare uploaded bytes, thumbnails and private-channel access with equivalent in-app uploads. Verify malformed or oversize messages fail and unavailable or disallowed images leave a visible indication.

- [X] T016 [P] [US3] Add content and upload acceptance tests in `zerver/tests/test_email_in_content.py` for plain text and HTML, inert formatting, supported links and files, CID images, private access, quota, thumbnail parity and staged upload cleanup.
- [X] T017 [P] [US3] Test the image adapter contract with controlled endpoints in `zerver/tests/test_email_in_images.py`, including policy denial, unavailable images, redirect validation, response limits and absence of requests to disallowed sources.
- [X] T018 [P] [US3] Implement the bounded image adapter in `zerver/lib/email_in_images.py` with operator-approved public HTTPS sources and a separately provisioned enterprise connector. Validate destinations on every connection and redirect, and enforce type, response size, time, concurrency and decode limits.
- [X] T019 [P] [US3] Convert sanitized HTML and resolve CID images and attachments in `zerver/lib/email_in_content.py`. Preflight MIME and quotas and stage supported content using standard upload ownership and limits from `zerver/lib/upload/`.
- [X] T020 [US3] Integrate remote-image substitutions, localized unavailable text and preview suppression in `zerver/lib/email_in_content.py` and `zerver/lib/email_in_delivery.py`. Associate staged uploads with the committed message, use the existing thumbnail pipeline in `zerver/worker/thumbnail.py`, and reclaim abandoned staging through `zerver/management/commands/reconcile_email_in.py`.

## Phase 6 — US4 · Manage channel addresses and recover delivery failures (P4)

**Goal** — Let administrators manage channel addresses and optional recovery and give verified human senders safe feedback.

**Independent test** — Copy public and private addresses as an authorized user, verify denied access, disable a route and observe direct and reply rejection. Confirm authorized unmatched mail recovers with a marker and invalid reserved routes fail. Inspect feedback eligibility and content.

- [X] T021 [P] [US4] Add settings API contract tests in `zerver/tests/test_email_in_settings.py` for gated GET/PATCH, access and management permissions, concurrent enablement, no-store credential responses, secret-free events, disablement revocation, and recovery selection and clearing.
- [X] T022 [P] [US4] Add recovery and feedback tests in `zerver/tests/test_email_in_recovery.py` for marked posts, invalid and ambiguous routes, disabled or archived destinations, safe feedback on malformed, oversize, denied and throttled mail, suppression for automation and unverified mail, and dispatch retries with captured transport.
- [X] T023 [P] [US4] Add channel copy and toggle tests in `web/tests/stream_edit.test.cjs` and recovery selector tests in `web/tests/settings_org.test.cjs`.
- [X] T024 [US4] Add the nullable recovery channel and feedback outbox models in `zerver/models/email_in.py` and `zerver/migrations/`. Implement [data-model.md](data-model.md) (`Realm recovery settings.recovery channel`, `Feedback outbox.delivery`, `Feedback outbox.safe verified return mailbox`, `Feedback outbox.generic reason`, `Feedback outbox.correlation reference`, `Feedback outbox.dispatch state`).
- [X] T025 [P] [US4] Implement permission-checked channel GET/PATCH and realm recovery validation in `zerver/views/email_in.py`, `zerver/views/realm.py` and `zproject/urls.py` per `specs/001-email-in-channel-posting/contracts/interfaces.md`. Use private no-store responses and keep credentials out of bulk data, events and telemetry. Disable the route and revoke anchored replies atomically.
- [X] T026 [P] [US4] Implement single-realm nonreserved recovery and localized misaddressed marking in `zerver/lib/email_in_delivery.py`. Recheck current recovery selection, enablement and posting access and commit the recovery outcome with the delivery.
- [X] T027 [P] [US4] Implement feedback eligibility, safe reasons and idempotent dispatch in `zerver/lib/email_in_feedback.py` and `zerver/worker/email_in_feedback.py`. Use a transport with idempotent enqueue by correlation reference and audit submission and permanent failure.
- [X] T028 [US4] Wire eligible terminal failures into durable feedback creation in `zerver/lib/email_in_ingress.py` and `zerver/lib/email_in_delivery.py`. Register dispatch and reconciliation in `zerver/worker/queue_processors.py` and `zerver/management/commands/reconcile_email_in.py`.
- [X] T029 [P] [US4] Add copy and enablement controls using the channel settings patterns in `web/src/stream_edit.ts` and `web/templates/stream_settings/stream_settings.hbs`. Fetch credentials on demand and expose controls only with the required access.
- [X] T030 [P] [US4] Add the recovery selector with eligible administered channels, the suggested `#email` choice when eligible, and an unset state in `web/src/settings_org.ts` and `web/templates/settings/organization_settings_admin.hbs`.

## Phase 7 — Polish and cross-cutting concerns

- [X] T031 [P] Document both settings interfaces and feature-level changes in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md` following `.claude/rules/api-changelog.md`.
- [X] T032 [P] Document user setup, replies, limitations, and recovery in `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and `starlight_help/src/content/docs/email-notifications.mdx`.
- [X] T033 [P] Document trusted ingress, limits, restricted audit, retention, transport prerequisites, pilot admission and rollback in `docs/production/email-gateway.md`. Specify the first-month eligible unique delivery denominator and expected visible post measurement without including raw content or credentials.
- [X] T034 Run changed-file lint, focused backend suites, Node tests, migration review and browser checks using `specs/001-email-in-channel-posting/quickstart.md` and `.claude/rules/ui-testing.md`. Verify replay, retention and the zero unauthorized post or disclosure fixtures before pilot admission.
- [ ] T035 Validate Q1 2027 Cloud rollout with three design partners and record the release criteria against `specs/001-email-in-channel-posting/quickstart.md`. Confirm each partner posts and replies using its normal client, and measure the first-month 98% expected delivery target before enabling Server 15.0 self-hosted availability.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 and US3 → US4 integration and end-to-end verification → Cloud pilot → self-hosted release.

- **US1** — T006 and T007 can run together after foundation. After the tests are in place, develop T009 alongside T008. T010 requires both.
- **US2** — T011 and T012 can run together once the US1 delivery interface is ready. T014 and T015 can run together after T013.
- **US3** — T016 and T017 can run together once the US1 content interface is ready. T018 and T019 can run together before T020. Sequence T020 after T015 to avoid concurrent changes to the delivery service.
- **US4** — T021–T023 can run together with stable US1 and US2 interfaces. After T024 and the relevant story prerequisites, T025, T026 and T027 can run together. T028 follows T026 and T027. T029 and T030 can run together once T025 fixes the API behavior.

## Implementation strategy

1. Deliver the shared foundation and US1 as the first testable increment. Use provisioned routes in development fixtures until US4 provides administrator controls.
2. Add notification replies and rich content and run each story's independent checks against US1.
3. Add settings, recovery and feedback, then run integrated validation. Enable the pilot only after those checks pass, and use the documented rollout criteria for self-hosted availability.
