---
description: "Implementation tasks for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [mail contract](contracts/mail.md), [settings contract](contracts/settings.md), and [quickstart](quickstart.md).

Paths are repository-relative except for design document citations. Proposed filenames name new implementation targets. Backend tests follow Zulip's contribution requirements and exercise the explicit acceptance scenarios in the specification and quickstart. Write story tests before implementation and verify that they fail for the expected reason.

## Phase 1 — Setup

- [X] T001 Provision the existing checkout with `tools/provision` and prepare the trusted test SMTP connector, capture-only feedback sink, and single-realm and shared gateway host fixtures from `specs/001-email-in-channel-posting/quickstart.md`.
- [X] T002 Add default-off deployment availability, configured gateway hosts, host-to-realm mapping, and Cloud pilot eligibility settings in `zproject/default_settings.py` and `zproject/prod_settings_template.py`. Apply the mapping invariants for `Realm catch-all.gateway host mapping` in `data-model.md`.

## Phase 2 — Foundational prerequisites

- [X] T003 Define shared delivery and audit persistence in new `zerver/models/email_in.py` and register the models in `zerver/models/__init__.py`. Apply `data-model.md` to `Inbound delivery.delivery key`, `Inbound delivery.support reference`, `Inbound delivery.received time`, `Inbound delivery.expiry time`, `Inbound delivery.route classification`, `Inbound delivery.raw reference`, `Inbound delivery.verifier binding`, `Inbound delivery.stage`, `Inbound delivery.lease`, `Inbound delivery.terminal outcome`, and `Inbound delivery.message ID`. Apply the same source to `Verified sender.verified mailbox`, `Verified sender.ingress assertion reference`, and `Verified sender.resolved UserProfile`, and to `Audit and feedback.support reference`, `Audit and feedback.timestamp`, `Audit and feedback.presented mailbox`, `Audit and feedback.resolved user ID`, `Audit and feedback.destination ID`, `Audit and feedback.outcome/category`, `Audit and feedback.catch-all indicator`, and `Audit and feedback.outbound feedback intent`. Generate the additive migration with `manage.py makemigrations zerver`.
- [X] T004 Implement bounded intake and authenticated connector binding to the actual envelope recipient and trusted delivery key in `zerver/lib/email_mirror_server.py`. Enforce the mail contract's reserved-prefix precedence, persist restricted raw bytes before acknowledging acceptance, and preserve legacy handling in `zerver/lib/email_mirror.py` and `zerver/management/commands/email_mirror.py`.
- [X] T005 Implement durable job intents, lease recovery, retry expiry and replay-safe worker dispatch by delivery ID in `zerver/worker/email_mirror.py` and new `zerver/lib/email_in.py`. Resolve the realm before account lookup, verify a single exact From against trusted proof, and charge the verified mailbox rate limit once per claimed delivery before expensive work.
- [X] T006 Implement restricted audit and feedback handling in `zerver/lib/email_in.py` and `zerver/worker/email_senders.py`. Persist a single feedback intent with terminal rejection, use outbound idempotency where supported, and enforce verified return authority, automated-mail suppression, authorized destination disclosure and redaction. Use a safe generic SMTP rejection where the mail contract permits it.
- [X] T007 Implement scheduled raw and staging expiry with new `zerver/management/commands/purge_email_in.py` and document lifecycle scheduling and retained copies in `docs/production/email-gateway.md`. Apply `data-model.md` to `Inbound delivery.expiry time`, `Inbound delivery.raw reference` and `Inbound delivery.delivery key`, preserving minimal replay markers for the configured window and structured audit under deployment policy.

## Phase 3 — US1: Post from an inbox as yourself (P1)

**Goal** — Post as the verified account through a stable channel route with ordinary posting permissions.

**Independent test** — Send verified plain text to an enabled channel and check author, subject-derived topic and body. Rename the channel and reuse the address. Unverified and unauthorized senders produce no post or private disclosure.

- [X] T008 [P] [US1] Add mail contract and gateway acceptance tests in `zerver/tests/test_email_mirror.py` for verified attribution, private access, spoofed or ambiguous From, empty topic, topic creation rules, legacy routes, rate limits, duplicate processing and delayed disablement.
- [X] T009 [P] [US1] Add settings contract tests for the address GET and channel PATCH in `zerver/tests/test_channel_fetch.py` and `zerver/tests/test_subs.py`, covering default-off state, token stability, manager and content access, and secret exclusion from bulk responses.
- [X] T010 [US1] Add stable on-demand channel routes in `zerver/models/email_in.py` and channel enablement in `zerver/models/streams.py`. Apply `data-model.md` to `Channel route.channel`, `Channel route.address token`, `Channel route.realm`, and `Channel route.email_in_enabled`. Generate the additive migration using `manage.py`.
- [X] T011 [US1] Implement the protected address GET and switch PATCH in `zproject/urls.py`, `zerver/views/streams.py`, and `zerver/actions/streams.py`. Expose authorized non-secret availability and enablement via `zerver/lib/events.py` and stream serialization in `zerver/lib/streams.py`.
- [X] T012 [US1] Validate canonical route tokens, prepare plain text and the subject-derived topic, and publish through normal send checks in `zerver/lib/email_in.py` and `zerver/actions/message_send.py`. Lock the delivery and revalidate live eligibility at publication. Commit the message and terminal audit atomically and recover post-commit work without resending the message.

## Phase 4 — US2: Reply in the original topic (P1)

**Goal** — Post notification replies in the current destination of the referenced message.

**Independent test** — Move a notification's anchor, then send two distinct replies from the intended mailbox. Both land in its current topic. Forwarded, revoked, or deleted-anchor replies fail without fallback.

- [X] T013 [P] [US2] Add mail contract coverage for distinct per-notification reply addresses, unchanged eligibility and legacy DM behavior in `zerver/tests/test_message_notification_emails.py`.
- [X] T014 [P] [US2] Add gateway reply tests for older notifications, moves, concurrent move or deletion, replay, revoked access, wrong mailbox, disabled destination and terminal reserved-prefix failures in `zerver/tests/test_email_mirror.py`.
- [X] T015 [US2] Persist reply routes in `zerver/models/email_in.py` and generate the additive migration using `manage.py`. Apply `data-model.md` to `Notification reply route.token digest`, `Notification reply route.intended UserProfile`, `Notification reply route.anchor Message`, and `Notification reply route.creation time`.
- [X] T016 [US2] Issue a fresh opaque Reply-To per eligible generated channel notification and recipient in `zerver/lib/email_notifications.py`, using the existing notification anchor and preserving legacy notification routing where the feature is unavailable.
- [X] T017 [US2] Resolve and lock the anchor at final publication in `zerver/lib/email_in.py` using the message access helpers in `zerver/lib/message.py`. Check mailbox binding and current anchor access and use its current channel and topic through T012's publication path.

## Phase 5 — US3: Share attachments and images (P2)

**Goal** — Import readable mail and supported files and images through ordinary Zulip uploads.

**Independent test** — Send HTML with a file, a CID image, and approved and unavailable remote images. Compare bytes and previews with in-app uploads and verify that failed images show inert placeholders and clients make no source requests.

- [X] T018 [P] [US3] Add mail contract fixtures and tests for MIME selection, sanitization, CID handling, remote image outcomes, attachment-only mail, empty rejection and content limits in `zerver/tests/test_email_mirror.py`.
- [X] T019 [P] [US3] Add upload tests for byte parity, private staging, rollback cleanup, ordinary download permissions and preview parity in `zerver/tests/test_upload.py`.
- [X] T020 [US3] Parse bounded MIME and convert selected text or sanitized HTML to Markdown in new `zerver/lib/email_in_content.py`, reusing safe helpers from `zerver/lib/email_mirror.py`. Apply `data-model.md` to `Prepared content.decoded subject`, `Prepared content.sanitized body`, `Prepared content.staged file references`, and `Prepared content.image job slots`.
- [X] T021 [P] [US3] Extract staging and transactional claim primitives in `zerver/lib/upload/__init__.py` with normal quotas and storage backends, including object cleanup on failure and ordinary attachment preview scheduling.
- [X] T022 [P] [US3] Implement the isolated image queue in new `zerver/worker/email_in_images.py` and register it in `zerver/worker/queue_processors.py`. Enforce approved exact HTTPS origins, validated connected destinations, credential-free isolated egress, no redirects, type checks and bounded time, bytes, pixels, concurrency and image count. Apply the slot deadline and terminal result rules for `Prepared content.image job slots` in `data-model.md`.
- [X] T023 [US3] Wire preparation, staging, image deadlines and final rendering into `zerver/lib/email_in.py`. Use local upload references or visible inert placeholders, remove original image sources from preview candidates, reject over-limit submissions before exposure, and commit claims with the message and delivery outcome. Enqueue ordinary thumbnail work through `zerver/worker/thumbnail.py` after commit.

## Phase 6 — US4: Manage addresses and recover misaddressed mail (P2)

**Goal** — Give authorized administrators channel controls and safe recovery for eligible unmatched mail.

**Independent test** — Copy a channel address and disable it, then confirm channel and reply posts stop. Route only eligible unmatched mail on a uniquely mapped host to the configured private channel and verify oversized-mail feedback omits the original submission.

- [X] T024 [P] [US4] Add settings contract tests for realm PATCH validation, clear and omitted values in `zerver/tests/test_realm.py` and restricted settings events in `zerver/tests/test_events.py`.
- [X] T025 [P] [US4] Add mail contract tests for catch-all precedence, ambiguous hosts, later-ineligible destinations, and redacted feedback and audit in `zerver/tests/test_email_mirror.py`.
- [X] T026 [P] [US4] Add browser control unit tests for authorized copy, toggle, eligible selection, clearing and visible status in `web/tests/stream_edit.test.cjs` and `web/tests/settings_org.test.cjs`.
- [X] T027 [US4] Add the nullable realm selection in `zerver/models/realms.py` and generate its additive migration using `manage.py`. Apply `data-model.md` to `Realm catch-all.channel` and `Realm catch-all.gateway host mapping`.
- [X] T028 [US4] Implement the realm PATCH and restricted register/event state in `zerver/views/realm.py`, `zerver/actions/realm_settings.py`, and `zerver/lib/events.py`. Validate requester access and destination eligibility on write.
- [X] T029 [US4] Resolve catch-all only for unmatched ordinary recipients in `zerver/lib/email_in.py`, after legacy routing. Recheck the host mapping and channel eligibility at publication and reuse identity, limits, content and feedback checks.
- [X] T030 [P] [US4] Add manager-only channel toggle and on-demand copy controls using the existing clipboard and translation patterns in `web/src/stream_edit.ts`, `web/src/stream_events.ts`, and new `web/templates/stream_settings/email_in_settings.hbs`.
- [X] T031 [P] [US4] Add the restricted organization channel picker, clear action and eligibility status in `web/src/settings_org.ts` and new `web/templates/settings/email_in_catch_all.hbs`.

## Phase 7 — Polish and cross-cutting verification

- [X] T032 [P] Document settings API and event changes in `zerver/openapi/zulip.yaml` and generate the matching fragment under `api_docs/unmerged.d/` using `tools/create-api-changelog`.
- [X] T033 [P] Update `docs/production/email-gateway.md`, `starlight_help/src/content/docs/message-a-channel-by-email.mdx`, `starlight_help/src/content/docs/email-notifications.mdx`, and `templates/zerver/integrations/email.md` for mailbox proof, administration, image sources, and availability. Keep shared integration content synchronized.
- [X] T034 Run the regression commands and staging scenarios in `specs/001-email-in-channel-posting/quickstart.md`. Verify upgrade defaults, cleanup, retry after commit, legacy forwarding and DM replies. Check authorized and unauthorized settings flows in the browser using `.claude/rules/ui-testing.md` and `.claude/skills/visual-test/SKILL.md`.
- [X] T035 Document deployment ordering, switch-off rollback and pilot measurement in `docs/production/email-gateway.md`, then validate operational readiness against `specs/001-email-in-channel-posting/spec.md`. Capture approved realm activation, exactly-once correctly attributed eligible posts, attachment/preview parity and first-attempt post/reply completion without collecting content or secrets. Track the three-partner Q1 2027 Cloud pilot before self-hosted Server 15.0 availability.

## Dependencies and execution order

Setup → Foundation → US1 → US2 and US3 → US4 integration → cross-cutting verification. US2 and US3 both use US1 publication. US4 settings tests and UI work can start once the foundation and relevant settings interfaces are available. Its full acceptance scenario uses US2 replies and US3 content checks. Serialize changes to shared migrations, event serialization, gateway tests and delivery logic. Generate each migration against the preceding migration in the checkout.

### Parallel examples

- **US1** — T008 gateway tests and T009 settings tests can start together after the foundation.
- **US2** — T013 notification tests and T014 inbound tests can start together against the US1 baseline.
- **US3** — T018 MIME tests and T019 upload tests can start together. After test preparation, T021 upload primitives and T022 image worker can proceed together before T023.
- **US4** — T024 settings tests, T025 mail tests and T026 control tests touch separate paths. Once their respective APIs are ready, T030 and T031 can proceed together.

## Implementation strategy

Validate US1 as the MVP with the shared intake, permissions and protected settings API before adding notification replies. Use the API to obtain and enable the route during that checkpoint. Add US2 as the next P1 increment, integrate US3 and US4, and complete staging and rollout checks before partner activation.


## Implementation notes

- The SMTP test connector signs the actual envelope recipient, stable delivery
  ID, exact verified mailbox, optional return authority, and raw message bytes.
  Test mail uses Django's capture-only backend. The gateway fixtures include
  a single-realm host and a host mapped to multiple realms.
- PostgreSQL row locks provide recoverable delivery claims. Staging keys and
  post-commit work are persisted for retries. The worker allows 20 accepted
  deliveries per verified account per minute.
- Approved image origins require a configured public IP. Downloading uses a
  dedicated queue, certificate verification for the original host, and no
  redirects. Operations must restrict the worker's egress as documented in the
  gateway guide.
- The SMTP feedback transport uses one attempt per durable intent. Delivery
  audit records distinguish pending, suppressed, sent, and failed feedback.
- Provisioning and backend verification use an isolated Ubuntu Docker checkout
  because the working-tree parent directory is unwritable and the host lacks
  Zulip's system dependencies. The feature remains default-off in the checkout.

## Local verification

- The migration check found no pending schema changes. The regression suites
  covered legacy forwarding and DM replies, verified SMTP intake, replay
  recovery, expiry, and private catch-all routing.
- Attachment tests compared original bytes and generated thumbnail metadata
  with ordinary uploads. Remote image tests exercised approved and rejected
  origins and fixture-based retrieval results.
- Browser tests exercised manager toggle and copy actions, catch-all
  selection and clearing, keyboard operation, ordinary member visibility,
  and the catch-all layout at narrow width in dark mode.
- The deployment guide records activation, rollback, and pilot measurements.
  The Q1 2027 partner pilot is a deployment milestone.
