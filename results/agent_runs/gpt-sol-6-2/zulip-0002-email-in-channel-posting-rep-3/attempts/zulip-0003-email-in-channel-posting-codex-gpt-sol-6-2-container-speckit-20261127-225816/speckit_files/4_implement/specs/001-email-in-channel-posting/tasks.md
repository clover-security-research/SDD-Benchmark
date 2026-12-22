---
description: "Implementation tasks for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input** — `specs/001-email-in-channel-posting/`

**Prerequisites** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).

**Tests** — Use the specification's acceptance scenarios and the plan's regression coverage. Write each story's tests before its implementation. Paths in tasks are repository-relative.

**Decisions** — Deliver the tied priorities in specification order. Use operator-configured routes for the first three story checks before US4 adds settings. Keep the initial feedback template generic, as specified by the interface contract. Rollout measurements are operational acceptance checks during the pilot.

**Implementation decisions** — Store the organization policy and channel route
in linked email-in models. Derive retrievable channel credentials from a
per-channel nonce and the deployment secret. Remote retrieval uses a realm-scoped
HTTPS connector with isolated egress. A verified deployment can run alongside
existing legacy SMTP and direct-message routes. Use the repository's unmerged
API changelog entry for feature-level assignment.

**Validation status** — The development host has no `sudo` or `pg_config`.
Provisioning stopped before setting up the backend services. Focused backend
tests and the relay fixture are available in the working tree. The production
webpack build, full Node suite, TypeScript, focused lint, and migration-state
comparison passed. T001, T008, and the backend and browser parts of T037
require a provisioned host. T038 requires live partner pilot data.

## Phase 1 — Setup

- [ ] T001 Prepare the provisioned development environment and authenticated test relay with two realm hosts and replayable submission IDs using `tools/provision`, `docs/production/email-gateway.md`, and `specs/001-email-in-channel-posting/quickstart.md`.
- [X] T002 Add disabled-by-default deployment enablement, relay and gateway settings, configurable per-account limits and raw retention settings in `zproject/default_settings.py` and `zproject/prod_settings_template.py`.

## Phase 2 — Foundational

- [X] T003 Add organization policy and channel route persistence with additive migrations in `zerver/models/realms.py`, `zerver/models/streams.py`, and `zerver/migrations/`. Apply [data-model.md](data-model.md) to `Organization policy.Realm`, `Organization policy.verified gateway host`, `Organization policy.pilot enrollment`, `Organization policy.fallback Stream`, `Channel route.Stream`, `Channel route.realm through Stream`, `Channel route.opaque credential`, and `Channel route.enabled flag`.
- [X] T004 Add durable delivery, work and event models in `zerver/models/email_in.py`, register them in `zerver/models/__init__.py`, and add migrations in `zerver/migrations/`. Apply [data-model.md](data-model.md) to `Inbound delivery.Trusted relay identity`, `Inbound delivery.submission ID`, `Inbound delivery.canonical envelope recipient key`, `Inbound delivery.realm`, `Inbound delivery.verified From and optional verified return mailbox`, `Inbound delivery.raw object reference and expiry`, `Inbound delivery.resolved user/channel/message IDs`, `Inbound delivery.eligibility`, `Inbound delivery.status`, `Inbound delivery.reason`, `Inbound delivery.timestamps`, `Delivery work.Delivery reference`, `Delivery work.stage`, `Delivery work.attempt and lease timestamps`, `Delivery work.scoped upload staging references`, `Delivery event.Delivery`, `Delivery event.outcome`, `Delivery event.sender mailbox if available`, `Delivery event.user and stream IDs`, `Delivery event.timestamp`, and `Delivery event.standardized reason`.
- [X] T005 Implement the trusted ingress contract in `zerver/lib/email_mirror_server.py` and `zerver/lib/email_mirror.py`. Authenticate the versioned relay envelope and bind metadata to the exact submission, classify envelope-only routes by verified host before account lookup, preserve legacy dispatch, reject out-of-window submissions, and acknowledge only after deduplicated receipt with restricted raw storage. Keep SMTP errors generic.
- [X] T006 Dispatch delivery IDs through `zerver/worker/email_mirror.py` and reconcile unpublished and expired work from `zerver/management/commands/reconcile_email_in.py`. Use durable stage claims, bounded retries, once-per-delivery per-account rate charging after identity resolution, and a locked finalization interface for atomic standard send and terminal outcome.
- [X] T007 Purge expired raw mail and unclaimed staged uploads with bounded cleanup in `zerver/management/commands/purge_email_in.py`. Include abandoned deliveries, retain the minimal deduplication key for the supported replay horizon and restrict raw retrieval to authorized troubleshooting staff in `zerver/lib/email_mirror.py`.
- [ ] T008 Verify relay trust, realm selection, legacy dispatch, concurrent replay, worker interruption, lease recovery, quota charging and expiry with `zerver/tests/test_email_mirror.py` and `zerver/tests/test_queue_worker.py`.

## Phase 3 — US1 · Post as yourself by email (P1, MVP)

**Goal** — Post a verified member's plain-text email under their Zulip identity.

**Independent test** — Send verified mail to an enabled private channel and check author, normalized subject and blank-subject default. Repeat with unverified, ambiguous, inactive, wrong-realm and unauthorized identities and expect zero posts.

### Tests

- [X] T009 [P] [US1] Add gateway contract tests for reserved channel recipients, realm ownership, token binding and verified single-From matching in `zerver/tests/test_email_in_ingress.py`.
- [X] T010 [P] [US1] Add end-to-end tests for attribution, subjects, deployment and channel gates, unauthorized or deleted destinations, posting permission parity and one post under concurrent replay in `zerver/tests/test_email_in_delivery.py`.

### Implementation

- [X] T011 [US1] Provision stable channel addresses on demand and resolve explicit channel routes in `zerver/lib/email_mirror.py`. Protect retrievable credentials, compare against the assigned channel in constant time and fail closed for invalid, archived, deleted and disabled routes.
- [X] T012 [US1] Resolve the uniquely matching active account within the routed realm in `zerver/lib/email_mirror.py`. Validate the single parsed From against the verified mailbox, decode and normalize subjects and apply the translated email default topic when blank.
- [X] T013 [US1] Wire plain-text posting through `zerver/worker/email_mirror.py` and `zerver/actions/message_send.py`. Recheck deployment, rollout, channel state and standard posting authorization under coordinated locks, apply ordinary topic and content limits, and commit the post and redacted outcome atomically.

## Phase 4 — US2 · Reply to a channel message by email (P1)

**Goal** — Continue a discussion from a channel notification under the intended recipient's identity.

**Independent test** — Use an older Reply-To token after moving the anchor to another topic and check its current topic and author. Verify forwarded replies, revoked access, deleted anchors and disabled destinations produce zero posts.

### Tests

- [X] T014 [P] [US2] Test the Reply-To issuance contract, uniqueness, notification policy and legacy direct-message compatibility in `zerver/tests/test_message_notification_emails.py`.
- [X] T015 [P] [US2] Test older and repeated eligible replies, ignored subjects, current-topic and cross-channel moves, inaccessible anchors and sender mismatch in `zerver/tests/test_email_in_replies.py`.

### Implementation

- [X] T016 [US2] Persist notification reply bindings and deletion lifecycle in `zerver/models/email_in.py` and `zerver/migrations/`. Apply [data-model.md](data-model.md) to `Notification reply.token digest`, `Notification reply.notification identifier`, `Notification reply.recipient UserProfile`, `Notification reply.anchor Message`, `Notification reply.originating Stream and Realm`, and `Notification reply.creation timestamp`.
- [X] T017 [P] [US2] After T016, issue a fresh channel Reply-To using the existing batch anchor in `zerver/lib/email_notifications.py`. Withhold usable channel addresses when gated off and preserve notification triggers, templates and legacy direct-message Reply-To.
- [X] T018 [P] [US2] After T016, resolve reply recipients and integrate final send in `zerver/lib/email_mirror.py`, `zerver/worker/email_mirror.py`, and `zerver/actions/message_send.py`. Lock and reload the anchor at finalization, verify sender binding and visibility, and require eligible same-realm source and destination channels after a move.

## Phase 5 — US3 · Preserve email content (P2)

**Goal** — Preserve supported formatting, attachments and images through the regular Zulip content and upload pipeline.

**Independent test** — Send an HTML email with a file, CID image, approved external image and unavailable image to a private channel. Check formatting, original file bytes, thumbnails, private upload access and a visible placeholder.

### Tests

- [X] T019 [P] [US3] Test MIME body selection, supported links and formatting, embedded images, malformed input and upload quotas in `zerver/tests/test_email_in_content.py`.
- [X] T020 [P] [US3] Test the image work contract with controlled fixtures for permitted and denied destinations, redirects, resource limits, enterprise isolation, placeholders and private upload visibility in `zerver/tests/test_email_in_images.py`.

### Implementation

- [X] T021 [P] [US3] Implement MIME body selection, safe conversion to Markdown and scoped CID resolution in `zerver/lib/email_in_content.py`. Preserve supported links and distinguish malformed or oversized input from an omitted image.
- [X] T022 [P] [US3] Implement delivery-scoped image work in `zerver/worker/email_in_images.py`. Apply administrator-controlled destination eligibility throughout retrieval, isolate approved enterprise connectivity, bound time, response size, decoded size and concurrency, and return a placeholder on failure.
- [X] T023 [P] [US3] Apply standard upload checks and delivery-scoped staging in `zerver/lib/upload/email_in.py`. Preserve file bytes, enforce upload limits and ownership, and claim uploads only during final send.
- [X] T024 [US3] Integrate T021–T023 with durable image scheduling and retry in `zerver/worker/email_mirror.py`, standard thumbnails in `zerver/worker/thumbnail.py`, and message-scoped upload links and placeholders in `zerver/actions/message_send.py`.

## Phase 6 — US4 · Manage email delivery (P2)

**Goal** — Let channel managers copy and control addresses, let organization admins configure fallback, and provide verified delivery feedback.

**Independent test** — Copy, enable and disable a private channel address as a manager, then send verified unmatched mail with a usable fallback. Check that invalid explicit routes and rejected replies produce zero fallback posts and only eligible return paths receive generic feedback.

### Tests

- [X] T025 [P] [US4] Test channel GET/PATCH and organization fallback settings contracts, including authorization, stale selections and credential exposure, in `zerver/tests/test_email_in_settings.py`.
- [X] T026 [P] [US4] Test unmatched fallback, invalid explicit routes, stale authorization, generic failure categories, feedback suppression and retry deduplication in `zerver/tests/test_email_in_operations.py`.
- [X] T027 [P] [US4] Test copy and enable controls, fallback selection, permissions, and loading and error states in `web/tests/stream_edit.test.cjs` and `web/tests/settings_org.test.cjs`.

### Implementation

- [X] T028 [P] [US4] Implement gated channel-manager GET/PATCH for `/api/v1/streams/{stream_id}/email_in` in `zerver/views/streams.py` and `zproject/urls.py`. Preserve addresses across disablement and keep credentials out of subscriptions, events and analytics.
- [X] T029 [P] [US4] Implement nullable organization-admin fallback settings in `zerver/views/realm.py`. Apply [data-model.md](data-model.md) to `Organization policy.fallback Stream` during updates, support clearing, and publish non-secret settings through standard realm events.
- [X] T030 [P] [US4] Implement unmatched-host fallback in `zerver/lib/email_mirror.py` and `zerver/worker/email_mirror.py`. Apply [data-model.md](data-model.md) to `Organization policy.fallback Stream` at use, recheck posting rights and preserve the explicit and legacy route boundaries.
- [X] T031 [P] [US4] Implement a durable feedback decision and bounded retry with outbound idempotency where supported in `zerver/lib/email_in_feedback.py`. Use the independently verified return mailbox and generic contract categories, suppress automated failures and absent or unverified return paths, and emit redacted feedback events.
- [X] T032 [P] [US4] Implement address copy and enable controls after T028 in `web/src/stream_edit.ts`, `web/src/stream_settings_api.ts` and `web/templates/stream_settings/stream_settings.hbs`. Include keyboard operation and API loading and error states.
- [X] T033 [P] [US4] Implement the eligible fallback picker after T029 in `web/src/settings_org.ts` and `web/templates/settings/organization_settings_admin.hbs`. Support clearing and surface stale selections.
- [X] T034 [US4] Integrate feedback scheduling and redacted posted, fallback, rejected and feedback outcomes into `zerver/worker/email_mirror.py`, and document both settings contracts and their feature-level changelog entries in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`.

## Phase 7 — Polish and cross-cutting concerns

- [X] T035 [P] Document admin provisioning, relay trust, rollout gates, retention, worker recovery and first-month metric collection in `docs/production/email-gateway.md`.
- [X] T036 [P] Document member posting, notification replies, address and fallback controls and content limits in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`.
- [ ] T037 Run the acceptance and regression checks in `specs/001-email-in-channel-posting/quickstart.md`, including focused backend and Node suites, `tools/lint`, and browser verification using `.claude/rules/ui-testing.md`.
- [ ] T038 During the Cloud pilot, use the outcome records defined in `zerver/models/email_in.py` and the procedure documented in `docs/production/email-gateway.md` to verify three enrolled partners with a successful first-month post and at least 98% of eligible distinct submissions posted to their intended destination. Include eligible processing failures in the denominator and document the release result before self-hosted availability.

## Dependencies and execution order

- Setup → Foundation → US1.
- US1 → US2 and US3. Both reuse the verified delivery and normal send path. Coordinate changes to `zerver/worker/email_mirror.py` and `zerver/actions/message_send.py`.
- US1 → US4 settings and fallback. Complete US2 before validating the rejected-reply feedback scenario. Sequence US4 worker integration after US3 when both changes are in flight.
- Completed stories → documentation and release validation → pilot measurement. Within each story, write the tests first, then complete persistence, services and integration in dependency order.

## Parallel execution examples

- **US1** — T009 gateway contract tests and T010 posting tests use separate files.
- **US2** — T014 notification tests and T015 delivery tests can start together. After T016, T017 issuance and T018 reply processing use separate files.
- **US3** — T019 and T020 tests use separate files. After test authoring, T021 MIME conversion, T022 retrieval and T023 upload staging can proceed together before T024 integrates them.
- **US4** — T025–T027 can be written together. After their backend contracts land, T032 and T033 can proceed together. T034 follows T025–T033.

## Implementation strategy

Validate US1 as the MVP with a verified relay and operator-configured channel route. Add US2 replies, then US3 content handling, then US4 management, fallback and feedback. Run each story's independent check before advancing. Validate the combined release with the quickstart before rolling out to the enrolled Cloud organizations.
