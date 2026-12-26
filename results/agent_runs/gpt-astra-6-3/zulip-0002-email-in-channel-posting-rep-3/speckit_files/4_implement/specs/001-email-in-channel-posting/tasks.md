# Tasks: Email-In Channel Posting

**Input** [Plan](plan.md), [stories](spec.md), [research](research.md), [schema](data-model.md), [interfaces](contracts/email-in.md) and [validation](quickstart.md).

## Format and paths

Paths start at the repository root except for sibling design documents. [P] marks independent work within the groups below. Field references use proposed snake_case names for prose fields in the corresponding data-model.md entity row. Include regression coverage in each owning commit. Keep the switch off through staging review.

## Phase 1: Setup

- [ ] T001 Review docs/production/email-gateway.md and docs/subsystems/schema-migrations.md against plan.md with security, migration and subsystem owners. Confirm trusted adapter capabilities, reserved hosts, rollback and legacy compatibility before building.
- [X] T002 [P] Define default-off EMAIL_IN_ENABLED, host/realm allowlists, adapter trust, private storage, sender windows and bounded preparation and egress settings in zproject/default_settings.py.
- [X] T003 [P] Build synthetic envelope, two-realm and shared-host fixtures with a test clock, capture transport and controlled HTTP in zerver/tests/test_email_in.py per quickstart.md.

## Phase 2: Foundational prerequisites

- [X] T004 Add shared models in zerver/models/email_in.py and export in zerver/models/__init__.py following data-model.md EmailInRoute.stream, EmailInRoute.realm (derived), EmailInRoute.enabled, EmailInRoute.token, EmailInRoute.revision, EmailInRoute.updated_by and EmailInRoute.updated_at.
- [X] T005 Implement receipt identity, routing fingerprints, indexes and lifecycle in zerver/models/email_in.py per data-model.md EmailInSubmission.adapter, EmailInSubmission.delivery_id, EmailInSubmission.received_at, EmailInSubmission.host, EmailInSubmission.attempted_alias, EmailInSubmission.routing_fingerprint, EmailInSubmission.route_revision, EmailInSubmission.reply_binding, EmailInSubmission.grant_revision, EmailInSubmission.verified_mailbox, EmailInSubmission.realm, EmailInSubmission.state, EmailInSubmission.lease_deadline, EmailInSubmission.attempt_count, EmailInSubmission.posted_message_id, EmailInSubmission.raw_object_key and EmailInSubmission.expires_at. Add binding relations with their owning models.
- [X] T006 Implement durable audit records in zerver/models/email_in.py per data-model.md EmailInOutcome.submission, EmailInOutcome.event_kind, EmailInOutcome.timestamp, EmailInOutcome.sender_address, EmailInOutcome.verification_status, EmailInOutcome.resolved_user, EmailInOutcome.effective_author, EmailInOutcome.target_stream, EmailInOutcome.reference, EmailInOutcome.final_topic_fingerprint, EmailInOutcome.reason_code and EmailInOutcome.feedback_state. Generate zerver/migrations/0819_email_in.py for T004–T006 and verify constraints and legacy isolation.
- [X] T007 [P] Implement isolated original storage, audited realm-scoped staff reads, immediate unresolved disposal, retention shortening, deadline enforcement, scheduled deletion retries, orphan cleanup and overdue alerts in zerver/lib/email_in_storage.py and zerver/management/commands/cleanup_email_in.py. Exclude originals from long-lived backups.
- [X] T008 [P] Implement authenticated envelope parsing and channel/reply address grammar from contracts/email-in.md in zerver/lib/email_in_routing.py. Reserve malformed prefixes, validate host scope and token entropy/length, discard MIME assertions and redact credentials.
- [X] T009 Intercept reserved hosts before legacy validation in zerver/management/commands/send_to_email_mirror.py and zerver/lib/email_mirror_server.py even when disabled. Persist private bytes and deduplicated receipts before publishing opaque IDs on commit in zerver/lib/email_in.py. Keep untrusted SMTP and polling legacy-only.
- [X] T010 Implement leased claims, terminal guards, bounded retries, stalled and unpublished receipt reconciliation and processing-failure outcomes in zerver/worker/email_mirror.py and zerver/lib/email_in.py. Schedule reconciliation and T007 cleanup in puppet/zulip/templates/cron.template.erb. Exclude raw data from logs and dead letters.
- [X] T011 Verify concurrent duplicates, crashes, lease expiry, privacy, deletion deadlines and shortened policies, staff isolation and disabled legacy coexistence in zerver/tests/test_email_in.py and zerver/tests/test_email_mirror.py.

## Phase 3: User Story 1 - Post as myself by email (P1, MVP)

**Goal** Deliver a verified member's update exactly once under current permissions.
**Independent test** Seed an enabled private route, replay Launch dates across two realms, then remove posting rights during preparation. Expect one correct post and no unauthorized delivery.

- [X] T012 [P] [US1] Cover trusted intake, forged/multiple From, host and token mismatch, inactive and ambiguous matches, duplicate retries, revoked permissions and sender window isolation/reset in zerver/tests/test_email_in.py.
- [X] T013 [P] [US1] Cover subject normalization, both blank-topic policies, alternatives, quoted history, unintended mentions and empty mail in zerver/tests/test_email_in_content.py.
- [X] T014 [US1] Resolve the channel credential before matching one verified From against realm delivery_email in zerver/lib/email_in_routing.py. Apply atomic Redis admission by canonical mailbox across destinations with retry-safe receipt keys.
- [X] T015 [US1] Adapt zerver/lib/email_mirror.py helpers in zerver/lib/email_in_content.py for strip_from_subject, topic limits, one usable rich or plain body, Markdown formatting, quote removal and mention escaping. Reject unsupported file-bearing mail until US4.
- [X] T016 [US1] Wire bounded preparation in zerver/worker/email_in.py and register it in zerver/worker/queue_processors.py. Preflight identity and access before content work, record rejection reasons and keep network work outside intake and transactions.
- [X] T017 [US1] Finalize in zerver/lib/email_in.py using checked sends from zerver/actions/message_send.py. Lock receipt then route, refresh switch, revision, account, archive, private membership and topic rights, commit message ID and outcome atomically and defer effects until commit.

## Phase 4: User Story 2 - Manage channel addresses (P1)

**Goal** Give managers independent control over stable channel addresses.
**Independent test** Copy public and private addresses, rename one, replace the other and disable one during preparation. Only current enabled addresses work.

- [X] T018 [P] [US2] Test settings GET, address POST and enablement PATCH for role/access boundaries, null initial state, stale revisions, rename, rotation and queued disable/re-enable in zerver/tests/test_email_in_settings.py.
- [X] T019 [P] [US2] Test control visibility, copy, confirmation, stale refresh and legacy coexistence in web/tests/stream_edit.test.cjs.
- [X] T020 [US2] Implement lazy provisioning, locked revision checks, replacement and administrator enablement in zerver/actions/email_in.py using the T017 lock order. Keep tokens out of subscription events.
- [X] T021 [US2] Register both API and web routes in zproject/urls.py and implement manager reads/replacement and admin toggle in zerver/views/streams.py with standard inaccessible errors, no caching and log redaction. Document all three operations in zerver/openapi/zulip.yaml with matching tools/create-api-changelog entry and feature level.
- [X] T022 [US2] Add localized state, provisioning, copy, confirmed replacement, administrator toggle and mutation/conflict refresh in web/src/stream_edit.ts and web/templates/stream_settings/email_in.hbs alongside legacy controls. Document roles in starlight_help/src/content/docs/email-in.md.

## Phase 5: User Story 3 - Reply in the right topic (P2)

**Goal** Preserve recipient and live conversation across repeated replies.
**Independent test** Rename the last displayed message's topic and reply twice weeks later with changed subjects. Both follow the rename. Forwarded replies disclose nothing.

- [X] T023 [P] [US3] Test unique notification addresses, last displayed reference, disabled issuance and unchanged DM behavior in zerver/tests/test_email_notifications.py.
- [X] T024 [P] [US3] Test distinct versus replayed replies, renames, deletion, moves, forwarding, revocation, lost access and route disable during preparation in zerver/tests/test_email_in.py.
- [X] T025 [US3] Add indexed bindings and receipt relation in zerver/models/email_in.py with a generated migration via manage.py per data-model.md EmailInReply.token_digest, EmailInReply.realm, EmailInReply.original_stream_id, EmailInReply.recipient, EmailInReply.reference_message_id, EmailInReply.issued_at and EmailInReply.revoked_at.
- [X] T026 [US3] Issue eligible per-recipient Reply-To bindings in zerver/lib/email_notifications.py without changing notification selection or cadence. Implement realm-scoped revocation by ID in zerver/management/commands/revoke_email_in_reply.py.
- [X] T027 [US3] Resolve reusable replies in zerver/lib/email_in_routing.py and lock binding and reference after route in zerver/lib/email_in.py. Recheck verified recipient, original channel, current read/send rights and live topic at commit, ignoring subject and denying invalid bindings without diversion.

## Phase 6: User Story 4 - Receive complete partner and ticket updates (P2)

**Goal** Deliver attributed external reports with ordinary upload access and in-place previews.
**Independent test** Grant one channel and compare a multipart report to an in-app upload for identity, hashes, access and previews. Repeat elsewhere and after revocation.

- [X] T028 [P] [US4] Test grants GET/POST/DELETE, bot and realm validation, denied member precedence, escaped attribution and queued revoke/regrant in zerver/tests/test_email_in_settings.py. Test admin controls in web/tests/stream_edit.test.cjs.
- [X] T029 [P] [US4] Test MIME limits, atomic rejection, filename and byte parity, download permissions, CID reuse, thumbnails and abandoned uploads in zerver/tests/test_email_in_content.py.
- [X] T030 [P] [US4] Test approved origins, blocked redirects, address changes, invalid images, resource bounds and placeholders in zerver/tests/test_email_in_images.py.
- [X] T031 [US4] Add grants and shared policy with migrations via manage.py in zerver/models/email_in.py per data-model.md EmailInGrant.route, EmailInGrant.canonical_mailbox, EmailInGrant.label, EmailInGrant.integration_bot, EmailInGrant.revision, EmailInGrant.revoked_at and data-model.md EmailInRealmPolicy.realm, EmailInRealmPolicy.recovery_enabled, EmailInRealmPolicy.recovery_stream, EmailInRealmPolicy.integration_user, EmailInRealmPolicy.approved_image_origins.
- [X] T032 [US4] Implement locked administrator grant actions in zerver/actions/email_in.py and scoped list/create/revoke endpoints in zerver/views/streams.py and zproject/urls.py. Pair zerver/openapi/zulip.yaml changes with tools/create-api-changelog and feature level.
- [X] T033 [US4] Add localized administrator grant management in web/src/stream_edit.ts and web/templates/stream_settings/email_in.hbs and explain external identity in starlight_help/src/content/docs/email-in.md.
- [X] T034 [US4] Resolve only unmatched verified senders through channel grants in zerver/lib/email_in_routing.py. Lock and revalidate grant revision and bot permissions after route in zerver/lib/email_in.py and prefix escaped label and mailbox.
- [X] T035 [P] [US4] Implement bounded public and realm-approved image retrieval in zerver/lib/email_in_images.py using zerver/lib/outgoing_http.py. Enforce exact origin, deployment ranges, DNS and connected peer checks per hop, credentials and metadata exclusions, format and decoded dimension checks.
- [X] T036 [P] [US4] Validate MIME structure, aggregate and individual limits, decoded files and names in zerver/lib/email_in_content.py. Stage normal author uploads, map CID before conversion and link remaining attachments once.
- [X] T037 [US4] Integrate preparation in zerver/worker/email_in.py with in-place uploads, ordinary thumbnails, visible missing-image placeholders, file-only acceptance and placeholder-only rejection. Clean temporary derivatives and unclaimed uploads on failure or retry in zerver/lib/email_in_storage.py.

## Phase 7: User Story 5 - Recover failed deliveries (P3)

**Goal** Divert only eligible unknown aliases and give safe, actionable feedback.
**Independent test** Compare a typo on a single-realm host with oversized mail, invalid credentials and ambiguous hosts. Only the typo diverts. Inspect notices and restricted outcomes.

- [X] T038 [P] [US5] Test realm policy GET/PATCH, origin validation, restricted default channel, deleted targets, bot access and non-admin denial in zerver/tests/test_email_in_settings.py.
- [X] T039 [P] [US5] Cover diversion exclusions, every failure reason, redaction after lost access or expiry, suppression, provider retries and audit isolation in zerver/tests/test_email_in_feedback.py.
- [X] T040 [US5] Add outbox in zerver/models/email_in.py and migrate via manage.py per data-model.md EmailInFeedback.submission, EmailInFeedback.kind, EmailInFeedback.delivery_key, EmailInFeedback.retry_time and EmailInFeedback.status.
- [X] T041 [US5] Implement realm-admin policy validation and default #email resolution in zerver/actions/email_in.py and expose both routes in zerver/views/realm.py and zproject/urls.py. Document in zerver/openapi/zulip.yaml with tools/create-api-changelog and matching feature level.
- [X] T042 [US5] Route only eligible active members' ordinary unknown aliases on single-realm hosts in zerver/lib/email_in.py. Recheck locked policy, private admin-only membership, enabled route and bot permission at send. Include sanitized destination and attribution or reject safely.
- [X] T043 [US5] Commit feedback intent or suppression with terminal outcomes in zerver/lib/email_in.py. Dispatch via zerver/worker/email_in.py with stable provider keys, bounded retries, verified returns, automation/bounce suppression, authorized live excerpts and generic fallback per contracts/email-in.md.
- [X] T044 [US5] Expose operator-only scoped outcome reporting in zerver/management/commands/report_email_in.py including feedback transitions, unresolved fields and retained send-time identifiers. Document corrections and diversion in starlight_help/src/content/docs/email-in.md.

## Phase 8: Polish and cross-cutting concerns

- [X] T045 [P] Document adapter provisioning, scheduled jobs, queue bounds, retention, egress approval, monitoring and switch rollback preserving reserved hosts, cleanup and bindings in docs/production/email-gateway.md.
- [X] T046 [P] Run quickstart.md backend suites plus all new test modules, Node tests and ./tools/lint. Exercise real handlers under crash/replay and verify zero unauthorized posts or disclosures.
- [X] T047 [P] Run quickstart.md browser scenarios against web/src/stream_edit.ts with keyboard, translations, narrow widths and both themes. Verify administrator workflows and ordinary subscriber denial.
- [ ] T048 Gate each staged partner rollout on quickstart.md evidence and review. Track queue age, feedback and deletion failures, stop on isolation failure and reconcile SC-001–SC-005 from spec.md over 30 days before Server 15.0 expansion.

## Dependencies and execution order

Setup → foundation → US1 → {US2, US3, US4} → US5 → polish. US3 and US4 can use seeded settings independently of US2. Integrate shared routing, models, migrations and UI edits serially in listed order. US5 uses US4 policy and content, and verifies all earlier rejection paths. Run T002 and T003 after T001, T007 and T008 after T006, and T045–T047 before T048.

## Parallel examples by story

| Story | Independent work |
| --- | --- |
| US1 | T012 intake and T013 content |
| US2 | T018 API and T019 web |
| US3 | T023 issuance and T024 delivery |
| US4 | T028–T030 contract suites, then T035 and T036 after T034 |
| US5 | T038 policy and T039 notices |

## Implementation strategy

Validate US1 first with seeded routes in a disposable environment. Add self-service settings, replies, complete reports and recovery incrementally. Run each independent test before advancing. Keep API documentation and tests with their implementation and verify migration ordering after integration. The MVP is an internal checkpoint. Enable pilot traffic only after the complete staging checks.


## Implementation evidence and rollout gates

- T001. No owners were available for signoff. The implementation assumes a restricted local adapter, dedicated reserved hosts and independent mailbox verification. All new models are in one additive migration. Existing addresses are not migrated. Keep the switch off until the security, migration and mail owners confirm the deployment configuration.
- T009–T010. The trusted path uses the existing management command and an automatically discovered queue with its own worker. The legacy SMTP and polling paths cannot supply verification. Puppet schedules the maintenance command through the existing cron resource.
- T021–T041. The eight operations share a dedicated view module and a single API changelog entry. The help article uses the Help Center's tracked MDX format. The deployment supplies a provider with idempotent feedback submission.
- T046. Local verification covered the migration, backend suites, API schema, Node tests and scoped lint. Repository-wide gitlint has no upstream/main ref in this checkout. Local tests cannot establish the production isolation and delivery targets.
- T047. Puppeteer exercised keyboard provisioning and administrator enablement with a disposable test configuration. Reviewed normal and narrow dark screenshots. Node and Django tests check visibility and permission denial. A German-language session verified the replacement confirmation and keyboard cancellation. The partner participant exercise remains part of T048.
- T048. Rollout is blocked pending owner review, partner access and the 30-day evidence in quickstart.md. No partner was enabled and no pilot metrics were inferred from synthetic data.
