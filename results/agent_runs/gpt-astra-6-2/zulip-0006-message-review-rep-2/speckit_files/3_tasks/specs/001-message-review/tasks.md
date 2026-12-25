---
description: "Implementation tasks for Message review"
---

# Tasks: Message review

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [client contract](contracts/client.md), [integration contracts](contracts/integrations.md) and [quickstart](quickstart.md).

Paths are relative to the Zulip checkout. Field references use the record and field labels in the data-model table. Each story starts with its acceptance tests. Exercise the missing behavior before wiring its implementation, and land tests with the behavior they cover.

## Phase 1: Setup

- [ ] T001 Establish the baseline with the existing send and scheduled-send suites in specs/001-message-review/quickstart.md. Trace interactive, bot, scheduled and email channel sends through zerver/actions/message_send.py and identify the ordinary delivery, DM and exempt system paths before installing the admission gate.
- [ ] T002 Define the realm availability and new-hold switches and configurable pending limit in zproject/default_settings.py and zerver/lib/message_review.py. Keep new holds disabled through rollout and keep existing items actionable when admission is disabled.

## Phase 2: Foundational prerequisites

- [ ] T003 Add review settings, private submission, attachment, history and terminal-fact models in zerver/models/message_review.py and register them in zerver/models/__init__.py. Apply the field definitions below, same-realm checks at action boundaries, UTC timestamps, queue and timer indexes, Off-by-absence semantics and durable publication identity across message deletion.
  - Per [data-model.md](data-model.md), implement `Channel review settings.Stream`, `Channel review settings.Policy`, `Channel review settings.review group`, `Channel review settings.skip group`, `Channel review settings.classifier mode`, `Channel review settings.override destination`, `Channel review settings.default classifier`.
  - Per [data-model.md](data-model.md), implement `Held message.Realm`, `Held message.channel`, `Held message.sender`, `Held message.sending client`, `Held message.original timestamp`, `Held message.topic`, `Held message.Markdown`, `Held message.rendered text`, `Held message.content revision`, `Held message.state version`, `Held message.classifier state/reason/error`, `Held message.claimer`, `Held message.claim activity time`, `Held message.state`, `Held message.terminal time`, `Held message.decision route`, `Held message.published message reference`, `Held message.published ID`.
  - Per [data-model.md](data-model.md), implement `Held attachment.Held ID`, `Held attachment.revision membership`, `Held attachment.upload reference`, `Held attachment.name`, `Held attachment.size`, `Held attachment.private original and derivative references`.
  - Per [data-model.md](data-model.md), implement `Review event.Item ID`, `Review event.ordered sequence`, `Review event.time`, `Review event.actor kind and ID`, `Review event.route`, `Review event.action`, `Review event.revision`, `Review event.previous/next owner`, `Review event.reviewer note`, `Review event.decision reason`.
  - Per [data-model.md](data-model.md), implement `Audit and reporting facts.settings old/new values`, `Audit and reporting facts.decisions`, `Audit and reporting facts.trust membership`, `Audit and reporting facts.item`, `Audit and reporting facts.original/terminal time`, `Audit and reporting facts.channel`, `Audit and reporting facts.actor`, `Audit and reporting facts.route`, `Audit and reporting facts.outcome`, `Audit and reporting facts.published ID`.
- [ ] T004 Generate additive Django migrations for T003 using zerver/migrations/__init__.py as the migration package. Check forward application on populated data while previous-version code reads and sends ordinary messages.
- [ ] T005 Implement shared current-entitlement queries, ordered sender/reviewer/admin projections, action availability and uniform inaccessible-ID handling in zerver/lib/message_review.py. Separate item-only claim access from channel membership and exclude reviewer notes from sender history.
- [ ] T006 Implement locked transition primitives in zerver/actions/message_review.py for revision/state-version checks, actual owner activity, overdue expiry on access, ordered history, terminal fact and RealmAuditLog recording. Publish scoped changes only after commit. Make a second terminal transition impossible across routes.


**Checkpoint** — Ordinary sends remain available during migration. All subsequent callers share the same access and state-transition rules.

## Phase 3: US1 — Ask a question in a reviewed channel (P1, MVP)

**Independent test** — Enable New members with a seven-day period. A six-day-old sender edits a claimed question and replaces its screenshot. Only the sender and reviewer can read the pending revision. Approval delivers one corrected post with its original author and time. Withdrawing a second question prevents publication.

- [ ] T007 [P] [US1] Cover the send, settings, mine/queue, detail/history, edit, claim, withdraw and approve contracts in zerver/tests/test_message_review.py. Exercise policy boundaries, bot owners, concurrent cap/terminal races on separate connections, edits before approval, loss of posting permission, and ordinary post-publication operations.
- [ ] T008 [P] [US1] Cover private upload URLs, thumbnails, previews, replaced and reused uploads on supported storage backends, unauthorized readers, ordinary fetch/search/unread/Inbox/Recent conversations/digest isolation and content-free mention delivery in zerver/tests/test_message_review_privacy.py.
- [ ] T009 [P] [US1] Cover snapshot/replay parity, revocation and out-of-order delivery in zerver/tests/test_message_review_events.py and test placeholder reconciliation in web/tests/message_review.test.cjs for both HTTP/event orders, reconnect and duplicate events.
- [ ] T010 [US1] Implement policy, review-group and skip-group settings in zerver/views/streams.py and zerver/models/streams.py using existing permission pickers, effective stream data, admin checks, atomic resulting-policy/Nobody validation and settings audit with old/new values. Implement policy evaluation in zerver/lib/message_review.py per FR-02 including exact age threshold, guests and bot owners.
- [ ] T011 [US1] Implement validated hold creation and sender edits in zerver/actions/message_review.py. Serialize cap enforcement on the sender only for held sends, return an actionable limit error, replace rendered/source/topic/files atomically and preserve send time and claim deadline.
- [ ] T012 [US1] Integrate private file storage, reference protection and item-aware download, preview and thumbnail checks through zerver/views/upload.py and zerver/lib/upload/__init__.py. Revoke obsolete item links immediately, preserve independent upload rights and clean up private copies after publish or withdrawal.
- [ ] T013 [US1] Implement claim, release, atomic take-and-approve, and sender withdrawal with explicit restore payload in zerver/actions/message_review.py. Publish the locked revision through zerver/actions/message_send.py with current permission and recipient checks, original client/author/time and one linked ordinary message; roll back on failure.
- [ ] T014 [US1] Implement durable content-free direct/group mention and alert-word notices in zerver/worker/message_review.py with receipts in zerver/models/message_review.py and an additive migration. Honor eligible recipients and enabled push/email/desktop transports, use a safe conversation link, and suppress only matching dispatched notifications at publication. Apply [data-model.md](data-model.md) `Deferred work and notification receipts.mention receipts per item/recipient/transport`.
- [ ] T015 [US1] Expose paginated mine/queue, detail/history, edit, claim/release, approval and withdrawal in zerver/views/message_review.py and zproject/urls.py per contracts/client.md. Return authorized projections, stable oldest-first cursor order and actionable conflicts.
- [ ] T016 [US1] Add message_review registration and event replay in zerver/lib/events.py. Emit own pending state, counts by channel, scoped upserts, ID-only removals and count replacements. Recompute access on membership, role and channel changes and discard stale updates.
- [ ] T017 [US1] Add policy/group controls in web/src/stream_settings_ui.ts and render sender placeholders through web/src/compose.ts and web/src/message_review.ts. Reconcile local_id, queue_id and held_id with publication in either event order; support normal edit controls, Waiting for review/In review, Withdraw and explicit Restore to compose box.
- [ ] T018 [US1] Build the responsive Review queue and sidebar entry in web/src/message_review.ts, web/templates/message_review.hbs and web/styles/message_review.css. Show eligible reviewers the live badge, oldest-first details, current owner, History and permitted claim/release/approve controls; remove unauthorized detail on access changes.
- [ ] T019 [US1] Wire gated admission at validated user-originated channel send entry points via zerver/actions/message_send.py and zerver/views/message_send.py after client and publication support exists. Preserve ordinary success IDs; return held status/held_id for held submissions regardless of client version. Verify all entry paths identified in T001.

## Phase 4: US2 — Share a review shift (P1)

**Independent test** — Race two claims, hand the winner's item to a reviewer of another channel and verify only that item becomes accessible. Reject with a private reason, then check the sender's outcome, both queues and the absence of a published message.

- [ ] T020 [P] [US2] Test competing claims, transfer chains, revocation, rejection, scoped history and ordered bulk results including 50/51, duplicates and stale revisions in zerver/tests/test_message_review_ownership.py.
- [ ] T021 [P] [US2] Test deadline boundaries, retries, actual claimer activity, rejection audit access and exclusive versus shared file cleanup in zerver/tests/test_message_review_retention.py with a controlled clock.
- [ ] T022 [US2] Extend zerver/actions/message_review.py and zerver/views/message_review.py with same-realm reviewer hand-off, optional note, rejection and bulk approve/reject. Enforce ownership, admin release, lapse on access, item-only access revocation, per-item transactions and whole-request validation per contracts/client.md. Notify the sender using the specified rejection wording and reason.
- [ ] T023 [US2] Implement batched due-work recovery, 30-minute inactivity release, 14-day Expired rejection and 30-day post-rejection purge in zerver/management/commands/process_message_review.py and register periodic execution in the deployment scheduler. Revoke terminal links and remove sensitive history, private files and derivatives while retaining independent references and content-free facts.
- [ ] T024 [US2] Extend web/src/message_review.ts and web/templates/message_review.hbs with hand-off picker and note, reject reason, cross-channel bulk selection, per-item skipped results and reviewer history. Refresh available actions and owners after conflicts or transfer.

## Phase 5: US3 — Review between lectures (P2)

**Independent test** — Preview a digest signed out on a phone, confirm Approve & trust and send again as the student. The next post goes through, a competing link shows the first outcome/time, and a different offline sender can withdraw from their waiting email.

- [ ] T025 [P] [US3] Test signed-out preview and confirmation, stale revisions, recipient scope, competing links, revoked permissions and atomic first trust including concurrent group creation and rollback in zerver/tests/test_message_review_email.py.
- [ ] T026 [P] [US3] Test waiting mail, reviewer push, digest interval and preference/eligibility changes at dispatch with fake time and retries in zerver/tests/test_message_review_notices.py.
- [ ] T027 [US3] Add grants, dispatch receipts and preference fields with additive migrations in zerver/models/message_review.py and zerver/models/users.py. Apply the US3 fields below from data-model.md.
  - Per [data-model.md](data-model.md), implement `Email grant.token verifier`, `Email grant.intended recipient`, `Email grant.realm`, `Email grant.item`, `Email grant.snapshot revision`, `Email grant.action scope`, `Email grant.issue/expiry time`.
  - Per [data-model.md](data-model.md), implement `Deferred work and notification receipts.Unique waiting-mail dispatch per item`, `Deferred work and notification receipts.reviewer digest last-dispatch time per recipient`.
- [ ] T028 [US3] Implement approve-and-trust across web/API/email via zerver/actions/message_review.py and zerver/actions/user_groups.py. Lock settings and group consistently, create the channel-admin-managed named group on first trust, add the evaluated sender/owner, publish and audit atomically. Handle collisions and immutable groups; expose eligible action and actual trust target.
- [ ] T029 [US3] Implement presence-checked waiting email, count/channel-only reviewer push and per-recipient digest scheduling in zerver/worker/message_review.py and templates/zerver/emails/message_review_digest.html with text alternatives. Enforce the 15-minute offline and 10-minute digest rules, coalesce retries and render only currently permitted snapshots/actions.
- [ ] T030 [US3] Implement scoped grant issuance and read-only landing/CSRF-protected confirmation in zerver/views/message_review_email.py, zproject/urls.py and templates/zerver/message_review_email.html per contracts/integrations.md. Protect tokens from logs/referrers, reconfirm edits, enforce current authority and expiry, show minimal terminal receipts and record email team attribution with restricted recipient accountability.
- [ ] T031 [US3] Add reviewer push/digest preferences through zerver/views/user_settings.py and web/src/settings_notifications.ts. Expose controls to eligible reviewers, integrate conditional Approve & trust in web/src/message_review.ts and explain actual group membership effects in web/src/stream_settings_ui.ts.


## Phase 6: US4 — Send uncertain verdicts to a person (P2)

**Independent test** — Probe a proposed destination with synthetic data, then submit and edit against approve, reject, review and timeout responses. Check stale and claimed revisions, delayed retry, reviewer-visible reason/error and one terminal outcome.

- [ ] T032 [P] [US4] Test sample and live payloads, destination restrictions, response limits, deadline and delayed retry with a fake transport/clock in zerver/tests/test_message_review_classifier.py.
- [ ] T033 [P] [US4] Test the settings and synthetic probe API plus inherit/override/disable and realm/channel administrator boundaries in zerver/tests/test_message_review_classifier_settings.py.
- [ ] T034 [US4] Implement effective classifier settings in zerver/views/streams.py and zerver/views/realm.py and the test-classifier endpoint in zerver/views/message_review.py. Share operator destination validation and proxied OutgoingSession transport in zerver/lib/message_review_classifier.py; disable redirects and bound body and elapsed time per contracts/integrations.md.
- [ ] T035 [US4] Add the classifier job and additive migration in zerver/models/message_review.py per [data-model.md](data-model.md) `Deferred work and notification receipts.Unique classifier run per item/revision`, `Deferred work and notification receipts.attempt` and `Deferred work and notification receipts.due time`. Enqueue after hold/edit commit and recover missed jobs via zerver/management/commands/process_message_review.py.
- [ ] T036 [US4] Dispatch the contracted JSON outside transactions in zerver/worker/message_review.py, rechecking destination at dispatch. Apply valid matching unclaimed verdicts through shared decisions under lock, attribute the service, keep claimed results advisory, discard stale results and surface review reasons or final errors. Enforce a 10-second deadline and one retry after 30 seconds for connection failures or 5xx.
- [ ] T037 [US4] Add realm default and channel effective-choice controls and pre-save synthetic Test in web/src/stream_settings_ui.ts and the realm settings UI. Render status/error, elapsed time and up to 2,000 escaped response characters. Show live classifier state/reason/error in web/templates/message_review.hbs.

## Phase 7: Polish and cross-cutting concerns

- [ ] T038 [P] Implement daily realm reports in analytics/lib/counts.py and the organization analytics view, with tests for UTC creation/terminal day, median duration, denominator-zero handling, route shares and excluded withdrawals. Capture moderator deletion attribution in zerver/actions/message_delete.py and compute SC-01/SC-02 over partner calendars and distinct approved IDs.
- [ ] T039 [P] Document all settings, endpoints, held-send compatibility and registration/event variants in zerver/openapi/zulip.yaml and api_docs/message-review.md. Use tools/create-api-changelog with matching ZF Changes entries, validate examples and coordinate native queue support against specs/001-message-review/contracts/client.md and the assigned feature level.
- [ ] T040 [P] Document contributor, reviewer and administrator journeys, private notices and self-hosted operation in starlight_help/src/content/docs/message-review.md. Add the opt-in #general suggestion for administrators of new open-signup realms via zerver/lib/onboarding_steps.py.
- [ ] T041 Exercise signed-out phone and responsive web journeys with tools/test-js-with-puppeteer and specs/001-message-review/quickstart.md. Verify keyboard/focus, translations, both themes, attachment privacy, reconnect and live badge. Run focused Django suites, tools/test-js-with-node, tools/test-api and tools/lint; repeat the populated-database compatibility check for all migrations.
- [ ] T042 Verify rollout and rollback against specs/001-message-review/plan.md: stage email/classifier for Jan 26, gate Cloud to partners from Feb 1, coordinate Feb 22 external native verification, Mar 8 Cloud/Server beta and May 17 GA. Confirm backport/feature-level mapping and working timers/workers before admission; test human-only Server operation and draining pending items with admission off.

## Dependencies and parallel examples

Setup → foundation → US1 → US2, US3 and US4 → integration and rollout. The latter three can use US1 fixtures independently. Serialize edits to shared action, worker, settings and queue files; rebase additive migrations on the current migration graph. US3 and US4 reuse the recovery scan from T023 when integrating timers. Start shared periodic dispatch support with T023 before connecting either story's scheduled jobs.

| Story | Work that can run together after its prerequisites |
| --- | --- |
| US1 | T007 API/races, T008 file/notification privacy and T009 event/client state |
| US2 | T020 ownership/bulk and T021 retention |
| US3 | T025 email actions/trust and T026 notification scheduling |
| US4 | T032 transport/worker and T033 settings API |

## Implementation strategy

Demonstrate US1 on an isolated enabled realm as the MVP, including withdrawal and private attachments. Add shift ownership and retention, then validate signed-out trust and classification separately against their independent tests. Keep production admission gated until workers, recovery, compatible consumers, privacy checks and single-publication tests pass. Use the quickstart to verify the combined release and the plan's partner metrics to evaluate expansion.
