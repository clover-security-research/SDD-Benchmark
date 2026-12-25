# Tasks: Email-In Channel Posting

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/email-in.md) and [acceptance matrix](quickstart.md).

## Format and path conventions

Paths start at the repository root except design links, which are relative to this file. [P] marks independent work within a ready batch. Story labels match spec.md. The model table names fields in prose. Each data-model.md citation below refers to the named record row, using snake_case for its field phrases and expanding grouped IDs and times. These are planning names. Generate migration filenames with Django.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 [P] Define default-off EMAIL_IN_ENABLED, Cloud realm selection, dedicated hosts, adapter trust, storage, rate, size, fetch and retry settings in zproject/default_settings.py following research.md.
- [X] T002 [P] Build disposable two-realm fixtures, trusted receipt factory, MIME samples, controlled clock, private store and captured return transport in zerver/tests/email_in_helpers.py per quickstart.md.

## Phase 2: Foundational (Blocking Prerequisites)

**Goal** Establish durable processing and privacy boundaries before connecting any producer.

- [X] T003 Implement the ledger and operator audit models in zerver/models/email_in.py per data-model.md — EmailDelivery.receipt_key, EmailDelivery.envelope_fingerprint, EmailDelivery.received_time, EmailDelivery.verification_status, EmailDelivery.normalized_sender, EmailDelivery.realm_id, EmailDelivery.profile_id, EmailDelivery.stream_id, EmailDelivery.route_kind, EmailDelivery.rate_decision, EmailDelivery.lease_expiry, EmailDelivery.attempts, EmailDelivery.state, EmailDelivery.reason, EmailDelivery.posted_message_id, EmailDelivery.posted_time, EmailDeliveryEvent.delivery_id, EmailDeliveryEvent.timestamp, EmailDeliveryEvent.sender_address, EmailDeliveryEvent.realm, EmailDeliveryEvent.profile, EmailDeliveryEvent.target_ids, EmailDeliveryEvent.outcome and EmailDeliveryEvent.reason_code.
- [X] T004 Add private storage metadata and transactional outbox models in zerver/models/email_in.py per data-model.md — EmailOriginal.receipt, EmailOriginal.realm, EmailOriginal.object_key, EmailOriginal.expiry, EmailFeedback.delivery, EmailFeedback.type, EmailFeedback.state, EmailFeedback.provider_idempotency_key and EmailFeedback.send_time. Export models in zerver/models/__init__.py and generate additive migrations in zerver/migrations/.
- [X] T005 [P] Implement private MIME and envelope storage, audited realm-scoped staff reads and immediate unresolved cleanup in zerver/lib/email_in_storage.py. Schedule receipt-based seven-day default deletion including failed work and temporary derivatives in zerver/management/commands/purge_email_in.py.
- [X] T006 [P] Implement fingerprint-checked reservation, renewable claims, terminal replay protection, atomic outcome/event/outbox writes and operator-only redacted history in zerver/actions/email_in_delivery.py. Schedule broker recovery, expired lease reclamation and bounded retry exhaustion in zerver/management/commands/reconcile_email_in.py.
- [X] T007 [P] Implement authenticated versioned reference validation and exact single From attestation in zerver/lib/email_in_adapter.py per contracts/email-in.md. Ignore untrusted assertions, capture all recipients before splitting and keep secrets out of logs.
- [X] T008 Exercise concurrent reservation, conflicting fingerprints, crashes, broker outages, exhaustion, operator isolation, explicit nulls and expiry without lost evidence in zerver/tests/test_email_in_delivery.py.

**Checkpoint** A simulated retry leaves one terminal outcome and no sensitive audit payload.

## Phase 3: User Story 1 - Post as yourself from email (P1) 🎯 MVP

**Goal and independent test** Enable a private route through fixtures. Verify one attributed Launch dates post, then remove access and resend with a fresh receipt. Expect no post or recovery. Repeat with a grant limited to that channel.

### Tests

- [X] T009 [P] [US1] Cover contracts/email-in.md ingress and queue events in zerver/tests/test_email_in.py including overlapping realms, ambiguous recipients, malformed reserved routes, inactive or multiple senders, service identities, topic policy, revocation races, shared rate reset and replay after commit.
- [X] T010 [P] [US1] Cover grant collisions, external identity display and privacy, account restrictions, last revocation and live/historical five-guest billing boundaries in zerver/tests/test_email_in_grants.py and corporate/tests/test_email_in_billing.py.

### Implementation

- [X] T011 [US1] Add route and grant models in zerver/models/email_in.py and external marker in zerver/models/users.py per data-model.md — ChannelEmailAddress.stream, ChannelEmailAddress.realm, ChannelEmailAddress.token, ChannelEmailAddress.enabled, ExternalEmailGrant.realm, ExternalEmailGrant.normalized_mailbox, ExternalEmailGrant.stream, ExternalEmailGrant.email_only_guest_profile, ExternalEmailGrant.approving_admin, ExternalEmailGrant.granted_time, ExternalEmailGrant.revoked_time and ExternalEmailGrant.external_marker. Export in zerver/models/__init__.py and generate migrations in zerver/migrations/.
- [X] T012 [P] [US1] Implement locked lazy route creation, rename stability, deletion non-reuse, independent admin toggles and both gates in zerver/actions/email_in_channels.py. Validate realm agreement and channel access on every operation.
- [X] T013 [P] [US1] Implement scoped grant, subscription and revocation actions in zerver/actions/email_in_grants.py with mailbox collision checks in both account creation paths, server-controlled external suffix and hidden mailbox in zerver/actions/create_user.py and zerver/lib/users.py.
- [X] T014 [P] [US1] Block external login, API credentials, invitations, ordinary subscription changes and promotion in zproject/backends.py, zerver/views/auth.py, zerver/actions/invite.py, zerver/actions/streams.py and zerver/actions/users.py.
- [X] T015 [P] [US1] Exclude marked guests from current and historical seat calculations in corporate/lib/stripe.py and analytics/lib/counts.py.
- [X] T016 [US1] Resolve realm from host and route evidence before active delivery_email or scoped grant lookup in zerver/lib/email_in_routing.py. Reject conflicts, mismatched tokens and reserved invalid forms. Charge normalized sender once per receipt across destinations before route rejection via Redis in zerver/lib/rate_limiter.py.
- [X] T017 [US1] Implement bounded plain-text decoding, escaped body and trimmed subject in zerver/lib/email_in_content.py. Reject unsupported payloads safely until US4. In zerver/actions/message_send.py and zerver/actions/email_in_send.py lock delivery and route records, repeat gates, grant, archive, subscription and access checks, enforce final topic creation/reply rules via check_message and commit do_send_messages with outcome atomically.
- [X] T018 [US1] Dispatch dedicated-domain receipts before legacy validation in zerver/lib/email_mirror_server.py, reserve before enqueue and branch before legacy timeout in zerver/worker/email_mirror.py. Connect leased processing in zerver/worker/email_in.py and verify unchanged legacy fixtures in zerver/tests/test_email_mirror.py.

**Checkpoint** Run T009–T010 with fixtures. Keep rollout off until feedback and remaining acceptance checks pass.

## Phase 4: User Story 2 - Manage channel addresses (P1)

**Goal and independent test** Copy distinct addresses for two channels, enable and rename one, queue mail, disable it and resume. Verify neither delivery nor settings leakage to the other channel.

- [X] T019 [P] [US2] Test stream GET/PATCH and grant GET/POST/DELETE contracts in zerver/tests/test_email_in_api.py including manager/admin differences, hidden versus absent targets, scoped IDs, no caching, 400 and 403 responses.
- [X] T020 [P] [US2] Test visibility, independent state, copy, grant changes, save errors and reopen refresh in web/tests/stream_edit.test.cjs.
- [X] T021 [US2] Bind stream and grant actions in zerver/views/email_in.py and zproject/urls.py per contracts/email-in.md with authenticated form parameters, CSRF, translated Zulip envelopes and no token broadcasts or caching.
- [X] T022 [P] [US2] Document stream and grant endpoints in zerver/openapi/zulip.yaml and api_docs/email-in.md with matching feature-level notes and api_docs/unmerged.d/ entry generated by tools/create-api-changelog.
- [X] T023 [P] [US2] Wire web/src/stream_settings_api.ts and web/src/stream_edit.ts to web/templates/stream_settings/stream_settings.hbs for accessible copy/status, admin toggle and grant management separate from mirrors. Clear stale secrets on channel change and surface save failures.

**Checkpoint** Verify authorized and unauthorized views and disabled queued delivery. Repeat with replies after US3.

## Phase 5: User Story 3 - Reply in context (P2)

**Goal and independent test** Reply weeks later to two notifications with identical edited subjects. Verify distinct current discussions and reject a forwarded reply from another user.

- [X] T024 [P] [US3] Test notification contract, grouped last message, recipient uniqueness, retry stability and unchanged selection, body, DM and disabled behavior in zerver/tests/test_email_notifications.py.
- [X] T025 [P] [US3] Test repeated fresh replies, changed mailbox, forwarding, topic rename, deletion, cross-channel moves, concurrent disable and denied replies without recovery in zerver/tests/test_email_in_replies.py.
- [X] T026 [US3] Add bindings in zerver/models/email_in.py per data-model.md — EmailReplyAddress.token_digest, EmailReplyAddress.notification_delivery_key, EmailReplyAddress.realm, EmailReplyAddress.recipient, EmailReplyAddress.original_stream, EmailReplyAddress.message_id and EmailReplyAddress.created_time. Export in zerver/models/__init__.py and migrate in zerver/migrations/.
- [X] T027 [US3] Resolve reusable reply tokens in zerver/lib/email_in_routing.py and lock referenced context in zerver/actions/email_in_send.py. Match verified recipient, ignore subject, follow current topic and invalidate bindings on deletion or cross-stream movement including moves back in zerver/actions/message_edit.py and zerver/actions/message_delete.py.
- [X] T028 [US3] Issue recipient-specific Reply-To for eligible channel notifications in zerver/lib/email_notifications.py only after consumer readiness. Bind last included message, preserve create_missed_message_address elsewhere and reuse prepared notification on transport retry.

**Checkpoint** Run T024–T025 and the US2 disable scenario with outstanding addresses.

## Phase 6: User Story 4 - Share ticket evidence (P2)

**Goal and independent test** Compare a multipart ticket with direct uploads for identical PDF bytes, inline image order, previews and outsider access. Fail one image and retain the other evidence.

- [X] T029 [P] [US4] Test alternatives, unsafe markup, cid order, filenames, quota, atomic oversize failure, cleanup, file bytes and preview/access parity in zerver/tests/test_email_in_media.py.
- [X] T030 [P] [US4] Test approved internal pins, realm isolation, redirects, DNS changes, blocked addresses, credential omission, resource bounds and placeholders in zerver/tests/test_email_in_images.py.
- [X] T031 [P] [US4] Extend zerver/lib/email_in_content.py to select sanitized HTML or plain text once, preserve paragraphs, links and lists, escape unintended markup and map Content-ID and remote references in document order.
- [X] T032 [P] [US4] Implement bounded credential-free OutgoingSession downloads in zerver/lib/email_in_images.py and zerver/lib/outgoing_http.py. Validate scheme, host, port and resolved addresses each hop and enforce at connection via proxy with isolated realm-specific exact-host and pinned internal policy.
- [X] T033 [US4] Stage supported parts by receipt and part in zerver/lib/email_in_uploads.py using zerver/lib/upload/ and ordinary thumbnail processing. Validate decoded limits, filenames, types and quotas before publication. Clean abandoned uploads on failure and lease loss.
- [X] T034 [US4] Integrate worker-side fetch, thumbnails, in-place placeholders, links and ordered substitution in zerver/worker/email_in.py before final authorization in zerver/actions/email_in_send.py. Keep network work outside locks and claim files only with successful send.

**Checkpoint** Run T029–T030 and upload and thumbnail regressions with controlled hosts.

## Phase 7: User Story 5 - Recover misaddressed mail (P3)

**Goal and independent test** Send an unknown alias and oversized mail. Expect one labeled review post and confirmation, then one safe limit error without a partial post.

- [X] T035 [P] [US5] Test realm GET/PATCH visibility, restricted targets, default pinning, deletion/name reuse, shared-host ambiguity, ordinary move rights and all non-recoverable routes in zerver/tests/test_email_in_recovery.py.
- [X] T036 [P] [US5] Test feedback contract for malformed, denied, unknown, oversized and throttled attempts, excerpt redaction, changed visibility, loops, uncertain provider sends and audit completeness in zerver/tests/test_email_in_feedback.py.
- [X] T037 [P] [US5] Test review selector permissions, nullable state, refresh and errors in web/tests/settings_org.test.cjs.
- [X] T038 [US5] Add review settings in zerver/models/email_in.py per data-model.md — EmailInSettings.realm, EmailInSettings.review_stream_id and EmailInSettings.initialized. Export in zerver/models/__init__.py and migrate in zerver/migrations/. Pin restricted #email once at activation in zerver/actions/email_in_channels.py.
- [X] T039 [US5] Implement authenticated realm settings GET/PATCH in zerver/views/email_in.py and zproject/urls.py per contracts/email-in.md. Document in zerver/openapi/zulip.yaml and api_docs/email-in.md with matching tools/create-api-changelog entry in api_docs/unmerged.d/.
- [X] T040 [P] [US5] Add restricted review selector in web/src/settings_org.ts and web/templates/settings/organization_settings_admin.hbs with visibility checks, refresh and translated errors.
- [X] T041 [P] [US5] Route only unmatched aliases with trusted realm context once through normal send checks in zerver/lib/email_in_routing.py and zerver/actions/email_in_send.py. Prefix escaped safe alias, record recovery and retain ordinary move permissions.
- [X] T042 [US5] Render recovery confirmation or actionable verified-only error in zerver/lib/email_in_feedback.py. Recheck target visibility, include applicable limit/reset, sanitize available plain excerpts before truncating to 500 characters and suppress unverified, automated, null-path and delivery-report returns.
- [X] T043 [US5] Dispatch after commit in zerver/worker/email_in.py and reconcile uncertain sends by provider key in zerver/management/commands/reconcile_email_in.py. Record sent, failed and suppressed events, keeping rendering inputs within original expiry.

**Checkpoint** Run T035–T037 and verify denied posts and invalid replies never reach review.

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T044 [P] Update starlight_help/src/content/docs/message-a-channel-by-email.mdx, starlight_help/src/content/docs/using-zulip-via-email.mdx and templates/zerver/integrations/email.md per docs/documentation/helpcenter.md for controls, grants, replies, limits, recovery and mirror differences.
- [X] T045 [P] Document trusted adapter deployment, legacy-only plain IMAP, proxy isolation, expiry schedules, queue age, failures, duplicate suppression and purge lag in docs/production/email-gateway.md. Require security, billing, migration and API review, then schema, workers, producers and individual pilots. Roll back routing first while preserving outstanding-address rejection and purge.
- [X] T046 [P] Verify web/src/stream_edit.ts and web/src/settings_org.ts using .claude/rules/ui-testing.md and visual-test across sizes, themes, languages, keyboard flows and unauthorized views.
- [X] T047 Run all commands and end-to-end cases in specs/001-email-in-channel-posting/quickstart.md plus every new backend module above. Verify expiry, retained posts/files, complete safe audit, zero disclosures and zero unauthorized posts.
- [X] T048 Prepare the pilot scorecard in docs/production/email-gateway.md using specs/001-email-in-channel-posting/quickstart.md SC-001–005 criteria. During approved rollout track all three named partners for 30 days, unaided post/reply clarity, file and preview parity and at least 98% correct exactly-once delivery within 24 hours including failures and missing receipts as misses. Report recovery separately.

## Dependencies & Execution Order

Setup → foundation → US1 → {US2, US3, US4} → US5 → final verification → approved pilot measurement.

US2 uses US1 controls, US3 uses its locked send path and US4 uses its worker. These stories can use fixtures independently. Serialize shared routing/send edits in US3 and US4. US5 integrates all route outcomes, media limits and management conventions. Within each phase write requested tests first, then schema, actions, interfaces and integration. Pair tests with implementation in each coherent commit and run focused lint and tests before committing.

## Parallel examples by user story

| Story | Independent work |
| --- | --- |
| US1 | T009 and T010 together, then T012–T015 after T011 |
| US2 | T019 and T020 together, then T022 and T023 after T021 |
| US3 | T024 and T025 together before T026 |
| US4 | T029 and T030 together, then T031 and T032 |
| US5 | T035–T037 together, then T040 and T041 after T039 |

## Implementation Strategy

Demonstrate US1 first with fixture-configured plain mail in a disposable realm. Add manager controls, replies and media incrementally, rerunning prior checkpoints after shared changes. Complete recovery and feedback before pilot activation. Use quickstart.md for release evidence and keep direct messages, mailbox management and threading UI outside scope.

## Implementation notes

- The existing mirror model already uses the name ChannelEmailAddress. The independent posting model is EmailInChannelAddress. The guest marker is UserProfile.is_email_only. External mailboxes stay on grants, with synthetic profile addresses.
- PostgreSQL stores private originals separately from uploads. SMTP relay delivery uses a signed transport header bound to the complete envelope and canonical MIME. The feedback transport and isolated image proxies are deployment configuration.
- Verification used a disposable PostgreSQL cluster on port 55832 because the provisioned development cluster rejected the checkout's database credentials. Browser checks used English and German, wide and narrow windows, light and dark themes, keyboard focus, channel toggling, grant approval and revocation, and the review selector. Permission tests cover unauthorized views.
- The pilot scorecard is in docs/production/email-gateway.md. Live partner measurements are conditional on rollout approval and have not been collected.
- T047 verification passed 278 backend tests, the Node suite, browser exercises, migration checks and changed-file lint excluding gitlint. Full lint encountered a missing upstream/main ref and reported a documentation formatting warning that was corrected and rechecked. The deployment-specific relay, return provider and proxy policies still require site acceptance.
- T048 completion covers preparation of the pilot scorecard. No rollout was authorized in this implementation step.
