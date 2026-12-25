---
description: "Implementation tasks for Message Review"
---

# Tasks: Message Review

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [client contract](contracts/client-api.md), [email and classifier contracts](contracts/email-and-classifier.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. New modules and migrations below use proposed filenames. Field citations use the relation and field descriptions in the data model, which does not prescribe ORM attribute names. Each story starts with its acceptance tests. Exercise failures before implementing the behavior and run those tests again with the implementation.

## Phase 1: Setup

- [ ] T001 Establish the gated implementation baseline in `zproject/default_settings.py` and `zerver/lib/message_review.py`: resolve the realm's message_review rollout flag and configure admission capacity per [data-model.md](data-model.md) `Server setting.Maximum pending items per sender`. Keep human review independent of external services. Identify integration, scheduled and interactive callers of `zerver/actions/message_send.py` before changing its return contract.

## Phase 2: Foundational storage and authorization

- [ ] T002 Define configuration in `zerver/models/streams.py`, `zerver/models/realms.py`, `zerver/models/users.py` and `zerver/models/message_review.py` per [data-model.md](data-model.md): `Stream.Review policy`, `Stream.reviewer permission group`, `Stream.skip-review group`, `Stream.classifier mode`, `Stream.classifier service FK`, `Realm.default classifier service`, classifier service ID, realm, name and destination under `Realm`, and `UserProfile.Reviewer push and digest preferences`. Reuse existing group settings and waiting period logic.
- [ ] T003 Define the lifecycle relations in `zerver/models/message_review.py` and register them in `zerver/models/__init__.py`. Implement [data-model.md](data-model.md) fields `Held item.Independent primary key`, `Held item.realm`, `Held item.stream`, `Held item.sender`, `Held item.sending client`, `Held item.server submission time`, `Held item.current revision number`, `Held item.lifecycle state`, `Held item.claimer`, `Held item.claim start`, `Held item.last activity`, `Held item.latest classifier summary and revision`, `Held item.decision time`, `Held item.actor kind and optional user`, `Held item.decision source`, `Held item.private rejection reason` and `Held item.approved message reference`. Preserve the outcome after ordinary deletion.
- [ ] T004 Implement revision identity, file references and ordered history in `zerver/models/message_review.py` per [data-model.md](data-model.md): `Held revision.item`, `Held revision.revision`, `Held revision.author`, `Held revision.created time`, `Held revision.topic`, `Held revision.Markdown`, `Held revision.rendered content`, `Held revision.rendering version`, `Revision attachment.revision`, `Revision attachment.attachment`, `History.Item`, `History.ordered sequence`, `History.timestamp`, `History.action`, `History.actor kind/user`, `History.decision source`, `History.relevant revision`, `History.previous/new owner`, `History.optional transfer note` and `History.verdict/error or reason`.
- [ ] T005 Add indexed due work and idempotent reservations in `zerver/models/message_review.py` per [data-model.md](data-model.md) “Asynchronous records and retention” (work.idempotency key, work.due time, classifier work.service/item/revision/attempt, alert ledger.item/recipient/trigger/delivery channel, sender reminder.item and reviewer dispatch.recipient/type/time). Generate additive migrations starting at `zerver/migrations/0819_message_review.py` for T002–T005, including uniqueness, lookup and deadline indexes and existing-channel defaults. Verify forward migration with `tools/test-migrations`.
- [ ] T006 Centralize current realm, sender, channel reviewer, delegate and audited administrator access in `zerver/lib/message_review.py`. Build sender/reviewer projections, available actions, cursor selection and counts from the same authorized relations. Apply current rights to each page and redact private history fields.
- [ ] T007 Protect originals, inline files, thumbnails, cached media and historical revisions through `zerver/lib/attachments.py`, `zerver/lib/upload/local.py` and `zerver/lib/upload/s3.py`. Honor valid independent file references, retain held-only uploads during cleanup and ensure cached access respects revocation.
- [ ] T008 Build the shared locked mutation and due-work dispatcher in `zerver/actions/message_review.py`, `zerver/worker/message_review.py` and `zerver/management/commands/process_message_review.py`. Recheck database time, rights, lifecycle, lease and expected revision under lock, append history atomically and enqueue after commit. Support retry-safe periodic recovery and enforce expiry even when sweep execution is late.

## Phase 3: US1 — Let a new member ask a question (P1, MVP)

**Independent test.** In #help with a seven-day waiting period, send a file as a two-day-old member, reconnect, claim as reviewer, edit the topic and file, then withdraw. Check the sender's position and status, the reviewer's live revision and removal, and the subscriber's inability to read any pending text or file.

- [ ] T009 [P] [US1] Cover admission, settings, claimed edits, withdrawal, API negotiation, omission from ordinary surfaces, generic alerts and concurrent quota/claim boundaries in `zerver/tests/test_message_review.py`. Exercise all policies, role exemptions, bot owners and age equality using the quickstart matrix.
- [ ] T010 [P] [US1] Cover historical/shared/private uploads, thumbnails and cleanup with both backends in `zerver/tests/test_upload_local.py` and `zerver/tests/test_upload_s3.py`.
- [ ] T011 [P] [US1] Specify response/event arrival permutations and reconnect/withdraw UI behavior in `web/tests/message_review.test.cjs`.
- [ ] T012 [US1] Extend channel settings updates and reads in `zerver/views/streams.py` and `zerver/actions/streams.py` with administrator authorization, atomic policy/group validation and actor plus old/new entries per [data-model.md](data-model.md) `Realm audit.Settings changes`. Add the Permissions controls and opt-in #general suggestion for new open-sign-up organizations in `web/src/stream_edit.ts` and `web/src/message_review_onboarding.ts`.
- [ ] T013 [US1] Intercept validated sends before publication in `zerver/actions/message_send.py`, `zerver/views/message_send.py` and scheduled execution in `zerver/actions/scheduled_messages.py`. Apply policy/exemptions, negotiate allow_message_review, serialize quota and revision creation, correlate local_id, and return the contract's distinct held result or upgrade/limit error. Preserve ordinary sends at capacity and support sends without event registration.
- [ ] T014 [US1] Implement mine/queue list, detail, history, edit, withdraw, claim, claimer activity and release in `zerver/views/message_review.py`, `zerver/actions/message_review.py` and `zproject/urls.py`. Keep original position and claim on edit, handle administrative release, inactivity and permission loss, and end claims and free capacity on withdrawal.
- [ ] T015 [US1] Emit content-free initial mention/group/alert-word notifications via enabled desktop, email and push channels in `zerver/actions/message_review_notifications.py` and `web/src/notifications.ts`. Reserve per trigger/recipient/transport, link only to the accessible channel and keep private metadata out of URLs and jobs.
- [ ] T016 [US1] Implement negotiated registration snapshots, personalized counts and sequenced post-commit add/update/remove events in `zerver/lib/events.py` and `zerver/lib/event_schema.py`. Invalidate reviewer detail, revoke access on membership/ownership changes and compare folded events to fresh registration in `zerver/tests/test_events.py`.
- [ ] T017 [US1] Integrate compose, ordered sender placeholders, pending edits, withdrawal and optional local restore in `web/src/compose.ts` and `web/src/message_review.ts`. Reconcile held response and event in either order, deduplicate reconnect results and discard revoked/stale detail. Keep held rows outside ordinary message indexes.
- [ ] T018 [US1] Build the eligible reviewer's live sidebar count, empty state, oldest-first paginated queue, item detail/history and claim/release controls in `web/src/message_review_queue.ts`, `web/templates/message_review_queue.hbs` and `web/styles/message_review.css`. Render the client contract's projection, renew leases on active interaction and update the sender's status.

## Phase 4: US2 — Decide what the channel receives (P1)

**Independent test.** Approve the latest revision of one submission and reject another with a private reason. Check one ordinary message with original attribution and time, zero ordinary messages for the rejection, and no repeated mention alert.

- [ ] T019 [P] [US2] Exercise decisions, authorization, per-item bulk results, posting-rights loss and approve/withdraw/expiry races using separate PostgreSQL connections in `zerver/tests/test_message_review_decisions.py`.
- [ ] T020 [P] [US2] Test 14-day expiry, 30-day retention, audited access, shared file survival and job replay with a controlled clock in `zerver/tests/test_message_review_retention.py`.
- [ ] T021 [US2] Implement atomic claim-and-decide, approval through ordinary delivery, private rejection notice and metadata-only audit in `zerver/actions/message_review.py` and `zerver/actions/message_send.py` per [data-model.md](data-model.md) `Realm audit.decisions keyed by held ID and attribution`. Publish current content/files as original sender/client/time after posting revalidation, suppress only previously emitted triggers and leave failed publications pending.
- [ ] T022 [US2] Expose decide and ordered bulk_decide in `zerver/views/message_review.py` and `zproject/urls.py`. Validate the entire bounded distinct-entry envelope first, transact each selection separately, and report individual stale, inaccessible or resolved outcomes safely.
- [ ] T023 [US2] Implement automatic rejection, audit-only retained payload access and due purge in `zerver/worker/message_review.py` and `zerver/actions/message_review.py`. Remove redundant published/withdrawn payloads and purge all rejected versions, history payloads, jobs and exclusive files at deadline while preserving content-free receipts.
- [ ] T024 [US2] Add version-aware single and cross-channel bulk decisions, reason entry, per-item results and sender decision feedback in `web/src/message_review_queue.ts` and `web/src/message_review.ts`. Reconcile terminal events with ordinary delivery in either order.

## Phase 5: US3 — Share work across channels (P2)

**Independent test.** Transfer one of two private-channel items to a reviewer outside the channel. On a phone verify the note, file and decision controls for that item alone. After 30 idle minutes verify access revocation and both queues and sender status.

- [ ] T025 [P] [US3] Test scoped transfer, notes, onward transfer, expiry, reassignment, group loss, release and reconnect snapshots in `zerver/tests/test_message_review_transfer.py`.
- [ ] T026 [P] [US3] Cover stale detail responses, delegated counts and ownership transitions in `web/tests/message_review_queue.test.cjs`.
- [ ] T027 [US3] Add transfer to `zerver/views/message_review.py`, `zproject/urls.py` and `zerver/actions/message_review.py`. Validate current same-realm reviewer eligibility, record both owners and note, reset lease, revoke previous grants and refresh counts and access for each affected party.
- [ ] T028 [US3] Add hand-off, recipient selection, note and delegated history/actions to `web/src/message_review_queue.ts` and `web/templates/message_review_queue.hbs`. Verify phone-width interaction and immediate removal of revoked content.

## Phase 6: US4 — Decide from email and recognize a trusted sender (P2)

**Independent test.** Mail two TAs, preview a link on a signed-out phone, explicitly approve and trust, then send again as the student. Verify one delivery, group membership and bypass. The second TA's old link shows only outcome and time.

- [ ] T029 [P] [US4] Test signed-out preview, POST, stale version, scoped actions, revocation, replay and post-purge receipts in `zerver/tests/test_message_review_email.py`.
- [ ] T030 [P] [US4] Test first-use concurrency, collisions, reused/role groups, rollback and restricted membership authority in `zerver/tests/test_message_review_trust.py`.
- [ ] T031 [P] [US4] Test offline timing, once-only reminder, dispatch-time digest eligibility and independent transport throttles in `zerver/tests/test_message_review_notifications.py`.
- [ ] T032 [US4] Implement approve_and_trust inside the decision transaction in `zerver/actions/message_review.py` and expose eligible choices in `web/src/message_review_queue.ts`. Serialize first-use group creation, handle name collisions, set channel administrators as managers, support reused editable groups, exclude role groups and record [data-model.md](data-model.md) `Realm audit.trust membership changes`.
- [ ] T033 [US4] Implement email grants following `confirmation/models.py`, including model migration after T005, handlers in `zerver/views/message_review_email.py`, routes in `zproject/urls.py` and phone forms in `templates/zerver/message_review_email.html`. Follow [data-model.md](data-model.md) email capability.digest/recipient/realm/item/content revision/permitted actions and [email contract](contracts/email-and-classifier.md) for read-only previews, refreshed confirmation after edits, CSRF, cache/referrer controls, token redaction, restricted attribution and terminal receipts.
- [ ] T034 [US4] Implement reviewer preference updates in `zerver/views/user_settings.py` and `web/src/settings_notifications.ts`. Dispatch sender reminders, reviewer count/channel pushes and digests with current content and permitted links through `zerver/worker/message_review.py` and `templates/zerver/emails/message_review_digest.html`. Atomically reserve eligible sends after checking presence, ownership, preferences and current rights.

## Phase 7: US5 — Send uncertain cases to people (P3)

**Independent test.** Exercise all verdicts and a timeout with a controlled service. Verify synthetic test output, current-version attribution, human fallback, retry timing and rejection of stale results.

- [ ] T035 [P] [US5] Cover live and synthetic contracts, destination controls, timeout, response bounds, retry eligibility and human-versus-classifier races in `zerver/tests/test_message_review_classifier.py`.
- [ ] T036 [P] [US5] Implement the bounded classifier client in `zerver/lib/message_review_classifier.py` using `zerver/lib/outgoing_http.py`. Share authorized destination resolution for test/live calls, enforce egress policy at connection time, disable redirects/transport retries and validate verdicts against the exchange contract.
- [ ] T037 [US5] Implement realm default and channel inherit/override/disable configuration, safe service listings and authorized synthetic test endpoint in `zerver/views/message_review.py` and `zproject/urls.py`. Return status/error, elapsed time and bounded plain-text excerpt without creating review work. Expose settings and test output in `web/src/message_review_classifier.ts` and `web/src/stream_edit.ts`.
- [ ] T038 [US5] Schedule classification on each hold/edit and process immutable revisions in `zerver/actions/message_review.py` and `zerver/worker/message_review.py`. Perform network calls outside locks, recheck version, service and claim, route claimed results to the owner, apply current unclaimed decisions once, and surface sanitized history and queue updates. Schedule the single eligible deferred retry.

## Phase 8: Polish and cross-cutting concerns

- [ ] T039 [P] Publish all operations, settings, capability, events, errors and examples in `zerver/openapi/zulip.yaml`. Run `tools/create-api-changelog` for the checkout's release, use its generated unmerged entry and reference its placeholder in every corresponding Changes note. Validate examples with `tools/test-api`. Include the matching documentation with each API increment.
- [ ] T040 [P] Add localized sender, reviewer and admin guidance in `starlight_help/src/content/docs/message-review.md` following `docs/documentation/helpcenter.md`. Verify UI translation markers, accessible controls, narrow layouts, keyboard use and light/dark themes for the new screens.
- [ ] T041 [P] Record content-free outcome and moderator deletion facts in `zerver/actions/message_delete.py`; aggregate and display daily operational and partner metrics via `analytics/lib/counts.py` and `analytics/views/stats.py`. Cover submission vs decision day, exact medians, withdrawals, expirations, zero denominators, decision shares, local schedules/DST and GA deletion cutoff with known fixtures in `zerver/tests/test_message_review_metrics.py`.
- [ ] T042 Validate native parity against `specs/001-message-review/contracts/client-api.md` and the device cases in `specs/001-message-review/quickstart.md` with the separately released mobile client. Track external mobile implementation and compatible release as a delivery dependency for sender, reviewer, history, configuration, reconnect and signed-out workflows.
- [ ] T043 Run `specs/001-message-review/quickstart.md`, focused feature suites, API/event, local/S3, migration, node, browser and lint checks. Verify periodic work runs in deployed configurations and rehearse flag rollback with pending items. Validate partner privacy, exactly-once publication and GA metrics against SC-001–005 before their respective rollout gates.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. US3, US4 and US5 each build on US2 and can be accepted independently of one another. Coordinate edits to the shared actions, worker, queue and routes. Cross-cutting verification closes the release. Land migration, API documentation and tests with their corresponding behavior in coherent commits.

| Story | Parallel example |
| --- | --- |
| US1 | T009, T010 and T011 cover distinct server, storage and client surfaces. |
| US2 | T019 exercises transactions while T020 exercises retention. |
| US3 | T025 and T026 cover server grants and client state separately. |
| US4 | T029, T030 and T031 cover mail authority, membership and timing in separate suites. |
| US5 | T035's contract fixtures and T036's transport client use separate files and the same published contract. |

## Implementation strategy

Demonstrate the gated US1 MVP with a private held send, live claimed edit and withdrawal. Add US2 before enabling a decision-capable pilot. Validate US3 hand-off, US4 email and trust, then US5 classification against their independent scenarios. Follow the plan's server, web, staging, partner, native, beta and GA milestones. Beta enables availability on Cloud and Server with per-channel opt-in. Rollback suspends new holds and classifier dispatch while retaining protected access, human completion, expiry and purge for existing work.
