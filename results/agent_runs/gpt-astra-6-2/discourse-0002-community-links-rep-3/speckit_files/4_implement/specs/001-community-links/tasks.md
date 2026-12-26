---
description: "Implementation tasks for Community Links"
---

# Tasks: Community Links

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/community-links.md) and [two-site quickstart](quickstart.md).

**Path convention** — Unless prefixed with `repo:`, implementation paths are relative to `plugins/discourse-community-links/`. Model citations use the record and field names from the data-model table. Each story starts with its contract or acceptance coverage. Run new examples against the unimplemented behavior first.

## Phase 1 — Setup

- [X] T001 Register the bundled Rails engine, namespace and disabled-by-default plugin in `plugin.rb` and `lib/community_links/engine.rb`. Mount separate browser and versioned peer route scopes in `config/routes.rb`.
- [X] T002 Define the four admin settings and their specified bounds/defaults in `config/settings.yml` with descriptions in `config/locales/server.en.yml`.

## Phase 2 — Foundations

- [X] T003 [P] Cover opt-in destination isolation, redirect URI checks, DNS/connect-time checks and unchanged default behavior in `repo:spec/lib/final_destination_spec.rb`, then implement the request-local policy through `repo:lib/final_destination.rb` and `repo:lib/final_destination/http.rb`. Keep TLS verification and require local approval for private addresses.
- [X] T004 [P] Implement feature and category-group-moderation gates for controllers and workers, admin-only site management and category-specific moderation-group management in `lib/community_links/guardian_extensions.rb`. Preserve the admin prerequisite prompt when group moderation is off.
- [X] T005 Create plugin tables, local foreign keys, unique constraints, lifecycle versions and due-work/history indexes in `db/migrate/20261225000000_create_community_links_records.rb`. Use the canonical column groups below, including compound keys and retention boundaries, when implementing the records in later phases.


  - [data-model.md](data-model.md) — `Site and link.Stable site UUID`, `Site and link.link UUID`, `Site and link.partner site UUID`, `Site and link.canonical base URL`, `Site and link.display name/handle`, `Site and link.title`, `Site and link.logo`, `Site and link.upload host snapshot`, `Site and link.locally authorized destinations`, `Site and link.browsing principal`, `Site and link.key versions`, `Site and link.last successful inbound/outbound times`, `Site and link.status`.
  - [data-model.md](data-model.md) — `Invitation.Link`, `Invitation.token verifier`, `Invitation.protected derived bootstrap material`, `Invitation.expected peer URL`, `Invitation.expires_at`, `Invitation.consumed_at`, `Invitation.confirmation transaction ID`.
  - [data-model.md](data-model.md) — `Bridge and path mappings.Shared bridge UUID`, `Bridge and path mappings.link FK`, `Bridge and path mappings.endpoint site/category IDs`, `Bridge and path mappings.actors`, `Bridge and path mappings.proposer-relative direction`, `Bridge and path mappings.local moderator group ID`, `Bridge and path mappings.state`, `Bridge and path mappings.pause holders`, `Bridge and path mappings.removal instant`, `Bridge and path mappings.prior state`, `Bridge and path mappings.versioned control acknowledgements`, `Bridge and path mappings.endpoint descendant ID`.
  - [data-model.md](data-model.md) — `Conversation and contribution mappings.Unique local topic FK`, `Conversation and contribution mappings.bridge FK`, `Conversation and contribution mappings.origin site/topic key unique`, `Conversation and contribution mappings.origin URL`, `Conversation and contribution mappings.latest applied state versions`, `Conversation and contribution mappings.unique local post`, `Conversation and contribution mappings.unique origin site/topic/post key`, `Conversation and contribution mappings.origin reply target`, `Conversation and contribution mappings.immutable author attribution`, `Conversation and contribution mappings.sending partner`, `Conversation and contribution mappings.end date/name`.
  - [data-model.md](data-model.md) — `Partner author.handle`, `Partner author.display name`, `Partner author.home profile`, `Partner author.avatar`, `Partner author.current local account`, `Partner author.optional stable shadow user ID`, `Partner author.link`, `Partner author.remote user ID`.
  - [data-model.md](data-model.md) — `Fingerprint lookup and grants.link`, `Fingerprint lookup and grants.fingerprint key version`, `Fingerprint lookup and grants.digest`, `Fingerprint lookup and grants.local user ID`, `Fingerprint lookup and grants.claimed moderator status`.
  - [data-model.md](data-model.md) — `Delivery.Event UUID`, `Delivery.link`, `Delivery.bridge`, `Delivery.direction`, `Delivery.kind`, `Delivery.topic origin`, `Delivery.sender sequence`, `Delivery.immutable queue time`, `Delivery.deterministic tie-break`, `Delivery.source revision`, `Delivery.protected payload`, `Delivery.state`, `Delivery.attempt count`, `Delivery.next attempt`, `Delivery.error`, `Delivery.applied_at`.
  - [data-model.md](data-model.md) — `Shared flag.Shared case UUID`, `Shared flag.bridge`, `Shared flag.mapped post`, `Shared flag.local reviewable ID`, `Shared flag.origin arbiter`, `Shared flag.resolution version`, `Shared flag.outcome`, `Shared flag.deciding site/actor`.
  - [data-model.md](data-model.md) — `Media import.Origin asset reference`, `Media import.contribution revision`, `Media import.local uploader`, `Media import.security context`, `Media import.local Upload ID`, `Media import.import state`, `Media import.failure reason`.

- [X] T006 Implement shared browser and peer controller bases in `app/controllers/community_links/browser_controller.rb` and `app/controllers/community_links/peer_controller.rb`. Apply session/CSRF and Guardian to browser mutations, enforce peer protocol version, schema, body limits and contract response codes on machine routes.
- [X] T007 Implement durable, idempotent control requests, expected-version checks, receipts and a retry worker independent of the content queue in `app/services/community_links/apply_control.rb` and `app/jobs/regular/community_links_send_control.rb`. Expose a single transition logging point for staff history.

## Phase 3 — US1 Choose a neighbour (P1, MVP)

**Goal and independent test** — Invite and verify a second enabled site, confirm on both sides with zero bridges, then repeat with expired and consumed codes. Exercise interrupted acknowledgements and the rotation boundary.

- [ ] T008 [P] [US1] Cover discovery, bilateral preview/confirm, retries, simultaneous slot reservations, rotation, invalid signatures and replay in `spec/requests/community_links/link_protocol_spec.rb`.
- [ ] T009 [P] [US1] Cover prerequisite prompt, admin permissions, one-time code display and explicit identity confirmation in `test/javascripts/acceptance/community-links-admin-test.js`.
- [X] T010 [US1] Implement stable site identity, invitation expiry, protected bootstrap storage, atomic slot limits and idempotent activation in `app/services/community_links/confirm_invitation.rb` and `app/models/community_links/link.rb`. Follow T005 for invitation and link fields.
- [X] T011 [US1] Implement contract HKDF contexts, mutual challenge verification, standard HMAC request signing/verification, nonce freshness and key rotation with expiry in `lib/community_links/credentials.rb`. Redact secrets and require authenticated TLS for secret exchange.
- [X] T012 [US1] Wire /site, invite preview/confirm and rotation controls in `app/controllers/community_links/partnerships_controller.rb` and `config/routes.rb`. Bind discovery to the expected identity, store approved per-link origins and refresh active partner metadata daily in `app/jobs/scheduled/community_links_refresh_sites.rb`.
- [ ] T013 [US1] Expose admin list, invite, confirm, rotation and local private-endpoint approval actions through `app/controllers/community_links/admin/links_controller.rb`. Build the translated admin route and FormKit controls in `assets/javascripts/discourse/templates/admin-plugins/community-links.gjs` with settings, moderation prompt and every contracted list column.

## Phase 4 — US2 Agree what to share (P1)

**Goal and independent test** — Pair roots through targeted consent. Test a send-only child topic, denied unrelated manager, private directory, overlapping roots and backfill limits of one and zero on two sites.

- [ ] T014 [P] [US2] Cover directory and proposal/accept contracts, concurrent overlap, direction and target-manager authorization in `spec/requests/community_links/bridges_spec.rb`.
- [ ] T015 [P] [US2] Cover snapshot/live races, excluded entries, ordering and mirrored child placement in `spec/jobs/community_links_backfill_spec.rb`.
- [X] T016 [US2] Implement scoped directory and enrollment controls in `app/controllers/community_links/categories_controller.rb` and `app/services/community_links/enroll_bridge.rb`. Use Category.secured, anonymous fallback, bilateral rechecks, per-site locks, proposer-relative direction and a snapshot watermark.
- [X] T017 [US2] Implement category settings tab and independently reachable manager subroute in `assets/javascripts/discourse/initializers/community-links-category-tab.js` and `assets/javascripts/discourse/components/community-links-category.gjs`. Show both endpoints, localized direction, proposal and target acceptance.
- [ ] T018 [US2] Bind first associations and map current/future descendants by stable IDs in `app/services/community_links/resolve_category_path.rb`. Inherit receiving ACLs, recheck overlap after tree changes, keep existing ownership and report depth/name conflicts.
- [X] T019 [US2] Implement the author resolver required for the first shared post in `app/services/community_links/resolve_author.rb`. Batch-index link-scoped primary-email fingerprints at setup, refresh on account/email changes and revalidate at use. Resolve unique active matches or stable inactive email-free staged shadows with collision-safe handles and validated profile/avatar URLs. Persist original attribution.
- [X] T020 [US2] Implement shared eligibility and basic snapshot/live capture, transmission and native application of eligible topic/post creations in `app/services/community_links/capture_creation.rb` and `app/services/community_links/apply_creation.rb`. Use transactional outbox, authenticated /events and durable receipts/status in `app/controllers/community_links/events_controller.rb`. Verify origin, link, direction, bridge and referenced object before any trusted creation. Use stable identities and the author resolver in T019.
- [X] T021 [US2] Schedule newest eligible topics and all eligible posts per allowed direction through T020 in `app/jobs/regular/community_links_backfill.rb`. Apply the watermark and creation-time/ID ordering, include closed topics, skip disabled backfill and deduplicate concurrent live creations.

## Phase 5 — US3 Have one conversation (P1)

**Goal and independent test** — Exchange replies, edits and media from matched and shadow authors on a two-way bridge. Compare order, reply targets, permissions and notifications after moves, then open local secure attachments with the origin offline.

- [ ] T022 [P] [US3] Cover authenticated event receipt/status, duplicate delivery, authority boundaries, missing parents, deterministic convergence and worker restart in `spec/requests/community_links/events_spec.rb`.
- [ ] T023 [P] [US3] Cover changed/ambiguous email attribution, native side effects, media limits, stale revisions, re-hosting and offline secure uploads in `spec/system/community_links_conversation_spec.rb`.
- [ ] T024 [US3] Extend transactional capture and native create/revise paths for replies, raw/title edits, tags and moves in `app/services/community_links/apply_conversation_change.rb` and `plugin.rb`. Maintain origin bindings out of tree, restore mapped placement on return, cook locally, regenerate oneboxes and preserve indexing, notifications and local ACLs. Apply only the authorized posting bypasses in FR-11.
- [ ] T025 [US3] Implement ordered delivery/recovery in `app/jobs/regular/community_links_process_delivery.rb` and `app/jobs/scheduled/community_links_poll_deliveries.rb`. Lock by topic, respect sequences/dependencies, reconcile field versions and late TopicView ranks without renumbering. Suppress asynchronous echoes, retry missing parents and transient delivery per contract, recheck at send/apply, persist results atomically and poll remote application status.
- [ ] T026 [US3] Generate local upload associations asynchronously under resolved authors in `app/jobs/regular/community_links_import_media.rb`. Validate every hop with T003 and the link policy, enforce streaming/time/redirect limits, deduplicate by security context and rewrite only matching revisions. Preserve failed references and record diagnostics.
- [X] T027 [US3] Expose origin URL, post provenance and shadow profile fields via serializers in `plugin.rb` and render translated topic links, badges and home-profile details in `assets/javascripts/discourse/initializers/community-links-provenance.js`. Update corresponding frontend model Fields and type tests for changed server payloads.

## Phase 6 — US4 Moderate across communities (P1)

**Goal and independent test** — Grant and withdraw a partner moderator claim, resolve competing flags once across both queues and compare closure, deletion and recovery on both copies.

- [ ] T028 [P] [US4] Cover authenticated flag creation, competing decisions, offline arbiter and bidirectional resolution on a one-way bridge in `spec/requests/community_links/shared_flags_spec.rb`.
- [ ] T029 [P] [US4] Cover scoped group grants, multiple claims for a matched account, revocation and direction-limited moderation in `spec/services/community_links/partner_moderation_spec.rb`.
- [X] T030 [US4] Attach an ownerless staff-visible category-slug partner-mods group on acceptance and reconcile only the authenticated author's claims through CategoryModerationGroup in `app/services/community_links/reconcile_moderator.rb`. Retain membership while another valid claim supports it.
- [X] T031 [US4] Capture and apply close, pin, unlist, archive, delete/recover and moderated moves through native lifecycle APIs and T025 ordering in `app/services/community_links/apply_moderation.rb`.
- [X] T032 [US4] Bind both native reviewables to the mapped post and shared case in `app/services/community_links/resolve_shared_flag.rb`. Queue both ways, atomically decide at origin and apply only the committed resolution idempotently at each site.

## Phase 7 — US5 Suspend or end sharing (P1)

**Goal and independent test** — Pause one of two bridges, resume its backlog, unlink during delivery and compare history, local replies and eligibility immediately before and at the grace cutoff.

- [ ] T033 [P] [US5] Cover pause holders, bilateral resume, permanent bridge removal receipts and unaffected sibling bridge in `spec/requests/community_links/bridge_controls_spec.rb`.
- [ ] T034 [P] [US5] Cover concurrent unlink, strict queue-time and arrival/application boundaries, paused bridge exclusion, revoked authority and retained copies in `spec/services/community_links/unlink_spec.rb`.
- [X] T035 [US5] Implement versioned pause/resume/remove in `app/services/community_links/change_bridge_state.rb`. Serialize controls with send/apply, expire stale backlog, resume eligible events in order, withdraw grants and stop outstanding sends on permanent removal.
- [X] T036 [US5] Implement bilateral unlink in `app/services/community_links/unlink.rb`. Tombstone eligibility and bindings, release the slot, cancel outbound content and issue a durable authenticated notice. Reconcile to earlier valid removal time. Enforce FR-23 at receipt and application without restoring grants.
- [X] T037 [US5] Add manager lifecycle controls in `assets/javascripts/discourse/components/community-links-category.gjs`, admin unlink in `assets/javascripts/discourse/templates/admin-plugins/community-links.gjs` and historical partner/end date in `assets/javascripts/discourse/initializers/community-links-provenance.js`. Preserve ordinary local replies and enforce remote read-only behavior.

## Phase 8 — US6 Check a partnership’s health (P2)

**Goal and independent test** — Seed mixed deliveries on two links. Compare each link’s daily totals, median latency, last successes, failure reasons and staff history against the seeded outcomes.

- [ ] T038 [P] [US6] Cover admin-only Activity, link isolation, UTC buckets, application latency, retention and lifecycle history in `spec/requests/community_links/activity_spec.rb`.
- [ ] T039 [P] [US6] Check adoption, attribution, first-reply cohorts and original-reply deduplication against known totals in `spec/lib/community_links/metrics_spec.rb`.
- [ ] T040 [US6] Implement indexed activity aggregation and last-success updates in `app/controllers/community_links/admin/activity_controller.rb`. Render per-link results in `assets/javascripts/discourse/templates/admin-plugins/community-links-activity.gjs`. Connect StaffActionLogger to all specified transitions including pause/resume with actors, endpoints and redaction.
- [X] T041 [US6] Register opt-in site indicators, bridges/link, weekly unique mirrored posts, attribution split, cross-site reply share and same-site time-to-first-reply cohorts in `lib/community_links/metrics.rb`.
- [X] T042 [US6] Implement bounded history and independent cleanup of expired payloads, invitation material and transport keys in `app/jobs/scheduled/community_links_cleanup.rb`. Preserve durable mappings, versions and historical attribution.

## Phase 9 — Polish and cross-cutting verification

- [ ] T043 Run the focused RSpec and QUnit suites and both-site exercises in `repo:specs/001-community-links/quickstart.md`, including private-network isolation, offline media and the five-minute load gate. Verify target-release hooks before rollout and identify the production cohorts and ticket baseline for the 90-day outcomes.
- [ ] T044 Run `repo:bin/lint` with --fix on changed implementation files, rerun affected suites and verify translated admin, category and provenance surfaces against `repo:specs/001-community-links/contracts/community-links.md`.

## Dependencies and parallel execution

Setup → foundations → US1 → US2 → US3 → US4 → US5 → final verification. US6 reporting can start against seeded deliveries after US3. Complete its live lifecycle audit after US5. Implement all delivery eligibility and secret expiry checks at use time, independently of scheduled cleanup.

| Story | Parallel example after its prerequisites |
| --- | --- |
| US1 | T008 protocol coverage and T009 browser coverage |
| US2 | T014 bridge contract and T015 backfill coverage |
| US3 | T022 event contract and T023 conversation coverage |
| US4 | T028 flag protocol and T029 group authority coverage |
| US5 | T033 bridge controls and T034 unlink coverage |
| US6 | T038 Activity contract and T039 metric fixtures |

## Implementation strategy

Deliver the consent-only MVP through US1 and demonstrate bilateral activation with zero shared topics. Add direction-limited sharing in US2, then the full home-account conversation in US3. Validate moderation and teardown separately before the operational dashboard and two-site release exercise. Each phase’s independent test is its acceptance checkpoint.
