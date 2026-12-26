# Tasks: Community Links

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/community-links.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at `plugins/discourse-community-links/` unless prefixed with `/` for repository root. Design documents are relative to this file. [P] marks independent work within the batches below. The model defines grouped records in prose. In each data-model.md citation, the text before the dot is the exact record row and the text after it identifies the field or field group in that row. Apply the full row and surrounding global invariants to each implementation. Use the indicated filenames with generated timestamp prefixes for migrations.

## Phase 1: Setup

- [X] T001 Create the bundled Rails engine in `plugin.rb`, mount `config/routes.rb` and verify discovery with `/script/list_bundled_plugins` following the tracked plugin pattern in research.md.
- [X] T002 [P] Define disabled defaults, prerequisite validator and configurable capacity, snapshot and upload settings in `config/settings.yml`, `lib/validators/community_links_enabled_validator.rb` and `config/locales/server.en.yml`.
- [X] T003 [P] Prepare isolated site, clock, encrypted credential and stubbed peer fixtures in `spec/support/community_links_peer.rb` following quickstart.md.

## Phase 2: Foundational prerequisites

**Gate** Require working tenant isolation, authorization, transport and durable delivery primitives before story work.

- [X] T004 [P] Implement immutable request-scoped origin and address-range approval at URI and connection checks in `/lib/final_destination.rb` and `/lib/final_destination/http.rb`. Cover isolation, DNS changes and unchanged defaults in `/spec/lib/final_destination_spec.rb` and `/spec/lib/final_destination/http_spec.rb`.
- [X] T005 [P] Add trust tables, indexes and encrypted models in `db/migrate/create_community_links_trust.rb`, `app/models/discourse_community_links/site.rb`, `app/models/discourse_community_links/link.rb` and `app/models/discourse_community_links/invitation.rb` per data-model.md (Site and link.Stable installation UUID, Site and link.peer UUID, Site and link.normalized base URL, Site and link.title, Site and link.logo, Site and link.unique handle, Site and link.protocol, Site and link.discovery URL, Site and link.declared and approved origins, Site and link.last success each way, Site and link.live pair and pending address, Site and link.Pending → active → removed, Invitation and keys.Link, Invitation and keys.invitation ID, Invitation and keys.encrypted seed, Invitation and keys.intended addresses, Invitation and keys.expires_at, Invitation and keys.consumed_at, Invitation and keys.proof state, Invitation and keys.encrypted current and previous key versions, Invitation and keys.rotation time, Invitation and keys.matching key).
- [X] T006 [P] Centralize runtime setting checks, admin and direct category manager permissions excluding generated grants in `lib/discourse_community_links/guardian_extension.rb`. Enforce session, CSRF, strong parameters and localized contract errors in `app/controllers/discourse_community_links/local_controller.rb`.
- [X] T007 Implement key separation, exact-byte signing, signed status receipts, fresh retry IDs, clock checks, atomic replay prevention and sensitive-data redaction per contract in `lib/discourse_community_links/transport.rb` and `app/controllers/discourse_community_links/peer_controller.rb`. Validate each destination with T004 and require TLS for control and content.
- [X] T008 Create durable inbox, outbox, commitment and attempt storage in `db/migrate/create_community_links_deliveries.rb` and `app/models/discourse_community_links/delivery.rb` per data-model.md (Delivery and attempts.link, Delivery and attempts.event UUID, Delivery and attempts.flow, Delivery and attempts.bridge generation, Delivery and attempts.topic, Delivery and attempts.per-sender sequence, Delivery and attempts.canonical revision, Delivery and attempts.encrypted payload, Delivery and attempts.queued/received/due/applied times, Delivery and attempts.retries and state, Delivery and attempts.status, Delivery and attempts.duration, Delivery and attempts.redacted error, Removal.verified outstanding event commitments).
- [X] T009 Implement transactional enqueue, after-commit wakeup, expiring claims, stream head locking, contiguous cursors, bounded retries per plan.md and periodic recovery in `app/services/discourse_community_links/process_delivery.rb` and `app/jobs/scheduled/community_links_recover.rb`. Separate control, live, snapshot and media queues. Persist attempts and origin markers across deferred callbacks.
- [X] T010 Provide lifecycle history and redacted failure recording for all subsequent operations in `lib/discourse_community_links/audit.rb` using UserHistory and the delivery ledger.

## Phase 3: User Story 1 - Choose what to share (P1, MVP)

**Goal** Establish mutual trust, approve a category pair and safely populate eligible threads (FR-001–008, shared FR-012–016, FR-020–021).

**Independent test** Run quickstart.md steps 1–2. Verify no transfer before consent, newest 30 of 35 complete eligible threads in the approved direction, reverse and two-way behavior, zero backfill and overlap rejection.

### Tests

- [ ] T011 [P] [US1] Cover manifest, categories, invitations, preview, confirm, activation and rotation contract responses in `spec/requests/trust_spec.rb`, including disabled state, capacity races, invalid invitations, retry, mutual proof, refresh and key boundaries.
- [ ] T012 [P] [US1] Cover commitments, events and outcome polling in `spec/requests/events_spec.rb` with signed fixtures, invalid proofs, replay, mismatched scope, duplicate effects and transient responses. Exercise crash recovery and retry limits in `spec/jobs/delivery_spec.rb`.
- [ ] T013 [P] [US1] Exercise admin and category consent, permission denials and direction reversal in `spec/system/consent_spec.rb` and `test/javascripts/acceptance/consent-test.js`. Verify tree reservations, filters, snapshot selection and concurrent deltas in `spec/services/backfill_spec.rb`.

### Implementation

- [X] T014 [P] [US1] Implement enablement prompt support, invitation issuance, capacity locking, verified preview, atomic consumption, recoverable mutual activation and staged rotation in `app/services/discourse_community_links/manage_link.rb`. Audit transitions and enforce contract deadlines.
- [X] T015 [P] [US1] Create scope models and constraints in `db/migrate/create_community_links_bridges.rb` and `app/models/discourse_community_links/bridge.rb` per data-model.md (Bridge.Link, Bridge.local and peer roots, Bridge.proposer and approver references, Bridge.direction relative to proposer, Bridge.generation, Bridge.group, Bridge.backfill limit, Bridge.snapshot watermark and cursors per sender, Bridge.Proposed → accepted/backfilling → live, Bridge.paused, Bridge.reason and cutoff, Bridge.interrupted phase, Category mapping.Bridge, Category mapping.unique source path IDs, Category mapping.local category IDs).
- [X] T016 [US1] Add thread and attribution constraints and models in `db/migrate/create_community_links_mappings.rb`, `app/models/discourse_community_links/topic_mapping.rb`, `app/models/discourse_community_links/post_mapping.rb` and `app/models/discourse_community_links/identity.rb` per data-model.md (Topic and post mappings.local topic, Topic and post mappings.immutable bridge, Topic and post mappings.origin site and topic UUID, Topic and post mappings.source URL, Topic and post mappings.last shared path, Topic and post mappings.canonical revision and sequence, Topic and post mappings.origin post within topic, Topic and post mappings.local post ID, Topic and post mappings.parent UUID, Topic and post mappings.canonical position, Topic and post mappings.remote author, Topic and post mappings.provenance, Topic and post mappings.deletion state, Identity and grant.link, Identity and grant.remote user ID, Identity and grant.staged user ID, Identity and grant.current resolved user, Identity and grant.username, Identity and grant.name, Identity and grant.avatar, Identity and grant.profile, Identity and grant.fingerprint, Identity and grant.user ID).
- [X] T017 [P] [US1] Expose local link list, invitations, preview, confirm and rotation plus peer trust, enabled manifest and authenticated public category discovery routes in `config/routes.rb`, `app/controllers/discourse_community_links/links_controller.rb` and `app/controllers/discourse_community_links/discovery_controller.rb`. Refresh branding and validated locations daily in `app/jobs/scheduled/community_links_refresh.rb`, requiring fresh local approval for private changes.
- [X] T018 [P] [US1] Build batched keyed primary-email index, live match checks and reusable staged fallback in `app/services/discourse_community_links/resolve_author.rb`. Apply research.md collision, mail, login and conversion safeguards in `lib/discourse_community_links/staged_account.rb`.
- [X] T019 [P] [US1] Implement locked scope reservation, reciprocal proposal and acceptance, fresh consent for changed terms, reparent conflict suspension and inherited child mapping in `app/services/discourse_community_links/manage_bridge.rb`. Provision the staff-visible ownerless slug-based moderation group with category-only powers.
- [X] T020 [US1] Wire category partners, bridges, proposal and acceptance plus peer commitments, events and status in `config/routes.rb`, `app/controllers/discourse_community_links/bridges_controller.rb` and `app/controllers/discourse_community_links/events_controller.rb`. Authenticate before deduplication, bind registration to body and queue time, verify generation, direction and mapped references again at application, and commit effects and cursors atomically.
- [X] T021 [US1] Implement shared eligibility and native thread import in `app/services/discourse_community_links/import_thread.rb` and `lib/discourse_community_links/export_post.rb`. Exclude private, hidden, whisper and small-action material and relays. Resolve authors, cook raw locally, regenerate previews, scope posting exemptions to authorized imports and preserve reply links, topic metadata, provenance and local access.
- [ ] T022 [US1] Capture consistent per-sender snapshots at acceptance and drain complete ordered threads before buffered changes in `app/services/discourse_community_links/backfill.rb` and `app/jobs/regular/community_links_backfill.rb`. Apply plan.md ranking, zero mode, watermark and restart rules.
- [X] T023 [P] [US1] Register Admin → Community links in `assets/javascripts/discourse/initializers/community-links.js` and implement localized FormKit settings, prerequisite prompt, private approvals, one-time code, preview, confirmation, rotation and partner summary in `assets/javascripts/discourse/components/community-links-admin.gjs` and `config/locales/client.en.yml`.
- [X] T024 [P] [US1] Register Category Settings → Community links and implement accessible partner, category, audience, descendant, direction and backfill review and approval in `assets/javascripts/discourse/initializers/community-links-category.js` and `assets/javascripts/discourse/components/community-links-category.gjs`. Use the translation keys defined with T023.

## Phase 4: User Story 2 - Discuss a release from home (P1)

**Goal** Keep native discussions, attribution and attachments consistent across sites (FR-010–015, FR-018–021).

**Independent test** Run quickstart.md steps 3–4 with a two-way fixture. Compare concurrent reply order, single notifications, attribution, outside-tree permissions and offline access to protected attachments.

### Tests

- [ ] T025 [P] [US2] Cover topic/post and order.commit contracts, simultaneous replies, parent exhaustion, moves, withdrawals, rematches and echo suppression in `spec/services/conversation_spec.rb`. Verify access surfaces and local posting rules in `spec/system/discussion_spec.rb`.
- [ ] T026 [P] [US2] Exercise media edits, stale jobs, private approvals, redirect and byte boundaries, timeout, secure access and retained failures in `spec/jobs/media_spec.rb`. Cover badges and original links in `test/javascripts/acceptance/provenance-test.js`.

### Implementation

- [X] T027 [P] [US2] Add media persistence in `db/migrate/create_community_links_media.rb` and `app/models/discourse_community_links/media.rb` per data-model.md (Media.Source upload identity, Media.post revision, Media.resolved owner, Media.local Upload ID, Media.secure status, Media.outcome, Media.sanitized error).
- [X] T028 [P] [US2] Maintain the fingerprint index on primary email and account changes and reconcile affected mappings in `plugin.rb` and `app/services/discourse_community_links/rematch_author.rb`. Preserve matched native notifications, badges and statistics without duplicate effects.
- [X] T029 [P] [US2] Capture committed topic and post creation, edits, tags, visibility and moves transactionally in `lib/discourse_community_links/capture.rb`. Send older eligible context before new replies, emit only withdrawals for previously shared hidden posts and retain last shared paths until re-entry.
- [X] T030 [US2] Integrate live event application and origin-authoritative order.commit in `app/services/discourse_community_links/apply_change.rb` and `app/services/discourse_community_links/process_delivery.rb`. Keep pending writes visible, retry missing parents per plan.md and expose exhausted failures without reparenting.
- [X] T031 [P] [US2] Project canonical order without changing post numbers or permalinks in `lib/discourse_community_links/topic_stream.rb`. Enforce current local access for lists, search, digests, notifications and direct views. Batch preload attribution and source links in `lib/discourse_community_links/serialization.rb`.
- [X] T032 [P] [US2] Stream approved media through FinalDestination and UploadCreator in `app/jobs/regular/community_links_media.rb` and `app/services/discourse_community_links/copy_media.rb`. Enforce plan.md limits at every hop, restrict HTTP to approved private media, preserve secure associations and scope reuse, rewrite current revisions on creation and edits, and prevent unrestricted fallback fetches.
- [X] T033 [US2] Render fixed via badges for every mirror, home profiles and original topic links in `assets/javascripts/discourse/components/community-links-provenance.gjs`, `assets/stylesheets/community-links.scss` and `config/locales/client.en.yml`. Register the component in `assets/javascripts/discourse/initializers/community-links.js`.

## Phase 5: User Story 3 - Moderate together (P1)

**Goal** Synchronize authorized moderation and a single review outcome (FR-010, FR-016–017).

**Independent test** Seed a shared thread, resolve a flag from the opposite queue, race opposing outcomes and close then reopen from either side of a one-way bridge. Verify withdrawal removes only the applicable powers.

### Tests

- [X] T034 [P] [US3] Cover grant revisions, rematches, withdrawal, forbidden sanctions and reversible moderation contracts in `spec/services/moderation_spec.rb`.
- [ ] T035 [P] [US3] Cover flag.open and flag.decide races, disconnection and duplicate resolution in `spec/requests/flags_spec.rb` and both native queues in `spec/system/review_spec.rb`.

### Implementation

- [X] T036 [US3] Persist grants and review mappings in `db/migrate/create_community_links_moderation.rb` and `app/models/discourse_community_links/flag.rb` per data-model.md (Identity and grant.Per-bridge author grant, Identity and grant.role revision, Flag.shared flag UUID, Flag.mapped post, Flag.local Reviewable and score reference, Flag.outcome, Flag.actor site, Flag.decision revision).
- [X] T037 [P] [US3] Reconcile authenticated moderator assertions, role changes, withdrawals and both sides of rematches with category group membership in `app/services/discourse_community_links/reconcile_grants.rb` and `app/services/discourse_community_links/rematch_author.rb`.
- [X] T038 [P] [US3] Capture and apply authorized bidirectional close, pin, unlist, archive, in-tree move, delete and recovery actions and reversals in `app/services/discourse_community_links/moderate.rb`. Preserve tombstones and reject unrelated objects and site sanctions.
- [X] T039 [P] [US3] Mirror native reviews and serialize both queues’ first decision under the topic authority lock in `app/services/discourse_community_links/resolve_flag.rb`. Keep decisions pending until acknowledged and apply the winning outcome once.
- [X] T040 [US3] Register role, moderation and review interception and dispatch in `plugin.rb` and `app/services/discourse_community_links/apply_change.rb`. Show pending and confirmed outcomes in `assets/javascripts/discourse/components/community-links-review.gjs` and `config/locales/client.en.yml`.

## Phase 6: User Story 4 - Suspend or end sharing (P1)

**Goal** Coordinate reversible pauses and permanent retirement (FR-001, FR-004, FR-009, FR-021–022).

**Independent test** Run quickstart.md step 6 with two bridges. Confirm isolation, ordered catch-up, expiry reporting, immediate revocation, retained copies and the 71/72-hour boundary.

### Tests

- [ ] T041 [P] [US4] Exercise pause, resume, removal and authenticated 410 contracts, disabled reconciliation and interrupted snapshots in `spec/requests/lifecycle_spec.rb`.
- [ ] T042 [P] [US4] Verify commitment checks on both peers, cancellation, cutoff races, duplicate notices and verification cleanup with frozen time in `spec/jobs/retirement_spec.rb`.

### Implementation

- [X] T043 [US4] Add retirement storage in `db/migrate/create_community_links_removals.rb` and `app/models/discourse_community_links/removal.rb` per data-model.md (Removal.Link cutoff, Removal.retired bridge snapshots including prior directions, Removal.expiry, Removal.partner label and date).
- [ ] T044 [P] [US4] Implement coordinated hold, ordered resume, gap and expiry reporting, disabled capture and application suspension and pre-resume revision reconciliation in `app/services/discourse_community_links/suspend_bridge.rb`.
- [X] T045 [P] [US4] Implement immediate independent bridge retirement and link-wide cancellation, grant revocation, retained copies, signed notice-only retries and idempotent peer acknowledgement in `app/services/discourse_community_links/retire.rb`.
- [X] T046 [US4] Integrate control bypass of held content, signed permanent removal handling and contract cutoff checks at receipt and application in `app/services/discourse_community_links/process_delivery.rb` and `app/controllers/discourse_community_links/events_controller.rb`. Prevent grant restoration and erase retired verification material after grace.
- [X] T047 [US4] Connect local pause, resume and DELETE routes in `config/routes.rb`, `app/controllers/discourse_community_links/bridges_controller.rb` and `app/controllers/discourse_community_links/links_controller.rb`. Add controls and expiry summaries to `assets/javascripts/discourse/components/community-links-category.gjs` and `assets/javascripts/discourse/components/community-links-admin.gjs`, plus localized dated banners in `assets/javascripts/discourse/components/community-links-provenance.gjs` and `config/locales/client.en.yml`.

## Phase 7: User Story 5 - Monitor the partnership (P2)

**Goal** Provide auditable activity and privacy-preserving adoption measures (FR-023–024).

**Independent test** Seed known events, repeated attempts and paired topic cohorts. Compare admin totals, medians, attribution, staff history and cleanup boundaries against hand-calculated results.

### Tests

- [X] T048 [P] [US5] Verify the admin activity contract, redaction, lifecycle history and access denials in `spec/requests/activity_spec.rb` and `test/javascripts/acceptance/activity-test.js`.
- [X] T049 [P] [US5] Check cohort calculations, deduplication, restart-safe aggregation and distinct retention clocks in `spec/jobs/metrics_spec.rb`.

### Implementation

- [X] T050 [P] [US5] Persist weekly aggregates before batched pruning in `db/migrate/create_community_links_metrics.rb` and `app/jobs/scheduled/community_links_metrics.rb`. Apply data-model.md cohort and payload rules, count active sites, bridges per link, mirrored posts, matched versus staged authors, opposite-site replies, unanswered starts and comparative first-reply medians. Preserve mapping uniqueness and expose opt-in aggregates only.
- [X] T051 [P] [US5] Implement admin-only daily directional counts, attempts, failures, latest sanitized errors and median queue-to-application delay in `app/services/discourse_community_links/activity.rb`, `app/controllers/discourse_community_links/links_controller.rb` and `config/routes.rb`. Complete local and peer lifecycle coverage in `lib/discourse_community_links/audit.rb`.
- [X] T052 [US5] Connect localized Activity and empty/error states in `assets/javascripts/discourse/components/community-links-admin.gjs`, `assets/javascripts/discourse/components/community-links-activity.gjs` and `config/locales/client.en.yml`.

## Phase 8: Polish and cross-cutting concerns

- [ ] T053 [P] Review accessible keyboard flows, responsive layouts, dark mode and locale coverage in `assets/stylesheets/community-links.scss` and `config/locales/client.en.yml`. Confirm no category-list counts.
- [X] T054 [P] Benchmark due-work indexes, stream locks, storage and batched pruning at plan.md retention scale against `db/migrate/create_community_links_deliveries.rb`. Record query plans and capacity findings in `quickstart.md`.
- [ ] T055 Run the automated commands in `quickstart.md`, including scoped bin/lint --fix and adjacent core checks. Run the isolated two-site matrix through step 7, measure commit-to-reader p95 at target load, reconcile missing and ordered IDs and verify disable rollback.
- [ ] T056 Record hosted and self-hosted 3.7 compatibility results and remaining release gates in `quickstart.md`. Prepare step 8’s partner trial and 90-day opt-in and support comparisons, separating future measurements and missing coverage from verified results.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → polish. US5 can start from US1 ledger fixtures and joins polish after verifying US2–US4 events. US3 uses live ordering and rematching. US4 uses grant reconciliation and the common dispatcher. Test each story with fixtures independent of earlier browser flows.

Run story tests first and confirm the expected failures. Complete each parallel batch before integration. In setup run T002 and T003 after T001. In foundation run T004–T006 together, then T007–T010 in order. Run T053 and T054 together before final verification.

For every integration task, use Service::Base for operations and register the relevant handlers in `plugin.rb`. Inspect native transaction boundaries before adding generic hooks for capture, review or ordering. Include adjacent core regression specs with any hook. Update affected model Fields and type tests alongside serializer changes. Use UI kit, FormKit and localized strings throughout.

## Parallel examples by story

| Story | Independent batches |
|---|---|
| US1 | T011–T013 together, then T014 with T015. After T016 run T017–T019 together. Agree translation keys before splitting T023 and T024. |
| US2 | T025 with T026, then T027–T029 together. After T030 split T031 and T032. |
| US3 | T034 with T035, then T037–T039 after T036. |
| US4 | T041 with T042, then T044 with T045 after T043. |
| US5 | T048 with T049, then T050 with T051. Serialize shared route edits with US4. |

## Implementation strategy

Validate US1 first as an isolated consent and snapshot MVP. Keep the plugin disabled by default. Add live synchronization and media, shared moderation, then lifecycle safeguards, validating each checkpoint before expanding the trial. Complete reporting and two-site verification before beta. Track launch outcomes separately from implementation completion.

## Implementation verification notes

- T011–T013 have local request, consent, signature, delivery and snapshot tests. Concurrent capacity and acceptance under live peer traffic remain unverified.
- T022 and T025–T026 have ordered snapshot delivery, native import, parent, media bounds, provenance and local visibility coverage. A simultaneous two-site snapshot and edit run, network interruption and protected media playback remain open.
- T035 exercises a native mirrored review and sequential competing decisions. A disconnected two-queue race is still required.
- T041–T042 and T044 cover pause, signed removal, cancellation, commitment cutoffs and key expiry locally. Interrupted snapshot resumption, gap recovery and simultaneous retirement need two-site verification.
- T053 has localized labels and browser smoke tests. Full keyboard, narrow viewport and dark-mode review remains open.
- T055–T056 have local results and release gates in quickstart.md. Hosted access, a 3.7 release checkout, the two-site load run and future partner measurements are outstanding.
