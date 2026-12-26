---
description: "Dependency-ordered implementation tasks for Message Review"
---

# Tasks: Message Review

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [client contract](contracts/client.md), [classifier and email contract](contracts/classifier-and-email.md), and [acceptance trials](quickstart.md).

Paths are relative to the repository root. New module names below are proposed. Field citations use the descriptive record and field names in the data model. Within each story, write the specified tests first and verify that they exercise the missing behavior. Pair passing tests and API documentation with the corresponding implementation commits.

## Phase 1: Setup

- [X] T001 Trace callers of message preparation and publication in `zerver/actions/message_send.py` and `zerver/actions/scheduled_messages.py`, including inbound email, integrations, batch and system sends. Identify which callers consume integer IDs and where ordinary validation finishes before publication side effects.
- [X] T002 Define the availability gate and configurable pending limit in `zproject/default_settings.py` per data-model.md (`Realm configuration.Availability`, `Realm configuration.Pending limit`). Support stopping admission and classifier submissions while existing holds drain.

## Phase 2: Foundational prerequisites

- [X] T003 Define additive review records in `zerver/models/message_review.py`, export them in `zerver/models/__init__.py`, and generate online-safe migrations with `manage.py`. Implement configuration and identity constraints from data-model.md (`Realm configuration.default classifier destination`, `Channel review settings.Stream`, `Channel review settings.policy`, `Channel review settings.reviewer UserGroup override`, `Channel review settings.skip-review UserGroup`, `Channel review settings.classifier mode`, `Channel review settings.destination`). Validate same-realm relationships and verify migration compatibility with old binaries.
- [X] T004 Implement the lifecycle schema, uniqueness and pending/retention indexes in `zerver/models/message_review.py` and generate the additive migration with `manage.py`. Follow data-model.md (`HeldMessage.primary key`, `HeldMessage.realm`, `HeldMessage.stream`, `HeldMessage.actual sender`, `HeldMessage.sending client`, `HeldMessage.original server send time`, `HeldMessage.topic`, `HeldMessage.Markdown`, `HeldMessage.rendered content`, `HeldMessage.renderer version`, `HeldMessage.content revision`, `HeldMessage.lifecycle state`, `HeldMessage.claimer`, `HeldMessage.claim last-active time`, `HeldMessage.latest classifier revision`, `HeldMessage.verdict`, `HeldMessage.reason`, `HeldMessage.error`, `HeldMessage.decision time`, `HeldMessage.actor kind`, `HeldMessage.identifier`, `HeldMessage.source`, `HeldMessage.delivered Message link`). Persist the claim generation required by the client contract.
- [X] T005 Define private file ownership and append-only history in `zerver/models/message_review.py` and migrate with `manage.py` per data-model.md (`HeldAttachment.Item/revision`, `HeldAttachment.attachment reference`, `HeldAttachment.order`, `HeldAttachment.retention reference`, `ReviewHistory.Item`, `ReviewHistory.sequence`, `ReviewHistory.content revision`, `ReviewHistory.event type`, `ReviewHistory.actor identity/source`, `ReviewHistory.timestamp`, `ReviewHistory.structured participants`, `ReviewHistory.restricted payload`). Separate purgeable snapshots and free text from durable audit facts.
- [X] T006 Build shared permission predicates and role-specific projections in `zerver/lib/message_review.py`. Scope by realm, active sender, channel reviewer or current item assignment. Distinguish pending detail, restricted terminal audit, reviewer-only notes and admin release authority. Centralize lock ordering, revision/claim comparisons, deadline checks and post-commit publication in `zerver/actions/message_review.py`.

## Phase 3: US1 — Ask a question in a reviewed channel (P1, MVP)

**Independent test** — In #help with a seven-day threshold, hold a six-day member’s post and deliver the boundary member’s normally. Edit the held topic and file, claim/release and approve. Verify one ordinary delivery of the edited version at the original time. Repeat with withdrawal and private rejection. An ordinary subscriber can retrieve zero private bodies or files throughout.

- [X] T007 [P] [US1] Cover send variants, policy/role/bot boundaries, settings permissions, sender edits, claims, withdrawal, rejection, history and old/new registration contracts in `zerver/tests/test_message_review.py`.
- [X] T008 [P] [US1] Cover item-specific originals, thumbnails, replaced/shared files and terminal cleanup in `zerver/tests/test_upload.py`; verify isolation across realms, ordinary fetch/search, unread, Inbox, Recent conversations, digests, exports and all three generic ping transports in `zerver/tests/test_message_review_privacy.py`.
- [X] T009 [P] [US1] Race slot reservation, edit, claim, withdrawal, expiry and duplicate decisions on separate connections in `zerver/transaction_tests/test_message_review.py`; assert message, history, notification and released-slot counts.
- [X] T010 [P] [US1] Exercise held/ordinary echo ordering, equal numeric IDs, reload, filtering, pagination, rejection and explicit restore in `web/tests/message_review.test.cjs`.
- [X] T011 [US1] Extend channel settings in `zerver/views/streams.py` and `web/src/stream_edit.ts` with policy and standard reviewer/skip group pickers, inherited channel administrators, active-policy nobody validation including inherited changes, delegated-membership warning and actor/old/new settings audit. Suggest new-member review for #general in new open-sign-up realms.
- [X] T012 [US1] Branch after ordinary validation in `zerver/actions/message_send.py` across the T001 callers. Apply effective-owner policy including unavailable owners, serialize sender capacity, and persist a private rendered revision and creation history atomically. Return disjoint held/delivered results and actionable capacity errors; preserve ordinary DM and review-off behavior.
- [X] T013 [US1] Implement scoped upload snapshots, authenticated rendering, original/thumbnail reads and garbage-collection references in `zerver/lib/message_review.py` and `zerver/views/upload.py`. Check current access on each read, prevent caching and remote previews, and preserve independent publication grants.
- [X] T014 [US1] Implement edit, withdraw, claim/release and single approve/reject transitions in `zerver/actions/message_review.py`. Check current authority, version, claim and expiry under lock. Revalidate posting before ordinary delivery with original client, sender, time and latest files. Preserve pending on validation failure, scrub withdrawals, record restricted history and content-free audit, and return authorized conflict outcomes.
- [X] T015 [US1] Persist idempotent post-commit work in `zerver/models/message_review.py` with migrations per data-model.md (`Dispatch records.item/revision`, `Dispatch records.attempts`, `Dispatch records.next run`, `Dispatch records.offline eligibility`, `Dispatch records.successful dispatch`, `Dispatch records.user/trigger notifications`). Route mention, group and alert-word notifications in `zerver/worker/message_review.py` through enabled email, push and desktop with generic accessible links. At approval suppress only previously dispatched trigger/transport pairs.
- [X] T016 [US1] Expose own items, basic reviewer queue, detail/history, patch, withdraw, claim/release and decisions per the client contract in `zerver/views/message_review.py` and `zproject/urls.py`. Filter before bounded cursor pagination, project actions by role and conceal inaccessible IDs.
- [X] T017 [US1] Implement capability-gated registration, replay and targeted upsert/remove/absolute-count events in `zerver/lib/events.py` and `zerver/lib/event_schema.py`. Recompute audiences on permission and membership changes, revoke by ID, and echo local IDs only to the originating queue.
- [X] T018 [US1] Reconcile HTTP responses, review events and ordinary approvals in `web/src/transmit.ts`, `web/src/echo.ts` and `web/src/server_events_dispatch.js`. Render private rows at original position, expose waiting/in-review state, normal sender edit/withdraw, private rejection reason and opt-in restore-to-compose.
- [X] T019 [US1] Provide a basic responsive reviewer list/detail and claim, release, approve and reject controls in `web/src/message_review.ts` and `web/templates/message_review.hbs`, reachable by eligible reviewers. Render latest revisions, attachments and stale-decision feedback.
- [X] T020 [US1] Schedule bounded, retryable hold expiry and rejected-content erasure in `zerver/worker/message_review.py` using the shared transitions. Materialize expiry at action time too. Check 14-day expiry and 30-day purge including files, derived media, notes and history while preserving authorized receipts and ordinary message retention.
- [X] T021 [US1] Document send/settings, registration, events, review endpoints, status and errors in `zerver/openapi/zulip.yaml` and `api_docs/message-review.md`; generate matching feature-level entries with `tools/create-api-changelog`. Extend both entries with each later API change.

## Phase 4: US2 — Share a review shift (P1)

**Independent test** — Seed two channels with distinct reviewers. Verify queue order and badge, hand off with a note, then hand on or release. Only the active assignee gains exceptional access. Competing reviewers produce one decision.

- [X] T022 [P] [US2] Test hand-off/history/queue and mixed 1–50 item batch contracts, invalid 51-item requests, admin release, deactivation and timed revocation in `zerver/tests/test_message_review_queue.py`; race transfer, expiry and bulk resolution in `zerver/transaction_tests/test_message_review.py`.
- [X] T023 [P] [US2] Test badge deduplication, paging, permission changes, hand-off notes and per-item batch results in `web/tests/message_review_queue.test.cjs`.
- [X] T024 [US2] Implement same-realm reviewer transfer, claim activity refresh and 30-minute idle release in `zerver/actions/message_review.py` and `zerver/worker/message_review.py`. Record participants and reviewer-only note; revoke exceptional access to history and files immediately.
- [X] T025 [US2] Extend `zerver/views/message_review.py` and `zerver/openapi/zulip.yaml` for hand-offs and cross-channel batch decisions. Compare observed claims/revisions, transact independently, return outcomes in input order and restrict delivered links to authorized viewers.
- [X] T026 [US2] Complete Review queue navigation, live badge, oldest-first paging, claimer, history, classifier outcome, notes, hand-off and bulk controls in `web/src/left_sidebar_navigation_area.ts`, `web/src/message_review.ts` and `web/templates/message_review.hbs`. Reconcile revocations and reconnects on desktop and mobile web.

## Phase 5: US3 — Review and trust from a phone (P2)

**Independent test** — Open a real digest signed out on a phone. Preview then confirm trust, replay for disposition/time, and verify the sender’s next eligible send bypasses review. Verify one waiting email after continuous absence and withdraw using its link.

- [X] T027 [P] [US3] Test read-only previews, signed-out confirmation, current entitlement, stale revisions, replay after purge, digest coalescing and interrupted offline intervals in `zerver/tests/test_message_review_email.py`.
- [X] T028 [P] [US3] Race first trust, duplicate confirmation, bot ownership changes and failed delivery in `zerver/transaction_tests/test_message_review_trust.py`; verify rollback, scoped delegation and group audit.
- [X] T029 [US3] Implement atomic approve-and-trust using `zerver/actions/message_review.py` and `zerver/actions/user_groups.py`; support existing mutable groups and collision-safe first group creation under channel-admin management. Reject role groups, enforce one item, verify bot owner at confirmation and expose group/owner and eligible action in `web/src/message_review.ts`.
- [X] T030 [US3] Migrate preferences, dispatch serialization and confirmation grants in `zerver/models/message_review.py` using `confirmation/models.py` per data-model.md (`Reviewer preferences.mobile alert`, `Reviewer preferences.email digest`, `Reviewer preferences.dispatch timestamp`, `Email action grant.credential`, `Email action grant.item`, `Email action grant.realm`, `Email action grant.recipient`, `Email action grant.reviewed revision`, `Email action grant.role`, `Email action grant.permitted choices`, `Email action grant.issuance time`). Expose preferences for eligible reviewers in `web/src/settings_notifications.ts`.
- [X] T031 [US3] Implement scoped sign-in-free pages in `zerver/views/message_review.py`, `zproject/urls.py` and `templates/zerver/message_review_confirmation.html`. Use read-only GET/HEAD, CSRF-protected POST, fresh confirmation on revision change, no-store/no-referrer and content-free terminal receipts. Record team-via-email attribution and restricted recipient identity.
- [X] T032 [US3] Send personalized ten-minute reviewer digests, count/channel-only mobile alerts and one sender waiting mail after 15 continuously offline minutes in `zerver/worker/message_review.py` and `templates/zerver/emails/message_review_digest.source.html`. Recheck presence, access, preference, claim and pending state at dispatch; include current permitted links per the email contract.
- [X] T033 [US3] Document trust, notification preferences and confirmation behavior in `zerver/openapi/zulip.yaml` and `api_docs/message-review.md`, including feature-level entries and authorized replay results.

## Phase 6: US4 — Refer uncertain decisions to a person (P2)

**Independent test** — Configure a fixture service. Test synthetic input, each live verdict, timeout and eligible retry. Edit, claim or decide while a response is outstanding; only an unclaimed current revision can be resolved automatically.

- [X] T034 [P] [US4] Test sample and live request/response contracts, egress policy, total deadline, retry schedule, stale replies, human claims and transaction boundaries in `zerver/tests/test_message_review_classifier.py`.
- [X] T035 [P] [US4] Test classifier inheritance, override, disable, administrator scope, escaped malformed sample output and queue reason/error in `web/tests/message_review_classifier.test.cjs`.
- [X] T036 [US4] Implement the shared bounded HTTP client in `zerver/lib/message_review_classifier.py` using `zerver/lib/outgoing_http.py`. Enforce operator-authorized destinations including self-hosted private services, disable redirects/transport retries and validate verdict/reason within the total deadline.
- [X] T037 [US4] Implement realm default, channel override/disable and synchronous synthetic Test in `zerver/views/message_review.py`, `zproject/urls.py` and `web/src/stream_edit.ts` with realm-admin controls for the default. Display status, elapsed time and escaped first 2,000 characters even on malformed output.
- [X] T038 [US4] Enqueue classification on each committed hold/edit and apply current results through `zerver/worker/message_review.py` and `zerver/actions/message_review.py`. Include contract metadata only, perform I/O outside locks, record classifier actor/advice/error, and retry eligible connection/5xx failures once after 30 seconds. Publish updated queue and history state.
- [X] T039 [US4] Publish settings, Test response and verdict integration examples in `zerver/openapi/zulip.yaml` and `api_docs/message-review.md` with corresponding feature-level entries.

## Phase 7: Polish and cross-cutting validation

- [X] T040 [P] Implement content-free daily reporting in `analytics/lib/counts.py` and capture deletion attribution before deletion in `zerver/actions/message_delete.py`, per data-model.md (`Daily aggregates.Realm`, `Daily aggregates.channel`, `Daily aggregates.reporting date`, `Daily aggregates.counts by terminal disposition/source`, `Daily aggregates.hold and resolution timestamps`, `Daily aggregates.delivery identity`, `Daily aggregates.moderator deletion signal`). Verify cohort volume, decision-day medians, ratios/source shares, withdrawals, expiry, empty denominators, partner working hours/DST and distinct moderator deletions in `analytics/tests/test_message_review.py`.
- [X] T041 [P] Document configuration, private alerts, queue, trust scope, waiting mail, history and retention in `starlight_help/src/content/docs/message-review.mdx` following `docs/documentation/helpcenter.md`; link the article from relevant channel and notification help.
- [X] T042 [P] Exercise the multi-session journeys in `web/e2e-tests/message_review.test.ts` and the visual trials in `specs/001-message-review/quickstart.md`: keyboard, screen reader, narrow/wide layout, themes, long translations, reconnect and signed-out phone confirmation.
- [ ] T043 Run the migration, backend/transaction, Node, API, event, help and lint checks in `specs/001-message-review/quickstart.md`; verify the same scenarios with coordinated native clients and old clients before enabling any partner channel.
- [ ] T044 Validate staged availability and rollback/drain against `specs/001-message-review/plan.md` and the dated targets in `specs/001-message-review/spec.md`. Confirm target-branch compatibility separately for Server 12.0-beta1 and collect partner SC-01/02 outcomes at GA.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. US3 and US4 both use US1’s decision service and US2’s reviewer queue. Neither requires the other’s external service. Complete both before integrated validation. Coordinate edits to the shared worker, action service, queue and API schema sequentially.

| Story | Parallel example once prerequisites are ready |
| --- | --- |
| US1 | T007–T010 exercise independent backend, storage, transaction and web contracts. |
| US2 | T022 and T023 cover the server and client against the same queue contract. |
| US3 | T027 and T028 cover email authority and transactional group changes in separate modules. |
| US4 | T034 and T035 cover classifier transport and settings presentation separately. |

## Implementation strategy

Deliver phases 1–3 as the gated human-review MVP. Demonstrate private admission, editing, resolution and ordinary delivery with the US1 trial before enabling review in partner channels. Add shared shifts, then phone/email and classification in independently verifiable increments. Run T040–T042 in parallel after story integration. Use T043–T044 for release evidence and post-rollout measurement.


## Implementation and verification notes

- The repository baseline at `3ed5a54415` successfully read the migrated development database using its original Realm, Stream and Message models in a read-only transaction. This verifies coexistence with the baseline available here. Server 12.0-beta1 still needs its own compatibility run.
- The new-organization suggestion uses the first 30 days after organization creation and requires open sign-up. Showing the suggestion leaves the policy off.
- The browser trial used separate sender and reviewer sessions, fresh registration, a 390-pixel viewport and keyboard approval. The local API and backend runs exercised duplicate and concurrent decisions, two concurrent sends at capacity, stale classifier responses, signed-out confirmation, withdrawal and retention of independently published attachments.
- The rollback trial disabled admission and classifier submission with an outstanding hold. An ordinary send then succeeded and the original sender could still withdraw the hold.
- Native client coordination, partner staging, partner working schedules and production outcome data are external to this checkout. Leave the rollout gates open until the corresponding clients, release branch and partner observations are available.
- The separate-connection trials covered capacity, edit/withdraw, claim/withdraw, expiry, hand-off versus resolution, duplicate decisions and a concurrent bot ownership transfer. The privacy tests inspected unread state, topic lists, search, digests, exports, scoped thumbnails, cross-realm access and the three generic notification transports.
- The signed-out Chromium trial used a 360-pixel phone viewport, a longer German action label, keyboard confirmation, and Chromium's accessibility tree. The sender's withdrawal survived reload as a content-free receipt. The web journey also checked dark appearance and explicit draft restoration. Orca announced “Action combo box”, “Withdraw” and “Confirm push button” as keyboard focus moved through the page.
- The pending email form uses `Referrer-Policy: same-origin`. Chromium sent a null Origin on native form submission with `no-referrer`, which Django correctly rejected. The form suppresses cross-origin referrers and keeps CSRF protection. Redirects and receipts use `no-referrer`; the pages use `no-store`.
- The combined backend/transaction/analytics run passed 252 tests. Subsequent focused runs verified the email form policy and fresh trust-group observation. The full Node suite, TypeScript, mypy, migration drift check and changed-file lint passed. The lint run excluded gitlint because this checkout has no upstream/main ref.
- The browser attachment trial edited a hold with a PNG, withdrew it and explicitly restored it to compose. The restored Markdown used a new upload URL that returned HTTP 200. Review files are held in the active browser interaction until the sender chooses restore or dismisses it.
- The help, API documentation and portico crawler passed with external links skipped. The retry used a 120-second per-request timeout after a local request to the large events page exceeded the default 15 seconds.
